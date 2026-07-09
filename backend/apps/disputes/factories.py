import factory

from apps.disputes.models import Dispute, DisputeStatus


class DisputeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Dispute

    booking = factory.SubFactory("apps.chat.factories.ChatBookingFactory")
    opened_by = factory.LazyAttribute(lambda o: o.booking.renter)
    reason = factory.Faker("sentence")
    status = DisputeStatus.PENDING
