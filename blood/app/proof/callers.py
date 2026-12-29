"""Several terminal processes share a wait, with only generated notes and offscreen readers."""
from pathlib import Path
import os
import signal
import subprocess
import sys
import tempfile
import time

exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    (root/"home").mkdir()
    (root/"home/config").write_text("autosave = false\n")
    note=root/"North.md"
    note.write_text("North")
    south=root/"South.md"
    south.write_text("South")
    running=[]
    win = sys.platform == "win32"
    interrupt = signal.CTRL_BREAK_EVENT if win else signal.SIGINT
    if win:
        import ctypes
        kernel = ctypes.windll.kernel32
        if not kernel.GetConsoleCP():
            assert kernel.AllocConsole()
    def start(name,steps,*args):
        script=root/name
        script.write_text("\n".join(steps),encoding="utf-8")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                 SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_CALLER_TEST="1")
        p=subprocess.Popen([exe,"--headless-drive",script,*args],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,
                           stderr=subprocess.PIPE,env=env,creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if win else 0)
        running.append(p)
        return p
    def until(p,path):
        end=time.monotonic()+8
        while not path.exists():
            assert p.poll() is None,p.stderr.read()
            assert time.monotonic()<end,path
            time.sleep(.01)
    def finished(p,code=0):
        result=p.wait(timeout=10)
        err=p.stderr.read()
        if os.getenv("SIMPLEMD_BLOOD_CALLER_TRACE") and b"Reopened caller slot" in err:
            print("Observed successful reopen after concurrent creation",flush=True)
        assert result==code and b"FAILED" not in err,(result,code,err[-600:])
        return err
    for args, expected in [(["--follow", root/"gone.md"],"File not found"),([root/"missing/gone.md"],"Parent folder not found")]:
        result=subprocess.run([exe,*args],capture_output=True,timeout=5,
                              env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"home")))
        assert result.returncode==1 and expected.encode() in result.stderr,result
        assert not (root/"gone.md").exists() and not (root/"missing/gone.md").exists()
    done=root/".writer-done"
    try:
        ready=root/"ready.png"
        held=start("first",["wait-source","source-bytes South","menu 104","wait-source","source-bytes South",
                     f"shot {ready}","wait-for-writer","menu 101","reader-idle","wait-source","source-bytes North",
                     "menu 101","quit?"],"--wait",note,south)
        until(held,ready)
        clients=[start("peer"+str(i),["unexpected-second-reader"],"--wait",file) for i,file in enumerate([note,note,south])]
        time.sleep(.3)
        assert all(p.poll() is None for p in [held,*clients])
        clients[0].send_signal(interrupt)
        assert clients[0].wait(timeout=2)==1
        assert all(p.poll() is None for p in [held,*clients[1:]])
        done.touch()
        finished(clients[2])
        assert held.poll() is None and clients[1].poll() is None
        finished(clients[1])
        finished(held)
        print("Two files, window move, three peers, Ctrl+C and independent close notifications passed",flush=True)

        done.unlink()
        partial=root/"partial.png"
        batch=start("partial",["source-bytes South",f"shot {partial}","wait-for-writer"],
                    "--wait",note,root/"missing/absent.md",south,root/"missing/second-miss.md")
        assert batch.wait(timeout=5)==1
        deadline=time.monotonic()+4
        while not partial.exists():
            assert time.monotonic()<deadline
            time.sleep(.01)
        done.touch()
        error=batch.stderr.read()
        assert b"absent.md" in error and b"second-miss.md" not in error and b"FAILED" not in error,error
        print("A partial batch opened the last good file and released its terminal before closure",flush=True)

        done.unlink()
        cancelled=root/"cancelled.png"
        owner=start("cancel",["wait-source","writing-select 0 0","type New","reader-idle","menu 101","reader-idle",
                    "wait-source","source-bytes NewNorth",f"shot {cancelled}","wait-for-writer","menu 54",
                    "source-bytes North","menu 101","quit?"],"--wait",note)
        until(owner,cancelled)
        peer=start("same",["unexpected-second-reader"],"--wait",note)
        time.sleep(.2)
        assert owner.poll() is None and peer.poll() is None
        owner.send_signal(interrupt)
        assert owner.wait(timeout=2)==1 and peer.poll() is None
        done.touch()
        finished(peer)
        assert b"FAILED" not in owner.stderr.read() and note.read_text()=="North"
        print("Cancelled close and interrupting the first terminal kept the other caller waiting",flush=True)

        done.unlink()
        streams=[]
        for i in range(4):
            marker=root/f"stream{i}.png"
            p=start(f"stream{i}",["reader-idle","feed 4 0","review 1",f"shot {marker}","wait-for-writer","reader-idle","feed 4 1"],
                    "--follow","-")
            streams.append(p)
            p.stdin.write(b"Open")
            p.stdin.flush()
        for i,p in enumerate(streams):
            until(p,root/f"stream{i}.png")
        fifth=start("extra",["unexpected-fifth-stream"],"--follow","-")
        assert b"Four streams" in finished(fifth,1)
        for p in streams: p.stdin.close()
        done.touch()
        for p in streams: assert b"show without activation" in finished(p)
        # These streams ended and nobody closed them, so each left its text as a recovery draft.
        left=list((root/".drafts").glob("draft-*.smd"))
        assert len(left)==4,left
        for draft in left: draft.unlink()
        # The stream still runs, so its tab asks before it closes. Its command then ends with the pipe open.
        idle=start("idle",["reader-idle","feed 4 0","close-choice cancel","menu 101","reader-idle",
                           "close-asked Save changes to “stdin.md”?","feed 4 0","close-choice discard","menu 101","quit?"],"--follow","-")
        idle.stdin.write(b"Open")
        idle.stdin.flush()
        finished(idle)
        left=list((root/".drafts").glob("draft-*.smd"))
        assert not left,left
        print("Four streams, refusal, released slots, EOF and idle tab closure passed")
    finally:
        done.touch(exist_ok=True)
        for p in running:
            if not p.stdin.closed: p.stdin.close()
            if p.poll() is None: p.wait(timeout=12)
