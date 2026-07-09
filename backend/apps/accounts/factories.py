import factory

from apps.accounts.models import Role, User


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        django_get_or_create = ("phone",)

    phone = factory.Sequence(lambda n: f"+9989{n:08d}")
    full_name = factory.Faker("name", locale="uz_UZ")
    role = Role.RENTER
    is_verified = False
