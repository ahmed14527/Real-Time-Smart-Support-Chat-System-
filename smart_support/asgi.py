"""
ASGI config — wires Django Channels into the application.
HTTP requests go through Django's standard stack.
WebSocket connections are routed via channels routing.
"""

import os
import django
from django.conf import settings
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "smart_support.settings")
django.setup()

# Import after setup so apps are ready
from chat.middleware import JWTAuthMiddlewareStack  # noqa: E402
from chat.routing import websocket_urlpatterns       # noqa: E402

ws_stack = JWTAuthMiddlewareStack(URLRouter(websocket_urlpatterns))

# In production, wrap with origin validator to reject cross-origin WS requests.
# In development (DEBUG=True), skip it so testing tools (Postman, wscat, browser
# devtools) can connect without needing to spoof an Origin header.
if not settings.DEBUG:
    ws_stack = AllowedHostsOriginValidator(ws_stack)

application = ProtocolTypeRouter(
    {
        "http": get_asgi_application(),
        "websocket": ws_stack,
    }
)
