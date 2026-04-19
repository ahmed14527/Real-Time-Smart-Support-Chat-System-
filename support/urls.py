from django.urls import path
from . import views

urlpatterns = [
    path("agents/", views.AgentListView.as_view(), name="agent-list"),
    path("agents/me/", views.AgentDetailView.as_view(), name="agent-me"),
    path("agents/me/toggle/", views.toggle_availability, name="agent-toggle"),
    path("conversations/pending/", views.PendingConversationsView.as_view(), name="pending-conversations"),
    path("conversations/mine/", views.MyConversationsView.as_view(), name="my-conversations"),
]
