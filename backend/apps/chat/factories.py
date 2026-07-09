import factory

from apps.bookings.models import Booking, BookingStatus
from apps.cars.factories import CarFactory
from apps.chat.models import ChatRoom, Message


class ChatBookingFactory(factory.django.DjangoModelFactory):
    """Chat testlari uchun minimal booking (renter + car.owner ishtirokchilar)."""

    class Meta:
        model = Booking

    renter = factory.SubFactory("apps.accounts.factories.UserFactory")
    car = factory.SubFactory(CarFactory)
    start_date = factory.Faker("future_date")
    end_date = factory.Faker("future_date")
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
