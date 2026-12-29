"""A live pipe and a wait batch, using the standalone app without a shared server."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    a=root/"North.md"
    b=root/"South.md"
    a.write_text("North")
    b.write_text("South")
    steps=root/"steps"
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")
    def command(actions,*args):
        steps.write_text("\n".join(actions),encoding="utf-8")
        return [sys.argv[1],"--headless-drive",steps,*args]
    for files,code in [([a,b,b],0),([a,root/"missing/missing.md",b],1)]:
        run=subprocess.run(command(["wait-source","source-bytes South","menu 101","wait-source","source-bytes North",
            "menu 101","quit?"],"--wait",*files),capture_output=True,env=env,timeout=10)
        assert run.returncode==code and b"FAILED" not in run.stderr,run.stderr
        assert (b"missing.md" in run.stderr)==bool(code)
    assert a.read_text()=="North" and b.read_text()=="South"
    print("Wait batch, Source, duplicate target and partial failure passed",flush=True)
    def until(proc,marker):
        deadline=time.monotonic()+6
        while not marker.exists():
            assert proc.poll() is None,proc.stderr.read()
            assert time.monotonic()<deadline
            time.sleep(.01)
    first,second,third=root/"first.png",root/"second.png",root/"third.png"
    actions=["reader-idle","at North","feed 5 0",f"shot {first}","reader-idle","source-bytes North",
             f"shot {second}","reader-idle","feed 9 0","feed-limits","menu 51","in-read",f"shot {third}","reader-idle","reader-idle","feed 16 1","source-bytes North🌙␊␊South",
             "at South","review 0","menu 51","source-bytes North🌙␊␊South"]
    with subprocess.Popen(command(actions,"--follow","-"),env=env,stdin=subprocess.PIPE,stderr=subprocess.PIPE) as p:
        p.stdin.write(b"North")
        p.stdin.flush()
        until(p,first)
        moon="🌙".encode()
        p.stdin.write(moon[:2])
        p.stdin.flush()
        until(p,second)
        p.stdin.write(moon[2:])
        p.stdin.flush()
        until(p,third)
        p.stdin.write(b"\n\nSouth")
        p.stdin.close()
        assert p.wait(timeout=6)==0,p.stderr.read()
    for old_draft in (root/".drafts").glob("draft-*.smd") if (root/".drafts").exists() else []:
        old_draft.unlink()
    # The stream still runs, so its tab asks before it closes. Its command then ends with the pipe open.
    with subprocess.Popen(command(["reader-idle","feed 4 0","close-choice cancel","menu 101","reader-idle",
                                   "close-asked Save changes to “stdin.md”?","feed 4 0",
                                   "close-choice discard","menu 101","quit?"],"--follow","-"),env=env,
                          stdin=subprocess.PIPE,stderr=subprocess.PIPE) as p:
        p.stdin.write(b"Open")
        p.stdin.flush()
        assert p.wait(timeout=6)==0,p.stderr.read()
        assert b"FAILED" not in p.stderr.read()
    assert not list((root/".drafts").glob("draft-*.smd"))
    print("Before EOF, split UTF-8, final bytes and close with pipe open passed",flush=True)
    with (root/"input").open("w+b") as data:
        data.write(b"Alpha\n\n"+b"body\n\n"*174761+b"\nEnd")
        assert data.tell()==1048577
        data.seek(0)
        run=subprocess.run(command(["reader-idle","feed 1048576 1","say"],"--follow","-"),
            env=env,stdin=data,capture_output=True,timeout=14)
        assert run.returncode==1 and b"1 MiB" in run.stderr and b"FAILED" not in run.stderr,run.stderr
    print("One MiB stays visible on overflow")
