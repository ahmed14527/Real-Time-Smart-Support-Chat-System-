from django.contrib import admin
from .models import Agent


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ("user", "is_available", "max_concurrent_chats", "active_conversation_count")
    list_filter = ("is_available",)
    search_fields = ("user__username",)
