from django.urls import re_path
from . import consumers

# WebSocket URL patterns — registered in asgi.py
websocket_urlpatterns = [
    # ws://host/ws/chat/<conversation-uuid>/
    re_path(
        r"^ws/chat/(?P<conversation_id>[0-9a-f-]+)/$",
        consumers.ChatConsumer.as_asgi(),
    ),
]
