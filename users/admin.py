from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "is_online", "last_seen", "is_staff")
    list_filter = ("role", "is_online", "is_staff")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Support Profile", {"fields": ("role", "avatar", "is_online", "last_seen")}),
    )
