import concurrent.futures
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1])
count = int(sys.argv[2])
start = time.monotonic()


def run(seed):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp)/"session-proof"
        root.mkdir(mode=0o700)
        (Path(tmp)/"settings").mkdir(mode=0o700)
        (Path(tmp)/"settings/config").write_text("autosave = "+("true" if seed%2==0 else "false")+"\n")
        steps = []
        for j in range(3):
            path = root/f"{j}.md"
            path.write_text(f"note{j}")
            steps.extend([f"open {path}", "menu 51"])
        steps.extend([f"measure mixed {seed} {count} run", "menu 7", "quit?"])
        script = root/"steps"
        script.write_text("\n".join(steps))
        env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_HOME=tmp+"/settings")
        subprocess.run([exe,"--headless-drive",script],env=env,check=True,timeout=285)


print("load",os.getloadavg(),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    seeds = [int(x) for x in sys.argv[3:]] or [17,51,227,1229]
    print("seeds", seeds, flush=True)
    list(pool.map(run,seeds))
print("elapsed", time.monotonic()-start)
