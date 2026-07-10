"""Review (M7.1) testlari — qoidalar, API va Car DTO reyting agregati.

DB-li testlar CI'da ishlaydi (PostGIS kerak).
"""
import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.factories import UserFactory
from apps.bookings.models import BookingStatus
from apps.cars.factories import CarFactory
from apps.chat.factories import ChatBookingFactory
from apps.common.exceptions import DomainError
from apps.reviews import services
from apps.reviews.models import Review

pytestmark = pytest.mark.django_db


def _auth(client, user):
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.fixture
def booking_completed():
    return ChatBookingFactory(status=BookingStatus.COMPLETED)


# --- Servis: sharh qoldirish qoidalari ----------------------------------------
class TestCreateReview:
    def test_renter_reviews_owner(self, booking_completed):
        review = services.create_review(
            booking=booking_completed,
            author=booking_completed.renter,
            rating=5,
            text="Zo'r mashina",
        )
        assert review.target_id == booking_completed.car.owner_id
        assert review.rating == 5

    def test_owner_reviews_renter(self, booking_completed):
        review = services.create_review(
            booking=booking_completed, author=booking_completed.car.owner, rating=4
        )
        assert review.target_id == booking_completed.renter_id

    def test_only_completed(self):
        booking = ChatBookingFactory(status=BookingStatus.ACTIVE)
        with pytest.raises(DomainError):
            services.create_review(booking=booking, author=booking.renter, rating=5)

    def test_stranger_cannot_review(self, booking_completed):
        with pytest.raises(DomainError):
            services.create_review(
                booking=booking_completed, author=UserFactory(), rating=5
            )

    def test_duplicate_blocked(self, booking_completed):
        services.create_review(
            booking=booking_completed, author=booking_completed.renter, rating=5
        )
        with pytest.raises(DomainError):
            services.create_review(
                booking=booking_completed, author=booking_completed.renter, rating=3
            )
        # Ikkinchi ishtirokchi baribir yoza oladi.
        services.create_review(
            booking=booking_completed, author=booking_completed.car.owner, rating=4
        )
        assert Review.objects.filter(booking=booking_completed).count() == 2


# --- API ------------------------------------------------------------------------
class TestReviewApi:
    def _url(self, booking_id):
        return f"/api/bookings/{booking_id}/reviews"

    def test_create_endpoint(self, api_client, booking_completed):
        _auth(api_client, booking_completed.renter)
        resp = api_client.post(
            self._url(booking_completed.id), {"rating": 5, "text": "Yaxshi"}
        )
        assert resp.status_code == 201
        assert resp.data["rating"] == 5
        assert resp.data["author"]["id"] == str(booking_completed.renter_id)

    def test_stranger_gets_404(self, api_client, booking_completed):
        _auth(api_client, UserFactory())
        resp = api_client.post(self._url(booking_completed.id), {"rating": 5})
        assert resp.status_code == 404  # begona resurs → 404 (info-leak yo'q)

    def test_duplicate_409(self, api_client, booking_completed):
        _auth(api_client, booking_completed.renter)
        assert api_client.post(self._url(booking_completed.id), {"rating": 5}).status_code == 201
        resp = api_client.post(self._url(booking_completed.id), {"rating": 4})
        assert resp.status_code == 409
        assert resp.data["error"]["code"] == "already_reviewed"

    @pytest.mark.parametrize("rating", [0, 6, -1])
    def test_rating_bounds_400(self, api_client, booking_completed, rating):
        _auth(api_client, booking_completed.renter)
        resp = api_client.post(self._url(booking_completed.id), {"rating": rating})
        assert resp.status_code == 400

    def test_car_reviews_list(self, api_client, booking_completed):
        services.create_review(
            booking=booking_completed, author=booking_completed.renter, rating=5, text="A"
        )
        # Owner sharhi mashina sahifasida chiqmaydi (renter reytingi uchun).
        services.create_review(
            booking=booking_completed, author=booking_completed.car.owner, rating=1
        )
        _auth(api_client, UserFactory())
        resp = api_client.get(f"/api/cars/{booking_completed.car_id}/reviews")
        assert resp.status_code == 200
        assert resp.data["count"] == 1
        assert resp.data["results"][0]["rating"] == 5


# --- Car DTO reyting agregati ----------------------------------------------------
class TestCarRatingAggregate:
    def test_avg_and_count_from_renter_reviews(self, api_client):
        car = CarFactory()
        b1 = ChatBookingFactory(car=car, status=BookingStatus.COMPLETED)
        b2 = ChatBookingFactory(car=car, status=BookingStatus.COMPLETED)
        services.create_review(booking=b1, author=b1.renter, rating=4)
        services.create_review(booking=b2, author=b2.renter, rating=5)
        # Owner→renter sharhi agregatga KIRMAYDI.
        services.create_review(booking=b1, author=car.owner, rating=1)

        _auth(api_client, UserFactory())
        resp = api_client.get(f"/api/cars/{car.id}")
        assert resp.status_code == 200
        assert resp.data["rating_avg"] == "4.5"
        assert resp.data["rating_count"] == 2

    def test_no_reviews_gives_null(self, api_client):
        car = CarFactory()
        _auth(api_client, UserFactory())
        resp = api_client.get(f"/api/cars/{car.id}")
        assert resp.data["rating_avg"] is None
        assert resp.data["rating_count"] == 0

    def test_list_endpoint_includes_rating(self, api_client):
        car = CarFactory()
        b = ChatBookingFactory(car=car, status=BookingStatus.COMPLETED)
        services.create_review(booking=b, author=b.renter, rating=3)
        _auth(api_client, UserFactory())
        resp = api_client.get("/api/cars")
        row = next(c for c in resp.data["results"] if c["id"] == str(car.id))
        assert row["rating_avg"] == "3.0"
        assert row["rating_count"] == 1
