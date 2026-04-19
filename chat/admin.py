from django.contrib import admin
from .models import Conversation, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ("id", "sender", "sender_type", "content", "is_seen", "timestamp")


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "assigned_agent", "status", "created_at", "updated_at")
    list_filter = ("status",)
    search_fields = ("user__username", "assigned_agent__username")
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "sender_type", "content", "is_seen", "timestamp")
    list_filter = ("sender_type", "is_seen")
    search_fields = ("content",)
