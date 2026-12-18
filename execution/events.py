from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def room_group_name(room_id):
    return f"workspace_{str(room_id).replace('-', '')}_room"


def broadcast_room_event(room_id, payload):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        room_group_name(room_id),
        {"type": "room_event", "payload": payload},
    )
