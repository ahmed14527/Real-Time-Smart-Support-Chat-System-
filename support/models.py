from django.db import models
from django.conf import settings


class Agent(models.Model):
    """
    Agent profile — extends a User with support-specific state.
    A user must have role='agent' or role='admin' to be created here.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="agent_profile",
    )
    is_available = models.BooleanField(default=True)
    max_concurrent_chats = models.PositiveSmallIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Agent"
        verbose_name_plural = "Agents"

    def __str__(self) -> str:
        return f"Agent: {self.user.username} ({'available' if self.is_available else 'busy'})"

    @property
    def active_conversation_count(self) -> int:
        from chat.models import Conversation

        return Conversation.objects.filter(
            assigned_agent=self.user,
            status=Conversation.Status.OPEN,
        ).count()

    @property
    def can_accept_chat(self) -> bool:
        return self.is_available and self.active_conversation_count < self.max_concurrent_chats
