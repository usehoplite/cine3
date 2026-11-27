import errno
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


def read_record(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def write_record(path, value):
    temporary = path.with_name(f"{path.name}.{uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(value) + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def exclusive(path, timeout=0):
    deadline = time.monotonic() + timeout
    with path.open("a+b") as handle:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                    raise
                if time.monotonic() >= deadline:
                    raise BlockingIOError(f"Busy: {path}") from error
                time.sleep(0.05)
        yield


def current_session(scratch: Path):
    runtime = scratch / ".cine3" / "mcp"
    record = read_record(runtime / "session.json")
    if not record or record["project"] != str(scratch.resolve()):
        return None
    try:
        with exclusive(runtime / "blender.lock"):
            return None
    except BlockingIOError:
        return record
