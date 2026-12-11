from django.urls import re_path
from .consumers import RoomConsumer

websocket_urlpatterns = [
    re_path(r"ws/room/(?P<room_name>[a-zA-Z0-9_-]+)/$", RoomConsumer.as_asgi()),
]
