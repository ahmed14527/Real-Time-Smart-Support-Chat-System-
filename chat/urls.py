from django.urls import path
from . import views

urlpatterns = [
    path("conversations/", views.ConversationListCreateView.as_view(), name="conversation-list"),
    path("conversations/<uuid:pk>/", views.ConversationDetailView.as_view(), name="conversation-detail"),
    path("conversations/<uuid:conversation_id>/messages/", views.MessageListView.as_view(), name="message-list"),
    path("conversations/<uuid:conversation_id>/assign/", views.assign_agent, name="assign-agent"),
    path("conversations/<uuid:conversation_id>/close/", views.close_conversation, name="close-conversation"),
]
