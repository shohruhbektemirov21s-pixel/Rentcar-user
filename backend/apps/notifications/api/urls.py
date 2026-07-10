from django.urls import path

from .views import PushTokenView

app_name = "notifications"

urlpatterns = [
    path("notifications/push-tokens", PushTokenView.as_view(), name="push-tokens"),
]
