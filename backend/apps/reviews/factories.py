import factory

from apps.bookings.models import BookingStatus
from apps.reviews.models import Review


class ReviewFactory(factory.django.DjangoModelFactory):
    """Renter → owner yo'nalishidagi sharh (default)."""

    class Meta:
        model = Review

    booking = factory.SubFactory(
        "apps.chat.factories.ChatBookingFactory", status=BookingStatus.COMPLETED
    )
    author = factory.LazyAttribute(lambda o: o.booking.renter)
    target = factory.LazyAttribute(lambda o: o.booking.car.owner)
    rating = 5
    text = factory.Faker("sentence")
