from django.urls import path

from .views import MessageListCreateView, RoomListCreateView, RoomReadView

app_name = "chat"

urlpatterns = [
    path("chat/rooms", RoomListCreateView.as_view(), name="rooms"),
    path("chat/rooms/<uuid:pk>/messages", MessageListCreateView.as_view(), name="messages"),
    path("chat/rooms/<uuid:pk>/read", RoomReadView.as_view(), name="read"),
]
