"""The store's own code for a file share, against a server that loses its answers or gives a file number out twice."""
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/"answers"
    extra = ["-framework", "CoreFoundation", "-framework", "CoreServices"] if sys.platform == "darwin" else ["-pthread"]
    subprocess.run(["cc", "-I", here.parents[1]/"pkg/store/native", here/"share_answers.c", "-o", exe, *extra], check=True)
    folder = Path(tmp)/"share"
    folder.mkdir()
    sys.exit(subprocess.run([exe, folder]).returncode)
