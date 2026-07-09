"""ASGI kirish nuqtasi — HTTP (Django) + WebSocket (Channels, M4).

WebSocket ulanishlari JWTAuthMiddleware (query-param token) orqali
autentifikatsiya qilinadi va chat.routing marshrutlariga yo'naltiriladi.
"""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

# Django ASGI ilovasi Channels/model importlaridan oldin yuklanishi kerak.
django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402

from apps.chat.middleware import JWTAuthMiddleware  # noqa: E402
from apps.chat.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": JWTAuthMiddleware(URLRouter(websocket_urlpatterns)),
    }
)
