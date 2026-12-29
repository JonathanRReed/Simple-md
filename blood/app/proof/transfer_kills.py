"""The last acknowledgement or its in-flight successor must survive for every tab, also while a tab moves.

Runs on the instrumented app of `editor_measure.py kills`. mixed_kills.py does the same kind of work on the plain app."""
import concurrent.futures
import os
from pathlib import Path
import random
import select
import signal
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1])
count = int(sys.argv[2])
offset = int(sys.argv[3]) if len(sys.argv)>3 else 0
print("seed offset", offset, flush=True)
start = time.monotonic()


def attempt(i):
    rng = random.Random(i+51206)
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp)/"session-proof"
        root.mkdir(mode=0o700)
        (Path(tmp)/"settings").mkdir(mode=0o700)
        (Path(tmp)/"settings/config").write_text("autosave = "+("true" if i%2==0 else "false")+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_HOME=tmp+"/settings")
        steps = []
        expected = {}
        for j in range(3):
            path = root/f"{j}.md"
            path.write_text(f"note{j}")
            expected[j] = {f"note{j}"}
            steps.extend([f"open {path}", "menu 51"])
        steps.append(f"measure mixed {i+1023} 48 kill")
        script = root/"steps"
        script.write_text("\n".join(steps))
        target = rng.randrange(1,36)
        phase = (i-offset)%10
        if phase in (1,2): env["SMD_STOP_PHASE"] = str(phase)
        else: phase = 0
        records = b""
        with subprocess.Popen([exe,"--headless-drive",script],env=env,stdout=subprocess.PIPE,bufsize=0) as child:
            try:
                while (b"boundary\n" not in records if phase else records.count(b"ack ") < target):
                    if not select.select([child.stdout],[],[],35)[0]:
                        raise TimeoutError((i,records))
                    data = child.stdout.read(4096)
                    if not data:
                        raise ValueError((i,child.wait(),records))
                    records += data
                if not phase: time.sleep(rng.random()*.003)
            finally:
                child.kill()
                child.wait(timeout=5)
            records += child.stdout.read()
            assert child.returncode == -signal.SIGKILL
        if phase:
            assert records.endswith(b"boundary\n") and records.count(b"ack ")==6
            records = records[:-9]
        for row in records.decode().splitlines():
            op, j, text = row.split(" ",2)
            if op == "ack":
                expected[int(j)] = {text}
            else:
                assert op == "plan"
                expected[int(j)].add(text)
        recovered = subprocess.check_output([exe,"--journal-read"],env=env,timeout=6).decode()
        versions = {j:set() for j in range(3)}
        for row in recovered.splitlines():
            name, text = row.split(" ",1)
            versions[int(Path(name).stem)].add(text)
        for j in expected:
            if not versions[j]:
                versions[j].add((root/f"{j}.md").read_text())
            assert expected[j] & versions[j], (i,j,records,expected,versions)
        return records.count(b"ack ")


print("load",os.getloadavg(),flush=True)
total = 0
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for n,acks in enumerate(pool.map(attempt,range(offset,offset+count)),1):
        total += acks
        if n%100 == 0:
            print(n,total,flush=True)
print("kills",count,"acknowledgements",total,"seconds",time.monotonic()-start,flush=True)
