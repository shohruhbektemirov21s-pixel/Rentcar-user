from django.urls import path

from .views import PayoutListView, PayoutMarkPaidView

app_name = "payments"

urlpatterns = [
    path("payouts", PayoutListView.as_view(), name="payout-list"),
    path("payouts/<uuid:pk>/mark-paid", PayoutMarkPaidView.as_view(), name="payout-mark-paid"),
]
