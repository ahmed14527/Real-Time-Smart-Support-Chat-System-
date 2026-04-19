from django.db import models

# Create your models here.
import uuid
from django.db import models
from django.conf import settings


class Conversation(models.Model):
    """A support session between one customer and (optionally) one agent."""

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        PENDING = "pending", "Pending Agent"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    assigned_agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_conversations",
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"Conv {self.id} | {self.user} | {self.status}"


class Message(models.Model):
    """A single message inside a conversation."""

    class SenderType(models.TextChoices):
        USER = "user", "User"
        AGENT = "agent", "Agent"
        AI = "ai", "AI"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_messages",
    )
    # Tracks whether the message came from AI even when sender FK is null
    sender_type = models.CharField(
        max_length=5,
        choices=SenderType.choices,
        default=SenderType.USER,
    )
    content = models.TextField()
    is_seen = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["timestamp"]

    def __str__(self) -> str:
        return f"[{self.sender_type}] {self.content[:50]}"
