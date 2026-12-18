import uuid
from urllib.parse import urlparse
from django.contrib import messages
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from .forms import RoomForm
from execution.locks import get_active_room_run
from .models import Room, RoomMember, ProjectFile, RoomAccessRequest, RoomBan

@login_required
def dashboard(request):
    rooms = Room.objects.filter(Q(members__user=request.user) | Q(owner=request.user)).distinct().order_by("-created_at")
    return render(request, "workspaces/dashboard.html", {"rooms": rooms})

@login_required
def join_by_link(request):
    if request.method == "POST":
        raw = (request.POST.get("room_link") or "").strip()
        # Accept a full local URL, a relative room URL, or the room UUID itself.
        candidate = urlparse(raw).path.rstrip("/").split("/")[-1] if "://" in raw else raw.rstrip("/").split("/")[-1]
        try:
            room_id = uuid.UUID(candidate)
        except (ValueError, AttributeError):
            messages.error(request, "The room link or ID is invalid.")
            return redirect("dashboard")
        room = get_object_or_404(Room, pk=room_id)
        if RoomBan.objects.filter(room=room, user=request.user).exists():
            messages.error(request, "You are blocked from accessing this room.")
            return redirect("dashboard")
        if RoomMember.objects.filter(room=room, user=request.user).exists():
            return redirect("editor", room_id=room.id)
        req, _ = RoomAccessRequest.objects.get_or_create(room=room, user=request.user)
        if req.status == RoomAccessRequest.APPROVED:
            RoomMember.objects.get_or_create(room=room, user=request.user)
            return redirect("editor", room_id=room.id)
        if req.status == RoomAccessRequest.REJECTED:
            req.status = RoomAccessRequest.PENDING
            req.save(update_fields=["status", "updated_at"])
        messages.success(request, "Your access request has been sent to the room owner. You can join after approval.")
        return redirect("dashboard")
    return redirect("dashboard")

@login_required
def create_room(request):
    form = RoomForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        room = form.save(commit=False)
        room.owner = request.user
        room.slug = slugify(room.name)[:100] or "workspace"
        base, suffix = room.slug, 2
        while Room.objects.filter(slug=room.slug).exists():
            room.slug = f"{base[:94]}-{suffix}"
            suffix += 1
        room.save()
        RoomMember.objects.get_or_create(room=room, user=request.user)
        ProjectFile.objects.get_or_create(room=room, path="main.js")
        messages.success(request, "Room created successfully.")
        return redirect("editor", room_id=room.id)
    return render(request, "workspaces/create_room.html", {"form": form})

@login_required
def join_room(request, room_id):
    room = get_object_or_404(Room, pk=room_id)
    if RoomBan.objects.filter(room=room, user=request.user).exists():
        raise Http404("You are blocked from accessing this room.")
    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        RoomAccessRequest.objects.get_or_create(room=room, user=request.user)
        messages.info(request, "Your access request has been sent to the room owner.")
        return redirect("dashboard")
    RoomMember.objects.get_or_create(room=room, user=request.user)
    return redirect("editor", room_id=room.id)

@login_required
def editor(request, room_id):
    room = get_object_or_404(Room, pk=room_id)
    membership = RoomMember.objects.filter(room=room, user=request.user).exists()
    if not membership:
        if RoomBan.objects.filter(room=room, user=request.user).exists():
            raise Http404("You are blocked from accessing this room.")
        RoomAccessRequest.objects.get_or_create(room=room, user=request.user)
        messages.info(request, "Your request must be approved before you can enter this room.")
        return redirect("dashboard")
    # The requester has now entered successfully; consume the approval so a later
    # dashboard visit does not redirect them into this room again.
    RoomAccessRequest.objects.filter(
        room=room, user=request.user, status=RoomAccessRequest.APPROVED
    ).delete()
    files = list(room.files.values("id", "path", "content"))
    stored_updates = list(room.y_updates.values_list("update", flat=True))
    for item in files:
        prefix = b"FILEYJS1" + int(item["id"]).to_bytes(8, "big")
        item["has_updates"] = any(bytes(payload).startswith(prefix) for payload in stored_updates)
    members = room.members.select_related("user")
    pending_requests = room.access_requests.filter(status=RoomAccessRequest.PENDING).select_related("user") if room.owner_id == request.user.id else []
    return render(request, "editor/editor.html", {"room": room, "files_json": files, "room_members": members, "is_owner": room.owner_id == request.user.id, "pending_requests": pending_requests})

@login_required
@require_POST
def create_file(request, room_id):
    room = get_object_or_404(Room, pk=room_id)
    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        raise Http404()
    path = (request.POST.get("path") or "").strip().replace("\\", "/")
    if not path or path.startswith("/") or ".." in path.split("/") or len(path) > 300:
        return JsonResponse({"error": "The file path is invalid."}, status=400)
    obj, created = ProjectFile.objects.get_or_create(room=room, path=path)
    return JsonResponse({"id": obj.id, "path": obj.path, "content": obj.content, "created": created})

@login_required
@require_POST
def delete_file(request, room_id, file_id):
    room = get_object_or_404(Room, pk=room_id)
    if room.owner_id != request.user.id:
        return JsonResponse({"error": "Only the room owner can delete files."}, status=403)
    obj = get_object_or_404(ProjectFile, room=room, id=file_id)
    if room.files.count() <= 1:
        return JsonResponse({"error": "At least one file must remain in the room."}, status=400)
    obj.delete()
    return JsonResponse({"ok": True})

