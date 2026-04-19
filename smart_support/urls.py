from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),

    # Auth endpoints (JWT)
    path("api/auth/", include("users.urls")),

    # Chat REST endpoints
    path("api/chat/", include("chat.urls")),

    # Support / agent endpoints
    path("api/support/", include("support.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
