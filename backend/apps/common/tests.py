import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_health_check_ok(api_client):
    resp = api_client.get(reverse("health"))
    assert resp.status_code == 200
    # Test sozlamalarida cache = locmem, shuning uchun "redis" tekshiruvi True.
    assert resp.data == {"status": "ok", "db": True, "redis": True}
