from django.urls import re_path
from .consumers import RoomConsumer

websocket_urlpatterns = [
    re_path(r"ws/workspaces/(?P<room_id>[0-9a-f-]+)/files/(?P<file_id>[0-9]+)/$", RoomConsumer.as_asgi()),
]
