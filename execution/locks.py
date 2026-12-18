from threading import RLock


_guard = RLock()
_active_runs = {}


def acquire_room_run(room_id, run_data):
    key = str(room_id)
    with _guard:
        current = _active_runs.get(key)
        if current is not None:
            return False, dict(current)
        _active_runs[key] = dict(run_data)
        return True, dict(run_data)


def get_active_room_run(room_id):
    with _guard:
        current = _active_runs.get(str(room_id))
        return dict(current) if current is not None else None


def finish_room_run(room_id, run_id, notify_idle=None):
    key = str(room_id)
    with _guard:
        current = _active_runs.get(key)
        if current is None or current.get("run_id") != run_id:
            return False
        del _active_runs[key]
        if notify_idle is not None:
            notify_idle()
        return True
