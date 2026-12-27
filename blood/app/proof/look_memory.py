"""Use LOOK_MEMORY=1 READER_PAINT=prepare in the measurement copy only."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
assert os.environ["MAC_SLOT_HELD"]
exe=Path(sys.argv[1]).resolve()
out=exe.parent
sample=(Path(__file__).resolve().parents[2]/"spikes/page/sample.md").read_bytes()
with tempfile.TemporaryDirectory(dir=out) as folder:
    tmp=Path(folder)
    notes=[tmp/f"tab{i}.md" for i in range(10)]
    for i,note in enumerate(notes):
        note.write_bytes(f"# Trail {i}\n\n".encode()+sample)
    steps=tmp/"steps"
    steps.write_text("tabs "+"\n".join(map(str,notes)))
    for i in range(3):
        for old in ([0,1] if i%2==0 else [1,0]):
            log=out/f"room-{old}-{i}.log"
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(tmp/log.stem),SIMPLEMD_BLOOD_DRAW="cpu")
            if old: env["LOOK_OLD_ROOM"]="1"
            if not log.exists() or "mark 26 " not in log.read_text():
                with log.open("w") as stream:
                    status=subprocess.run([Path(__file__).resolve().parents[2]/"tools/when-free",exe,"--window-drive",steps],
                                          stderr=stream,env=env,timeout=18)
                assert not status.returncode,log.read_text()[-400:]
            lines=log.read_text().splitlines()
            rest=[l.split()[3] for l in lines if l.startswith(("mark 12 ","mark 26 "))]
            buffers=next(int(l.split()[1]) for l in reversed(lines) if l.startswith("buffers "))
            (out/f"room-{old}-{i}.txt").write_text(f"old {old} {rest} buffers {buffers} load {os.getloadavg()}\n")
