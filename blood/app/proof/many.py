"""Exercise multiple independent windows and draft replay in a disposable profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ.get("MAC_SLOT_HELD")
build = Path(__file__).resolve().parents[2] / "build"
build.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=build) as tmp:
    folder = Path(tmp).resolve() / "session-proof"
    folder.mkdir(mode=0o700)
    env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(folder), SIMPLEMD_BLOOD_HOME=tmp+"/settings")
    def run(lines):
        script = folder / "steps"
        script.write_text("\n".join(lines))
        return subprocess.run([sys.argv[1], "--headless-drive", script], env=env, timeout=35,
                              check=True, capture_output=True, text=True).stderr

    paths = [folder / f"note{i}.md" for i in range(20)]
    steps = []
    for i,path in enumerate(paths):
        path.write_bytes(f"original {i}\r\n".encode())
        steps.extend([f"open {path}", "menu 51", f"type Unique prefix {i}."])
        if i in [0,19]:
            steps.append("say")
            if "measure" in sys.argv:
                steps.append("measure documents")
    if "measure" in sys.argv:
        steps.extend(["measure idle", "measure documents"])
    print("load",os.getloadavg(), flush=True)
    output = run(steps + ["menu 7","quit?"])
    print(output,flush=True)
    assert "windows 20 file note19.md" in output
    for i,path in enumerate(paths):
        assert path.read_bytes() == f"Unique prefix {i}.original {i}\r\n".encode(),(path,path.read_bytes())
    logs = folder/".drafts"
    assert not list(logs.glob("*.smd"))
    output = run(["menu 51","type first","menu 2","type second","menu 3","type third","menu 7","quit?"])
    assert len(list(logs.glob("*.smd"))) == 3,output
    output = run(["say","menu 7","quit?"])
    assert "windows 3 " in output and len(list(logs.glob("*.smd"))) == 3, output
    print("20 saved files and three recovered drafts passed")
