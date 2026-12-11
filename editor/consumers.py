from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Room, YUpdate
import re

class RoomConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_name = self.scope["url_route"]["kwargs"]["room_name"]
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", self.room_name):
            await self.close(code=4400)
            return
        self.group_name = f"room_{self.room_name}"
        await self.ensure_room()
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # Send persisted CRDT updates. Updates arriving concurrently through the group
        # are safe because Y.applyUpdate is idempotent/commutative.
        for update in await self.load_updates():
            await self.send(bytes_data=update)

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        # The client protocol is intentionally binary-only: one WebSocket binary frame
        # contains one encoded Yjs document update.
        if bytes_data is None or not bytes_data:
            return
        await self.persist_update(bytes_data)
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "room.update", "payload": bytes_data},
        )

    async def room_update(self, event):
        await self.send(bytes_data=event["payload"])

    @database_sync_to_async
    def ensure_room(self):
        Room.objects.get_or_create(name=self.room_name)

    @database_sync_to_async
    def load_updates(self):
        room = Room.objects.get(name=self.room_name)
        return [bytes(item.update) for item in YUpdate.objects.filter(room=room).only("update")]

    @database_sync_to_async
    def persist_update(self, payload):
        room = Room.objects.get(name=self.room_name)
        YUpdate.objects.create(room=room, update=payload)
