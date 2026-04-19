"""
ChatConsumer — real-time WebSocket handler.

Channel groups:
  conversation_<uuid>  → all participants in one conversation
  agents               → all online agents (for escalation notifications)

Client → Server events (type field):
  send_message   { "type": "send_message", "content": "Hello" }
  typing         { "type": "typing", "is_typing": true }
  seen           { "type": "seen", "message_id": "<uuid>" }

Server → Client events:
  message_received   new message (user / agent / AI)
  typing_indicator   someone is typing
  message_seen       message marked as seen
  conversation_escalated  conversation handed to agent
  error              something went wrong
"""

import json
import logging

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    # ──────────────────────────────────────────────
    # Connection lifecycle
    # ──────────────────────────────────────────────

    async def connect(self):
        self.user = self.scope["user"]

        if not self.user.is_authenticated:
            await self.close(code=4001)
            return

        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.conversation_group = f"conversation_{self.conversation_id}"

        # Validate the user has access to this conversation
        self.conversation = await self._get_conversation()
        if self.conversation is None:
            await self.close(code=4004)
            return

        # Join conversation group
        await self.channel_layer.group_add(self.conversation_group, self.channel_name)

        # Join global agents group so agents receive escalation pings
        if self.user.is_agent:
            await self.channel_layer.group_add("agents", self.channel_name)

        # Mark user online
        await self._set_user_online(True)
        await self.accept()

        logger.info("WS connected: user=%s conv=%s", self.user, self.conversation_id)

    async def disconnect(self, close_code):
        if not hasattr(self, "conversation_group"):
            return

        await self.channel_layer.group_discard(self.conversation_group, self.channel_name)

        if hasattr(self, "user") and self.user.is_authenticated and self.user.is_agent:
            await self.channel_layer.group_discard("agents", self.channel_name)

        if hasattr(self, "user") and self.user.is_authenticated:
            await self._set_user_online(False)

        logger.info("WS disconnected: user=%s code=%s", getattr(self, "user", "?"), close_code)

    # ──────────────────────────────────────────────
    # Inbound dispatch
    # ──────────────────────────────────────────────

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            event_type = data.get("type")

            handlers = {
                "send_message": self.handle_send_message,
                "typing": self.handle_typing,
                "seen": self.handle_seen,
            }

            handler = handlers.get(event_type)
            if handler:
                await handler(data)
            else:
                await self._send_error(f"Unknown event type: {event_type}")

        except json.JSONDecodeError:
            await self._send_error("Invalid JSON payload.")
        except Exception as exc:
            logger.exception("Unhandled error in ChatConsumer.receive: %s", exc)
            await self._send_error("Internal server error.")

    # ──────────────────────────────────────────────
    # Event handlers
    # ──────────────────────────────────────────────

    async def handle_send_message(self, data: dict):
        """
        Flow:
          1. Persist the user's message.
          2. Broadcast it to the conversation group.
          3. Ask the AI service for a reply.
          4a. If AI confidence >= threshold → send AI reply.
          4b. Else → escalate to human agent.
        """
        content = data.get("content", "").strip()
        if not content:
            await self._send_error("Message content cannot be empty.")
            return

        # 1. Save user message
        message = await self._save_message(content, sender_type="user")

        # 2. Broadcast to all participants
        await self.channel_layer.group_send(
            self.conversation_group,
            {
                "type": "chat.message",
                "message_id": str(message.id),
                "content": message.content,
                "sender_type": message.sender_type,
                "sender_username": self.user.username,
                "timestamp": message.timestamp.isoformat(),
                "conversation_id": str(self.conversation_id),
            },
        )

        # 3 & 4. AI / escalation (only when no agent is assigned yet)
        if self.conversation.assigned_agent_id is None:
            await self._process_ai_response(content)

    async def handle_typing(self, data: dict):
        is_typing = bool(data.get("is_typing", False))
        await self.channel_layer.group_send(
            self.conversation_group,
            {
                "type": "chat.typing",
                "username": self.user.username,
                "is_typing": is_typing,
            },
        )

    async def handle_seen(self, data: dict):
        message_id = data.get("message_id")
        if not message_id:
            return

        updated = await self._mark_seen(message_id)
        if updated:
            await self.channel_layer.group_send(
                self.conversation_group,
                {
                    "type": "chat.seen",
                    "message_id": message_id,
                    "seen_by": self.user.username,
                },
            )

    # ──────────────────────────────────────────────
    # Group message handlers (channel layer → websocket)
    # ──────────────────────────────────────────────

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            "type": "message_received",
            "message_id": event["message_id"],
            "content": event["content"],
            "sender_type": event["sender_type"],
            "sender_username": event.get("sender_username", ""),
            "timestamp": event["timestamp"],
            "conversation_id": event["conversation_id"],
        }))

    async def chat_typing(self, event):
        await self.send(text_data=json.dumps({
            "type": "typing_indicator",
            "username": event["username"],
            "is_typing": event["is_typing"],
        }))

    async def chat_seen(self, event):
        await self.send(text_data=json.dumps({
            "type": "message_seen",
            "message_id": event["message_id"],
            "seen_by": event["seen_by"],
        }))

    async def chat_escalation(self, event):
        """Sent to the agents group when a conversation needs a human."""
        await self.send(text_data=json.dumps({
            "type": "conversation_escalated",
            "conversation_id": event["conversation_id"],
            "user_username": event["user_username"],
            "last_message": event["last_message"],
        }))

    # ──────────────────────────────────────────────
    # AI processing
    # ──────────────────────────────────────────────

    async def _process_ai_response(self, user_message: str):
        from ai_services.service import get_ai_response
        from django.conf import settings

        try:
            result = await get_ai_response(user_message)
            reply = result["reply"]
            confidence = result["confidence"]

            threshold = settings.AI_CONFIDENCE_THRESHOLD

            if confidence >= threshold:
                # Save and broadcast AI reply
                ai_message = await self._save_message(reply, sender_type="ai")
                await self.channel_layer.group_send(
                    self.conversation_group,
                    {
                        "type": "chat.message",
                        "message_id": str(ai_message.id),
                        "content": ai_message.content,
                        "sender_type": "ai",
                        "sender_username": "AI Assistant",
                        "timestamp": ai_message.timestamp.isoformat(),
                        "conversation_id": str(self.conversation_id),
                    },
                )
                logger.info(
                    "AI replied (conf=%.2f) to conv=%s", confidence, self.conversation_id
                )
            else:
                # Escalate to human
                await self._escalate_to_agent(user_message, confidence)

        except Exception as exc:
            logger.exception("AI service error for conv=%s: %s", self.conversation_id, exc)
            # Escalate on AI failure — never leave user without a response path
            await self._escalate_to_agent(user_message, confidence=0.0)

    async def _escalate_to_agent(self, last_message: str, confidence: float):
        """Mark conversation as pending and notify the agents group."""
        await self._set_conversation_pending()

        await self.channel_layer.group_send(
            "agents",
            {
                "type": "chat.escalation",
                "conversation_id": str(self.conversation_id),
                "user_username": self.user.username,
                "last_message": last_message,
            },
        )

        # Inform the user that they've been queued
        await self.send(text_data=json.dumps({
            "type": "conversation_escalated",
            "detail": "Your request has been forwarded to a support agent. Please hold on.",
        }))

        logger.info(
            "Escalated conv=%s (AI confidence=%.2f)", self.conversation_id, confidence
        )

    # ──────────────────────────────────────────────
    # Database helpers (sync → async bridge)
    # ──────────────────────────────────────────────

    @database_sync_to_async
    def _get_conversation(self):
        from chat.models import Conversation

        try:
            conv = Conversation.objects.select_related("user", "assigned_agent").get(
                pk=self.conversation_id
            )
            # A customer may only access their own conversation
            if not self.user.is_agent and conv.user_id != self.user.id:
                return None
            return conv
        except Conversation.DoesNotExist:
            return None

    @database_sync_to_async
    def _save_message(self, content: str, sender_type: str):
        from chat.models import Message

        sender = self.user if sender_type != "ai" else None
        msg = Message.objects.create(
            conversation=self.conversation,
            sender=sender,
            sender_type=sender_type,
            content=content,
        )
        # Refresh conversation's updated_at so it bubbles to top of lists
        self.conversation.save(update_fields=["updated_at"])
        return msg

    @database_sync_to_async
    def _mark_seen(self, message_id: str) -> bool:
        from chat.models import Message

        updated = Message.objects.filter(
            pk=message_id,
            conversation_id=self.conversation_id,
            is_seen=False,
        ).exclude(sender=self.user).update(is_seen=True)
        return bool(updated)

    @database_sync_to_async
    def _set_conversation_pending(self):
        from chat.models import Conversation

        Conversation.objects.filter(pk=self.conversation_id).update(
            status=Conversation.Status.PENDING
        )
        self.conversation.status = Conversation.Status.PENDING

    @database_sync_to_async
    def _set_user_online(self, online: bool):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        User.objects.filter(pk=self.user.pk).update(
            is_online=online,
            last_seen=timezone.now() if not online else None,
        )

    # ──────────────────────────────────────────────
    # Helpers
    # ──────────────────────────────────────────────

    async def _send_error(self, detail: str):
        await self.send(text_data=json.dumps({"type": "error", "detail": detail}))
