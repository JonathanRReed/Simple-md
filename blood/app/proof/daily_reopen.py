"""Check restored positions, malformed and older history, fresh searches and active edits."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from fixtures import desk_path
import time

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    folder=root/"notes"
    folder.mkdir()
    home=root/"home"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    steps=root/"steps"
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")
    start=folder/"Start.md"
    start.write_bytes("[Further](Trip.md#west%2Dpier)\n\nHere".encode("utf-8"))
    trip=folder/"Trip.md"
    body="# North\n\n"+"Across.\n\n"*100+"## West Pier\n\n"+"Shore.\n\n"*100+"# Last\n\n"+"Cloud.\n\n"*60
    trip.write_bytes(body.encode("utf-8"))
    older=root/"Old.md"
    older.write_text("Old")
    legacy=root/"Legacy.md"
    legacy.write_text("Legacy")
    state=home/"state"
    def check(args,*actions,history=""):
        state.write_text(history)
        steps.write_text("\n".join(actions))
        result=subprocess.run([sys.argv[1],"--headless-drive",steps,*args],env=env,input=b"Hello",capture_output=True,timeout=10)
        assert not result.returncode,(args,actions,result.stderr[-500:])

    history=f"recent = 0 0 {legacy}\nrecent = 0 0 {older}\nopened = 5\nrecent = 0 0 relative.md\nopened = 100\nrecent = 0 0 {trip}\nopened = 10\nrecent = 0 0 {older}\nopened = 4\n"
    check([start],"menu 35","choices Start.md|Trip.md|Old.md|Legacy.md","key 27 0","menu 7","quit?",history=history)
    assert desk_path(legacy) in state.read_text() and desk_path(legacy)+"\nopened =" not in state.read_text()
    assert state.read_text().count(desk_path(older))==1 and "opened = 5\n" in state.read_text()
    check([start],"menu 6","menu 7","quit?",history=history)
    assert "recent =" not in state.read_text()
    place=f"recent = {body.index('# Last')} 0 {trip}\n"
    check([trip],"at Last","off-page North",history=place)
    check([str(trip)+"#west-pier"],"at West","off-page Last",history=place)
    check([str(trip)+":1"],"carets 0,0",history=place)
    check([start],"menu 59","writing-select 33 33","at Further","command-click","at West","off-page North","menu 188","at Here")
    check(["-"],"menu 37","choices","in-read")
    for old_draft in (root/".drafts").glob("draft-*.smd") if (root/".drafts").exists() else []:
        old_draft.unlink()
    check([start],"say","at Further","menu 51","writing-select 0 0","type x","carets 1,1","menu 37","type Trip","picker-query Trip","choices Trip.md","key 13 0","say","at North","menu 188","carets 1,1",
          "menu 54","carets 0,0")
    ready=root/"ready.png"
    steps.write_text(f"open {start}\nmenu 35\ntype Newly\nchoices\nkey 27 0\nshot {ready}\nreader-idle\nmenu 35\ntype Newly\nchoices Newly.md")
    with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stderr=subprocess.PIPE) as p:
        deadline=time.monotonic()+6
        while not ready.exists():
            assert p.poll() is None,p.stderr.read()
            assert time.monotonic()<deadline
            time.sleep(.005)
        (folder/"Newly.md").write_text("New")
        assert p.wait(timeout=6)==0,p.stderr.read()
    assert trip.read_text()==body
    check([start],"menu 3","menu 37","choices","source-bytes")
    print("Recents, clear, location precedence, decoded heading, dirty tab and refreshed search passed")
