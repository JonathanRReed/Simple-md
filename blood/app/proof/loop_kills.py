"""Kill the guarded headless window in its normal edit loop and reopen its draft."""
import os
from pathlib import Path
import queue
import random
import select
import signal
import subprocess
import sys
import tempfile
import threading
import time

if not os.environ.get("MAC_SLOT_HELD"):
    sys.exit("Run through mac-slot")
rng = random.Random(418267)
folder = Path(__file__).resolve().parents[2]/"build"
folder.mkdir(exist_ok=True)
total = 0
count = int(sys.argv[2]) if len(sys.argv)>2 else 1000
if hasattr(os, "getloadavg"):
    print(os.getloadavg(),flush=True)
for i in range(count):
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        root = Path(tmp).resolve()/"session-proof"
        root.mkdir(mode=0o700)
        steps = root/"steps"
        steps.write_text("menu 51\nplay-keys\n")
        env = dict(os.environ,SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=str(root/"settings"))
        with subprocess.Popen([sys.argv[1],"--headless-drive",steps],stdout=subprocess.PIPE,bufsize=0,env=env) as child:
            target = rng.randrange(1,22)
            ack = b""
            q = None
            reader = None
            if sys.platform == "win32":
                q = queue.Queue()
                def pump():
                    while True:
                        chunk = child.stdout.read(1)
                        q.put(chunk)
                        if not chunk:
                            break
                reader = threading.Thread(target=pump, daemon=True)
                reader.start()
            try:
                while len(ack)<target:
                    if sys.platform == "win32":
                        try:
                            more = q.get(timeout=6)
                        except queue.Empty:
                            raise TimeoutError(ack)
                    else:
                        if not select.select([child.stdout],[],[],6)[0]:
                            raise TimeoutError(ack)
                        more = child.stdout.read(64)
                    if not more:
                        raise ValueError((ack,child.wait()))
                    ack += more
                time.sleep(rng.random()*.002)
            finally:
                child.kill()
                child.wait(timeout=5)
            if reader is not None:
                reader.join(timeout=5)
                while not q.empty():
                    chunk = q.get_nowait()
                    if chunk:
                        ack += chunk
            else:
                ack += child.stdout.read()
            want = 1 if sys.platform == "win32" else -signal.SIGKILL
            assert child.returncode == want and ack == b"."*len(ack), (child.returncode, ack)
        data = subprocess.check_output([sys.argv[1],"--journal-read"],env=env,timeout=5).decode("utf-8")
        assert len(ack)<=len(data)<=32 and data == ("a猫"*16)[:len(data)], (i,ack,data)
        total += len(ack)
    if (i+1)%100 == 0:
        print(i+1,total,flush=True)
print(f"{count} editor loop kills, {total} acknowledged edits recovered")