@login_required
@require_POST
def delete_room(request, room_id):
    room = get_object_or_404(Room, pk=room_id, owner=request.user)
    room.delete()
    messages.success(request, "The room and all related data have been deleted.")
    return redirect("dashboard")

@login_required
@require_POST
def review_access_request(request, room_id, request_id):
    room = get_object_or_404(Room, pk=room_id, owner=request.user)
    access_request = get_object_or_404(RoomAccessRequest, pk=request_id, room=room)
    decision = request.POST.get("decision")
    if decision == "approve":
        access_request.status = RoomAccessRequest.APPROVED
        access_request.save(update_fields=["status", "updated_at"])
        RoomMember.objects.get_or_create(room=room, user=access_request.user)
        RoomBan.objects.filter(room=room, user=access_request.user).delete()
        messages.success(request, f"The request from {access_request.user.username} was approved.")
    elif decision == "reject":
        access_request.status = RoomAccessRequest.REJECTED
        access_request.save(update_fields=["status", "updated_at"])
        messages.info(request, "The access request was rejected.")
    return redirect("editor", room_id=room.id)

@login_required
@require_POST
def remove_member(request, room_id, user_id):
    room = get_object_or_404(Room, pk=room_id, owner=request.user)
    if user_id == request.user.id:
        return JsonResponse({"error": "The room owner cannot be removed."}, status=400)
    RoomMember.objects.filter(room=room, user_id=user_id).delete()
    # Immediately close every active WebSocket belonging to this user in this room.
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"workspace_{str(room.id).replace('-', '')}_user_{user_id}",
        {"type": "force_disconnect"}
    )
    if request.POST.get("ban") == "1":
        RoomBan.objects.get_or_create(room=room, user_id=user_id)
        RoomAccessRequest.objects.filter(room=room, user_id=user_id).update(status=RoomAccessRequest.REJECTED)
    return JsonResponse({"ok": True, "banned": request.POST.get("ban") == "1"})

@login_required
def room_info(request, room_id):
    room = get_object_or_404(Room, pk=room_id)
    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        raise Http404()
    members = list(room.members.select_related("user").values("user_id", "user__username"))
    data = {"name": room.name, "members": members, "owner": room.owner.username if room.owner else None, "active_run": get_active_room_run(room.id)}
    if room.owner_id == request.user.id:
        data["pending_requests"] = list(room.access_requests.filter(status=RoomAccessRequest.PENDING).values("id", "user__username"))
        data["banned_users"] = list(room.bans.select_related("user").values("user_id", "user__username"))
    return JsonResponse(data)



@login_required
@require_POST
def rename_file(request, room_id, file_id):
    room = get_object_or_404(Room, pk=room_id)
    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        raise Http404()
    obj = get_object_or_404(ProjectFile, room=room, id=file_id)
    path = (request.POST.get("path") or "").strip().replace("\\", "/")
    if not path or path.startswith("/") or ".." in path.split("/") or len(path) > 300:
        return JsonResponse({"error": "The file name is invalid."}, status=400)
    if ProjectFile.objects.filter(room=room, path=path).exclude(pk=obj.pk).exists():
        return JsonResponse({"error": "A file with this name already exists."}, status=409)
    obj.path = path
    obj.save(update_fields=["path", "updated_at"])
    return JsonResponse({"id": obj.id, "path": obj.path})

@login_required
@require_POST
def save_file_content(request, room_id, file_id):
    room = get_object_or_404(Room, pk=room_id)
    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        raise Http404()
    obj = get_object_or_404(ProjectFile, room=room, id=file_id)
    obj.content = request.POST.get("content", "")
    obj.save(update_fields=["content", "updated_at"])
    return JsonResponse({"ok": True})

@login_required
def download_file(request, room_id, file_id):
    from django.http import HttpResponse
    room = get_object_or_404(Room, pk=room_id)
    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        raise Http404()
    obj = get_object_or_404(ProjectFile, room=room, id=file_id)
    response = HttpResponse(obj.content, content_type="text/plain; charset=utf-8")
    from urllib.parse import quote
    response["Content-Disposition"] = "attachment; filename*=UTF-8''" + quote(obj.path.split("/")[-1])
    return response

@login_required
@require_POST
def unban_member(request, room_id, user_id):
    room = get_object_or_404(Room, pk=room_id, owner=request.user)
    RoomBan.objects.filter(room=room, user_id=user_id).delete()
    return JsonResponse({"ok": True})


@login_required
def my_access_requests(request):
    requests_qs = RoomAccessRequest.objects.filter(
        user=request.user,
        status__in=[RoomAccessRequest.PENDING, RoomAccessRequest.APPROVED]
    ).select_related("room").order_by("-updated_at")[:20]

    payload = []
    for item in requests_qs:
        # An approval is actionable only while the requester is still a room
        # member. A stale APPROVED request (for example, after being kicked)
        # must not send the browser back to editor(), which redirects non-members
        # to the dashboard and would create an endless navigation loop.
        if item.status == RoomAccessRequest.APPROVED and not RoomMember.objects.filter(
            room_id=item.room_id, user_id=request.user.id
        ).exists():
            continue

        payload.append({
            "room_id": str(item.room_id),
            "room_name": item.room.name,
            "status": item.status,
            "url": f"/rooms/{item.room_id}/",
        })

    return JsonResponse({"requests": payload})
