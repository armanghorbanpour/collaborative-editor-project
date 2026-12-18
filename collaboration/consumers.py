import json

from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from workspaces.models import Room, RoomMember, RoomBan, ProjectFile, YUpdate

class RoomConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.file_id = int(self.scope["url_route"]["kwargs"]["file_id"])
        user = self.scope.get("user")
        if not user or not user.is_authenticated or not await self.can_access(user.id):
            await self.close(code=4403)
            return
        self.group_name = f"workspace_{self.room_id.replace('-', '')}_file_{self.file_id}"
        self.room_group_name = f"workspace_{self.room_id.replace('-', '')}_room"
        self.user_group_name = f"workspace_{self.room_id.replace('-', '')}_user_{user.id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.channel_layer.group_add(self.user_group_name, self.channel_name)
        await self.accept()
        for update in await self.load_updates():
            await self.send(bytes_data=update)

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
        if hasattr(self, "user_group_name"):
            await self.channel_layer.group_discard(self.user_group_name, self.channel_name)
        if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if not bytes_data:
            return
        await self.persist_update(bytes_data)
        await self.channel_layer.group_send(self.group_name, {"type": "document_update", "payload": bytes_data})

    async def document_update(self, event):
        await self.send(bytes_data=event["payload"])

    async def room_event(self, event):
        await self.send(text_data=json.dumps(event["payload"]))

    async def force_disconnect(self, event):
        await self.close(code=4403)

    @database_sync_to_async
    def can_access(self, user_id):
        return (Room.objects.filter(pk=self.room_id).exists()
                and ProjectFile.objects.filter(pk=self.file_id, room_id=self.room_id).exists()
                and RoomMember.objects.filter(room_id=self.room_id, user_id=user_id).exists()
                and not RoomBan.objects.filter(room_id=self.room_id, user_id=user_id).exists())

    @database_sync_to_async
    def load_updates(self):
        prefix = b"FILEYJS1" + int(self.file_id).to_bytes(8, "big")
        rows = [bytes(payload) for payload in YUpdate.objects.filter(room_id=self.room_id).only("update").values_list("update", flat=True)]
        tagged = [payload[len(prefix):] for payload in rows if payload.startswith(prefix)]
        # Backward compatibility: old releases stored one room-wide Yjs document.
        is_main = ProjectFile.objects.filter(pk=self.file_id, room_id=self.room_id, path="main.js").exists()
        legacy = [payload for payload in rows if not payload.startswith(b"FILEYJS1")] if is_main else []
        return legacy + tagged

    @database_sync_to_async
    def persist_update(self, payload):
        tagged_payload = b"FILEYJS1" + int(self.file_id).to_bytes(8, "big") + bytes(payload)
        YUpdate.objects.create(room_id=self.room_id, update=tagged_payload)
