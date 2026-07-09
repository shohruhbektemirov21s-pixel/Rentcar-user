from django.core.cache import cache
from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def _db_ok() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return True
    except Exception:  # noqa: BLE001 — health-check'da xatoni yutish maqsadli
        return False


def _redis_ok() -> bool:
    try:
        cache.set("healthz", "1", timeout=5)
        return cache.get("healthz") == "1"
    except Exception:  # noqa: BLE001
        return False


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Liveness/readiness — DB va Redis (cache/celery/channels) ulanishini sinaydi."""
    checks = {"db": _db_ok(), "redis": _redis_ok()}
    healthy = all(checks.values())
    return Response(
        {"status": "ok" if healthy else "degraded", **checks},
        status=200 if healthy else 503,
    )
