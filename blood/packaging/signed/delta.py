"""Carry a signature to GitHub without the key: only the changed blocks of a file or an app.

python3 delta.py make OLD NEW DELTA.json
python3 delta.py apply OLD DELTA.json NEW
"""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import sys

BLOCK = 4096


def files(root):
    if root.is_file():
        return {"": root}
    found = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected link: {path}")
        if path.is_file():
            found[path.relative_to(root).as_posix()] = path
    return found


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def make(old, new):
    before, after = files(old), files(new)
    if gone := before.keys() - after.keys():
        raise ValueError(f"Signing removed files: {gone}")
    out = {}
    for name, path in after.items():
        a = before[name].read_bytes() if name in before else b""
        b = path.read_bytes()
        if a == b:
            continue
        blocks = {i: base64.b64encode(b[i:i+BLOCK]).decode() for i in range(0, len(b), BLOCK) if a[i:i+BLOCK] != b[i:i+BLOCK]}
        out[name] = {"old": digest(a), "new": digest(b), "size": len(b), "blocks": blocks}
    return out


def apply(old, delta, new):
    if old.is_dir():
        shutil.copytree(old, new)
    else:
        shutil.copy2(old, new)
    for name, change in delta.items():
        path = new/name if name else new
        a = path.read_bytes() if path.exists() else b""
        if digest(a) != change["old"]:
            raise ValueError(f"Another build: {name or old}")
        b = bytearray(a[:change["size"]].ljust(change["size"], b"\0"))
        for at, text in change["blocks"].items():
            raw = base64.b64decode(text)
            b[int(at):int(at)+len(raw)] = raw
        if digest(b) != change["new"]:
            raise ValueError(f"Damaged signature: {name or old}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b)


if __name__ == "__main__":
    kind, *paths = sys.argv[1:]
    a, b, c = map(Path, paths)
    if kind == "make":
        c.write_text(json.dumps(make(a, b), indent=0)+"\n")
    elif kind == "apply":
        apply(a, json.loads(b.read_text()), c)
    else:
        raise SystemExit(__doc__)
