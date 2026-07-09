"""WebSocket uchun JWT autentifikatsiya middleware.

React Native WebSocket'ga header qo'yib bo'lmaydi — shuning uchun access JWT
`?token=` query parametrida uzatiladi. Bu middleware tokenni tekshiradi va
`scope["user"]` ni o'rnatadi; token yaroqsiz bo'lsa — AnonymousUser (consumer
uni 4401 bilan yopadi).
"""
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser


@database_sync_to_async
def _get_user(token: str):
    from rest_framework_simplejwt.exceptions import TokenError
    from rest_framework_simplejwt.tokens import AccessToken

    User = get_user_model()
    try:
        access = AccessToken(token)
        user = User.objects.get(pk=access["user_id"])
    except (TokenError, KeyError, User.DoesNotExist, ValueError):
        return AnonymousUser()
    if not user.is_active:
        return AnonymousUser()
    return user


class JWTAuthMiddleware:
    """Query paramdagi `token` bo'yicha scope["user"] ni to'ldiradi."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        query = parse_qs(scope.get("query_string", b"").decode())
        token = query.get("token", [None])[0]
        scope["user"] = await _get_user(token) if token else AnonymousUser()
        return await self.inner(scope, receive, send)
