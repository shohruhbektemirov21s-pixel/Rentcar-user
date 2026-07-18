from datetime import timedelta

import factory
from django.utils import timezone

from apps.bookings.models import Booking, BookingStatus
from apps.cars.factories import CarFactory
from apps.chat.models import ChatRoom, Message


class ChatBookingFactory(factory.django.DjangoModelFactory):
    """Chat testlari uchun minimal booking (renter + car.owner ishtirokchilar)."""

    class Meta:
        model = Booking

    renter = factory.SubFactory("apps.accounts.factories.UserFactory")
    car = factory.SubFactory(CarFactory)
    # Ikki mustaqil random `future_date` emas: end < start bo'lib qolishi
    # `booking_end_after_start` CHECK'ini tasodifan buzardi (flaky test-data).
    start_date = factory.LazyFunction(lambda: timezone.localdate() + timedelta(days=1))
    end_date = factory.LazyAttribute(lambda o: o.start_date + timedelta(days=3))
    total_price = factory.LazyFunction(lambda: __import__("decimal").Decimal("100000.00"))
    deposit_amount = factory.LazyFunction(lambda: __import__("decimal").Decimal("30000.00"))
    status = BookingStatus.CONFIRMED


class ChatRoomFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ChatRoom

    booking = factory.SubFactory(ChatBookingFactory)


class MessageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Message

    room = factory.SubFactory(ChatRoomFactory)
    sender = factory.LazyAttribute(lambda o: o.room.booking.renter)
    text = factory.Faker("sentence")
    is_read = False
