from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from chat.models import Conversation
from chat.serializers import ConversationSerializer
from .models import Agent
from .permissions import IsAgentOrAdmin, IsAdmin
from .serializers import AgentSerializer


class AgentListView(generics.ListAPIView):
    """Admin-only — list all agents with availability info."""

    queryset = Agent.objects.select_related("user").all()
    serializer_class = AgentSerializer
    permission_classes = [IsAdmin]


class AgentDetailView(generics.RetrieveUpdateAPIView):
    """Agent can update their own availability."""

    serializer_class = AgentSerializer
    permission_classes = [IsAgentOrAdmin]

    def get_object(self):
        agent, _ = Agent.objects.get_or_create(user=self.request.user)
        return agent


class PendingConversationsView(generics.ListAPIView):
    """
    Agents see all conversations awaiting a human reply.
    This is the primary view powering the agent dashboard.
    """

    serializer_class = ConversationSerializer
    permission_classes = [IsAgentOrAdmin]

    def get_queryset(self):
        return Conversation.objects.filter(
            status=Conversation.Status.PENDING
        ).select_related("user", "assigned_agent")


class MyConversationsView(generics.ListAPIView):
    """Returns conversations currently assigned to the requesting agent."""

    serializer_class = ConversationSerializer
    permission_classes = [IsAgentOrAdmin]

    def get_queryset(self):
        return Conversation.objects.filter(
            assigned_agent=self.request.user,
            status=Conversation.Status.OPEN,
        ).select_related("user")


@api_view(["POST"])
@permission_classes([IsAgentOrAdmin])
def toggle_availability(request):
    """Quick toggle for agent availability."""
    agent, _ = Agent.objects.get_or_create(user=request.user)
    agent.is_available = not agent.is_available
    agent.save(update_fields=["is_available"])
    return Response({"is_available": agent.is_available})
