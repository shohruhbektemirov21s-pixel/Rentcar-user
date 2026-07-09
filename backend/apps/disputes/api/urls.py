from django.urls import path

from .views import (
    DisputeDetailView,
    DisputeListView,
    DisputeResolveView,
    OpenDisputeView,
)

app_name = "disputes"

urlpatterns = [
    path("bookings/<uuid:booking_id>/dispute", OpenDisputeView.as_view(), name="open"),
    path("disputes", DisputeListView.as_view(), name="list"),
    path("disputes/<uuid:pk>", DisputeDetailView.as_view(), name="detail"),
    path("disputes/<uuid:pk>/resolve", DisputeResolveView.as_view(), name="resolve"),
]
