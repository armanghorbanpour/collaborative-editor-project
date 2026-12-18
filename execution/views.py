import logging
import uuid

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from workspaces.models import ProjectFile, Room, RoomBan, RoomMember
from .events import broadcast_room_event
from .locks import acquire_room_run, finish_room_run
from .providers.base import ExecutionProviderError
from .services import execute_code
from .validators import ExecutionRequestError, parse_execution_request


logger = logging.getLogger(__name__)


@login_required
@require_POST
def run_code(request, room_id):
    room = get_object_or_404(Room, pk=room_id)
    if RoomBan.objects.filter(room=room, user=request.user).exists():
        return JsonResponse({"error": "You do not have access to this room."}, status=403)
    if not RoomMember.objects.filter(room=room, user=request.user).exists():
        return JsonResponse({"error": "You are not a member of this room."}, status=403)

    try:
        payload = parse_execution_request(request)
    except ExecutionRequestError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    project_file = get_object_or_404(ProjectFile, pk=payload["file_id"], room=room)
    run_id = str(uuid.uuid4())
    run_state = {
        "run_id": run_id,
        "status": "running",
        "file": project_file.path,
        "language": payload["language"],
        "executed_by": request.user.username,
        "started_at": timezone.now().isoformat(),
    }

    acquired, active_run = acquire_room_run(room.id, run_state)
    if not acquired:
        return JsonResponse({
            "error": "A code execution is already running in this room.",
            "active_run": active_run,
        }, status=409)

    result = None
    response_status = 200
    try:
        broadcast_room_event(room.id, {
            "type": "execution_status",
            **run_state,
        })
        result = execute_code(
            language=payload["language"],
            code=payload["code"],
            stdin=payload["input"],
        )
    except ExecutionProviderError as exc:
        response_status = 502
        result = {
            "status": "error",
            "output": "",
            "error": str(exc),
            "exit_code": None,
            "time": None,
            "memory": None,
        }
    except Exception:
        logger.exception("Unexpected code execution failure for room %s", room.id)
        response_status = 502
        result = {
            "status": "error",
            "output": "",
            "error": "An unexpected server error occurred while executing the code.",
            "exit_code": None,
            "time": None,
            "memory": None,
        }
    finally:
        if result is None:
            result = {
                "status": "error",
                "output": "",
                "error": "Execution ended without a result.",
                "exit_code": None,
                "time": None,
                "memory": None,
            }
        completed_at = timezone.now().isoformat()
        try:
            broadcast_room_event(room.id, {
                "type": "execution_result",
                "run_id": run_id,
                "file": project_file.path,
                "language": payload["language"],
                "executed_by": request.user.username,
                "result": result,
                "completed_at": completed_at,
            })
        except Exception:
            logger.exception("Could not broadcast execution result for room %s", room.id)
        finally:
            try:
                finish_room_run(
                    room.id,
                    run_id,
                    lambda: broadcast_room_event(room.id, {
                        "type": "execution_status",
                        "status": "idle",
                        "run_id": run_id,
                    }),
                )
            except Exception:
                logger.exception("Could not release or broadcast execution status for room %s", room.id)

    return JsonResponse({"run_id": run_id, "result": result}, status=response_status)
