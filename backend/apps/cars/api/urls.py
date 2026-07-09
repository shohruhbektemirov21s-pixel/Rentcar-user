from rest_framework.routers import SimpleRouter

from .views import CarViewSet

router = SimpleRouter(trailing_slash=False)
router.register("cars", CarViewSet, basename="car")

app_name = "cars"
urlpatterns = router.urls
