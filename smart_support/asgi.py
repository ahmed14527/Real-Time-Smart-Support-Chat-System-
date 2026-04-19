"""
ASGI config — wires Django Channels into the application.
HTTP requests go through Django's standard stack.
WebSocket connections are routed via channels routing.
"""

import os
import django
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "smart_support.settings")
django.setup()

# Import after setup so apps are ready
from chat.middleware import JWTAuthMiddlewareStack  # noqa: E402
from chat.routing import websocket_urlpatterns       # noqa: E402

application = ProtocolTypeRouter(
    {
        # Standard HTTP — handled by Django views
        "http": get_asgi_application(),
        # WebSocket — validated origin → JWT auth → channel router
        "websocket": AllowedHostsOriginValidator(
            JWTAuthMiddlewareStack(
                URLRouter(websocket_urlpatterns)
            )
        ),
    }
)
