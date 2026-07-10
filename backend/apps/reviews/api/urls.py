from django.urls import path

from .views import CarReviewListView, CreateReviewView

app_name = "reviews"

urlpatterns = [
    path("bookings/<uuid:booking_id>/reviews", CreateReviewView.as_view(), name="create"),
    path("cars/<uuid:car_id>/reviews", CarReviewListView.as_view(), name="car-list"),
]
