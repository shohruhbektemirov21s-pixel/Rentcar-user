from django.urls import path

from .views import KycStatusView, StartMyIdView

app_name = "kyc"

urlpatterns = [
    path("myid/start", StartMyIdView.as_view(), name="myid-start"),
    path("status", KycStatusView.as_view(), name="status"),
]
