from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer
from support.permissions import IsAgentOrAdmin


class ConversationListCreateView(generics.ListCreateAPIView):
    """
    GET  — customer sees their own conversations; agents/admins see all.
    POST — customer creates a new conversation.
    """

    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_agent:
            return Conversation.objects.select_related("user", "assigned_agent").all()
        return Conversation.objects.filter(user=user).select_related("assigned_agent")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ConversationDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_agent:
            return Conversation.objects.all()
        return Conversation.objects.filter(user=user)


class MessageListView(generics.ListAPIView):
    """Returns paginated messages for a given conversation."""

    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        conv_id = self.kwargs["conversation_id"]
        user = self.request.user
        if user.is_agent:
            qs = Message.objects.filter(conversation_id=conv_id)
        else:
            qs = Message.objects.filter(
                conversation_id=conv_id, conversation__user=user
            )
        return qs.select_related("sender")


@api_view(["POST"])
@permission_classes([IsAgentOrAdmin])
def assign_agent(request, conversation_id):
    """Agent claims or is assigned to a pending conversation."""
    try:
        conversation = Conversation.objects.get(pk=conversation_id)
    except Conversation.DoesNotExist:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

    conversation.assigned_agent = request.user
    conversation.status = Conversation.Status.OPEN
    conversation.save(update_fields=["assigned_agent", "status", "updated_at"])

    return Response(ConversationSerializer(conversation, context={"request": request}).data)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def close_conversation(request, conversation_id):
    """Close a conversation — customer closes their own; agents close any."""
    try:
        if request.user.is_agent:
            conversation = Conversation.objects.get(pk=conversation_id)
        else:
            conversation = Conversation.objects.get(pk=conversation_id, user=request.user)
    except Conversation.DoesNotExist:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

    conversation.status = Conversation.Status.CLOSED
    conversation.save(update_fields=["status", "updated_at"])

    return Response({"detail": "Conversation closed."})
