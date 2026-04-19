from rest_framework.permissions import BasePermission


class IsAgentOrAdmin(BasePermission):
    """Allow access only to users with role agent or admin."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.is_agent
        )


class IsAdmin(BasePermission):
    """Allow access only to admins."""

    def has_permission(self, request, view):
        from users.models import User

        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.ADMIN
        )
