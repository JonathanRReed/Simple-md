"""Compare the bytes from a local picture with the data URL in a headless export."""
import base64
import binascii
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder).resolve()
    env = dict(os.environ, HOME=str(root), SIMPLEMD_BLOOD_HOME=str(root),
               SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    note = root / "art.md"
    output = root / "art.html"

    def export(path, data):
        path.write_bytes(data)
        note.write_text(f"![Boat](boat%20photo.{path.suffix[1:]})\n")
        output.unlink(missing_ok=True)
        subprocess.run([exe, "--headless-render", note, output, "--html"],
                       env=env, timeout=12, check=True, stdout=subprocess.DEVNULL)
        found = re.search(r'data:image/([a-z]+);base64,([^"]+)', output.read_text())
        assert found, path
        return found[1], base64.b64decode(found[2], validate=True)

    for kind in ("png", "jpeg", "gif", "webp", "avif"):
        path = root / ("boat photo." + kind)
        subprocess.run(["magick", "-size", "9x7", "xc:navy", "-strip", path], check=True)
        data = path.read_bytes()
        assert export(path, data) == (kind, data), kind
        print(kind, len(data), "bytes identical", flush=True)
        marker = b"GPS coordinates 41.00"
        if kind == "png":
            chunk = b"tEXtComment\0" + marker
            metadata = (data[:33] + struct.pack(">I", len(chunk)-4) + chunk +
                        struct.pack(">I", binascii.crc32(chunk)) + data[33:])
        elif kind == "jpeg":
            chunk = b"Exif\0\0" + marker
            metadata = data[:2] + b"\xff\xe1" + struct.pack(">H", len(chunk)+2) + chunk + data[2:]
        elif kind == "gif":
            metadata = data[:-1] + b"\x21\xfe" + bytes([len(marker)]) + marker + b"\0;"
        elif kind == "webp":
            tail = b"XMP " + struct.pack("<I", len(marker)) + marker + b"\0"*(len(marker)%2)
            metadata = data[:4] + struct.pack("<I", len(data)+len(tail)-8) + data[8:] + tail
        else:
            metadata = data + struct.pack(">I", 8+len(marker)) + b"Exif" + marker
        mime, pixels = export(path, metadata)
        assert mime == "png" and pixels.startswith(b"\x89PNG") and marker not in pixels, kind
