"""Native filesystem fixtures for the shared headless proofs."""
from contextlib import contextmanager
import os
import subprocess
import sys


def desk_path(path):
    """The state file stores slash paths on the current volume."""
    return path.as_posix()[2:] if sys.platform == "win32" else str(path)


@contextmanager
def unreadable(path):
    if sys.platform == "win32":
        # chmod on Windows controls only the read-only attribute.
        user = subprocess.check_output(["whoami"], text=True).strip()
        def acl(*args):
            subprocess.run(["icacls", path, *args], check=True, capture_output=True)
        acl("/deny", user + ":(RD)")
        try:
            try:
                path.read_bytes()
            except PermissionError:
                pass
            else:
                raise AssertionError(path)
            yield
        finally:
            acl("/remove:d", user)
    else:
        mode = path.stat().st_mode
        path.chmod(0)
        try:
            assert not os.access(path, os.R_OK)
            yield
        finally:
            path.chmod(mode)


def nonregular(path):
    # Win32 named pipes live in a separate namespace, outside the note tree.
    if sys.platform == "win32":
        path.mkdir()
    else:
        os.mkfifo(path)
