"""Ildiz URL konfiguratsiyasi."""
from django.contrib import admin
from django.urls import include, path

from apps.common.views import health_check

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health", health_check, name="health"),
    path("api/auth/", include("apps.accounts.api.urls")),
    path("api/kyc/", include("apps.kyc.api.urls")),
    path("api/", include("apps.cars.api.urls")),
    path("api/", include("apps.bookings.api.urls")),
    path("api/", include("apps.notifications.api.urls")),
    path("api/", include("apps.chat.api.urls")),
    path("api/", include("apps.disputes.api.urls")),
    path("api/", include("apps.reviews.api.urls")),
    path("api/", include("apps.payments.api.urls")),
]
