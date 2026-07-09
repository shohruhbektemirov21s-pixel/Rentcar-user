import factory
from django.contrib.gis.geos import Point

from apps.accounts.factories import UserFactory
from apps.cars.models import Car, CarStatus


class CarFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Car

    owner = factory.SubFactory(UserFactory)
    brand = "Chevrolet"
    model = "Cobalt"
    year = 2022
    plate_number = factory.Sequence(lambda n: f"01A{n:03d}AA")
    price_per_day = factory.Faker("pydecimal", left_digits=3, right_digits=2, positive=True)
    # Toshkent markazi atrofida (lng, lat).
    location = factory.LazyFunction(lambda: Point(69.2401, 41.2995, srid=4326))
    status = CarStatus.AVAILABLE
