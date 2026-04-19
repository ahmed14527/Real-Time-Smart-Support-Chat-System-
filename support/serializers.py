from rest_framework import serializers
from .models import Agent
from chat.models import Conversation
from chat.serializers import ConversationSerializer


class AgentSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    active_conversation_count = serializers.IntegerField(read_only=True)
    can_accept_chat = serializers.BooleanField(read_only=True)

    class Meta:
        model = Agent
        fields = (
            "id",
            "user",
            "username",
            "email",
            "is_available",
            "max_concurrent_chats",
            "active_conversation_count",
            "can_accept_chat",
            "created_at",
        )
        read_only_fields = ("id", "user", "created_at")


class PendingConversationSerializer(ConversationSerializer):
    """Thin wrapper used in the agent dashboard for pending conversations."""

    class Meta(ConversationSerializer.Meta):
        pass
