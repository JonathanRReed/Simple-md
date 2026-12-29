"""Open namesakes, restart on the other drive and follow the paths on disk."""
from contextlib import contextmanager
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote

exe = Path(sys.argv[1]).resolve()
win = sys.platform == "win32"


@contextmanager
def roots(work):
    if not win:
        yield work/"West", work/"East"
        return
    import ctypes
    system = os.environ["SystemDrive"].upper()
    drives = ctypes.windll.kernel32.GetLogicalDrives()
    letters = [chr(65+i)+":" for i in range(26)]
    other = next((d for i,d in enumerate(letters) if d != system and drives & (1<<i)
                  and ctypes.windll.kernel32.GetDriveTypeW(d+"\\") == 3), None)
    mapped = not other
    if mapped:
        other = next(d for i,d in reversed(list(enumerate(letters))) if not drives & (1<<i))
        mount = work/"mount"
        mount.mkdir()
        subprocess.run(["subst",other,mount],check=True)
    try:
        print("System",system,"second",other,"subst" if mapped else "fixed",flush=True)
        # Both paths have exactly the same spelling after the drive letter.
        with tempfile.TemporaryDirectory(prefix="SimpleMD ",dir=system+"/") as first:
            left = Path(first)
            right = Path(other+"/")/left.name
            right.mkdir()
            try:
                yield left/"Café", right/"Café"
            finally:
                shutil.rmtree(right)
    finally:
        if mapped:
            subprocess.run(["subst",other,"/d"],check=True)


# Every sibling shares this parent. Only Peer.md should match the file filter.
with tempfile.TemporaryDirectory(prefix="Peer-") as tmp, roots(Path(tmp).resolve()) as (a,b):
    root = Path(tmp)
    steps = root/"steps"
    first, second = a/"Plan.md", b/"Plan.md"
    for folder,word in ((a,"West"),(b,"East")):
        folder.mkdir()
        (folder/"Plan.md").write_text(word)
        (folder/"Peer.md").write_text("Peer"+word)
        (folder/"Index.md").write_bytes("[Peer](Peer.md)\n\n![Sky](Sky.png)".encode("utf-8"))
        subprocess.run(["git","init","--quiet","--template="],cwd=folder,check=True)
    # Only the second folder has an image. A namesake on the first drive
    # cannot satisfy the render or the exported HTML checks.
    image = b/"Sky.png"
    shutil.copyfile("spikes/page/moon.png",image)

    def drive(label, cwd, commands, *args, profile=None, guard=None, restore=False):
        env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile or root/label),SIMPLEMD_BLOOD_DRAW="cpu")
        if guard is not None:
            env["SIMPLEMD_BLOOD_EDIT_ONLY"] = str(guard)
        if restore:
            env["SIMPLEMD_BLOOD_RESTORE"] = "1"
        steps.write_text("\n".join(commands))
        run = subprocess.run([exe,"--headless-drive",steps,*args],cwd=cwd,env=env,
                             text=True,capture_output=True,timeout=15)
        assert run.returncode==0,(label,run.returncode,run.stderr[-600:])
        print(label,"passed",flush=True)

    profile = root/"history"
    drive("namesakes",a,["source-bytes East","menu 117",f"clipboard-is {second}",
          "menu 108","source-bytes West","menu 117",f"clipboard-is {first}",
          "menu 109","source-bytes East","menu 7","quit?"],first,second,profile=profile,restore=True)
    state = (profile/"state").read_text()
    tabs = (profile/"tabs").read_text().splitlines()
    for path in (first,second):
        assert sum(row.endswith(" "+path.as_posix()) for row in state.splitlines() if row.startswith("recent = "))==1,state
        assert sum(row.endswith(" "+path.as_posix()) for row in tabs)==1,tabs
    drive("restart",b,["source-bytes East","menu 108","source-bytes West","menu 109","source-bytes East"],
          profile=profile,restore=True)
    pins = root/"pins"
    drive("pin both",b,["menu 39",f"open {second}","menu 39","menu 7","quit?"],first,profile=pins)
    saved = (pins/"state").read_text()
    assert [line for line in saved.splitlines() if line.startswith("pin = ")]==[
        "pin = "+first.as_posix(),"pin = "+second.as_posix()],saved
    drive("restart pins",a,["source-bytes East","sleeping-pins Plan.md","menu 108","source-bytes West"],profile=pins)
    drive("local URL",a,["source-bytes East"],second.as_uri())
    drive("SimpleMD URL",b,["source-bytes West"],"simplemd://open?path="+quote(str(first),safe=""))
    drive("relative",b,["source-bytes East"],"Plan.md")
    drive("folder and search",a,["menu 37","type Peer","choices Peer.md","key 13 0","source-bytes PeerEast",
          "menu 37","menu 35","type Plan","picker-query Plan","choices Plan.md","key 13 0","source-bytes East"],second,guard=b)
    drive("links and picture",a,["reader-idle","inside-image",f"image-menu {image}","menu 200",
          f"clipboard-is {image.as_uri()}","context-target tab Peer.md","source-bytes PeerEast"],b/"Index.md",guard=b)
    drive("edit guard",a,["menu 51","in-read",f"open {second}","menu 51","writing-select 0 0",
          "type x","source-bytes xEast","menu 54","source-bytes East"],first,guard=b)
    out = a/"Export.html"
    result = subprocess.run([exe,"export",b/"Index.md","--format","html","-o",out],cwd=a,
                            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"export")),
                            text=True,capture_output=True,timeout=12)
    assert result.returncode==0 and "data:image/png" in out.read_text(), result.stderr
    assert not (b/out.name).exists()
    if win:
        assert first.drive!=second.drive and str(first)[2:]==str(second)[2:]
        drive("lowercase drive",a,["source-bytes East","menu 117",f"clipboard-is {second}"],
              second.drive.lower()+second.as_posix()[2:])
        only = b/"Other.md"
        only.write_text("Other")
        old = root/"old"
        old.mkdir()
        present,missing = (p.as_posix()[2:] for p in (first,only))
        (old/"state").write_text(f"recent = 0 0 {present}\nrecent = 0 0 {missing}\npin = {present}\npin = {missing}\n")
        (old/"tabs").write_text(f"window\nselected {present}\ntab {missing}\n")
        drive("old paths",b,["source-bytes West","menu 117",f"clipboard-is {first}","menu 7","quit?"],
              profile=old,restore=True)
        state = (old/"state").read_text()
        assert "pin = "+first.as_posix() in state and " "+first.as_posix()+"\n" in state,state
        assert missing not in state and " "+present+"\n" not in state,state
        assert (old/"tabs").read_text().splitlines()==["window","selected "+first.as_posix()]
        for invalid in ("","relative",b/"absent",second,b.anchor):
            env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"bad"),SIMPLEMD_BLOOD_EDIT_ONLY=str(invalid))
            steps.write_text("in-read")
            run = subprocess.run([exe,"--headless-drive",steps,first],env=env,cwd=a,
                                 text=True,capture_output=True,timeout=6)
            assert run.returncode==1 and "edit folder" in run.stderr,(invalid,run.returncode,run.stderr)
        result = subprocess.run([exe,"//server/share/Plan.md"],cwd=a,env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"net")),
                                text=True,capture_output=True,timeout=6)
        assert result.returncode==2 and "Network shares" in result.stderr,result
    assert first.read_text()=="West" and second.read_text()=="East"
    print("Distinct notes, history, pins, tabs, guard, export and restart passed")
