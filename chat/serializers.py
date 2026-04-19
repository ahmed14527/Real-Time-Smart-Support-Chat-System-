from rest_framework import serializers
from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    sender_username = serializers.CharField(source="sender.username", read_only=True, default="AI")

    class Meta:
        model = Message
        fields = (
            "id",
            "conversation",
            "sender",
            "sender_username",
            "sender_type",
            "content",
            "is_seen",
            "timestamp",
        )
        read_only_fields = ("id", "sender", "sender_type", "timestamp")


class ConversationSerializer(serializers.ModelSerializer):
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    user_username = serializers.CharField(source="user.username", read_only=True)
    agent_username = serializers.CharField(
        source="assigned_agent.username", read_only=True, default=None
    )

    class Meta:
        model = Conversation
        fields = (
            "id",
            "user",
            "user_username",
            "assigned_agent",
            "agent_username",
            "status",
            "created_at",
            "updated_at",
            "last_message",
            "unread_count",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")

    def get_last_message(self, obj):
        msg = obj.messages.last()
        if msg:
            return MessageSerializer(msg).data
        return None

    def get_unread_count(self, obj):
        return obj.messages.filter(is_seen=False).exclude(
            sender=self.context["request"].user
        ).count()
