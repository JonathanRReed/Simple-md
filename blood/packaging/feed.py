"""Write the exact bytes for offline Ed25519 signing. No signing key here."""
from hashlib import sha256
from pathlib import Path
import plistlib
import sys

def body(version, directory):
    text = f"com.jonathanrreed.simplemd-blood {version}\n"
    for system, name in [("macos-arm64","SimpleMD-Blood-macOS-arm64.zip"),
                         ("windows-x64","SimpleMD-Blood-Windows-x64-Setup.exe"),
                         ("linux-x86_64","SimpleMD-Blood-Linux-x64.deb")]:
        data = (directory/name).read_bytes()
        if not 0 < len(data) <= 64*1024*1024:
            raise ValueError(name)
        text += f"{system} {len(data)} {sha256(data).hexdigest()}\n"
    return text.encode("ascii")

if __name__ == "__main__":
    version = plistlib.loads(Path("app/Info.plist").read_bytes())["CFBundleShortVersionString"]
    sys.stdout.buffer.write(body(version,Path(sys.argv[1])))
