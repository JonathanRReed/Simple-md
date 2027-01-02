"""Change a private note from another process, then use the reader's public controls."""
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image
from drive_cases import source,wait_marker
from frame_step import profile

before="""# Working on Tidepool

Read the old station log before you change the importer.

## Before you edit

Keep sample readings in the original folder for the entire week.

Use local time for every label on the chart.

## Checking a change

Run the full test suite before opening a pull request.
"""
after=before.replace("old ","").replace("original","shared").replace("full ","")
dense=before.replace("Read the old station log before you change the importer.","Download the latest readings from the harbor office and check the dates.").replace("Keep sample readings in the original folder for the entire week.","Write new fixtures to a temporary directory and remove them after the test.").replace("local time","UTC")
# The title bar in the pictures is drawn by AppKit, so only a Mac makes them. The steps run everywhere.
MAC=sys.platform=="darwin"
exe,out=[Path(p).resolve() for p in sys.argv[1:3]]
out.mkdir(parents=True,exist_ok=True)

def test(folder,tool,mode,updated,dark=False,initial=before,count=3):
    root=folder/mode
    root.mkdir()
    env=profile(root,dark,1084,704)
    note=root/"AGENTS.md"
    note.write_text(initial)
    start=root/"first.png"
    steps=root/"steps"
    rows=[f"open {note}","reader-idle","in-read","changes-count 0",f"shot {start}",
          "wait-for-writer","reader-idle","in-read",source(updated),f"changes-count {count}","removal-state false false false"]
    frames={}
    def shot(name):
        frames[name]=root/(name+".png")
        rows.append(f"shot {frames[name]}")
    if mode=="review":
        shot("rest")
        rows.extend(["at-button Show Removed Text","removal-state false false false"])
        shot("pointer")
        rows.extend(["click","removal-state true true false"])
        shot("open")
        rows.extend(["at-button Restore Removed Text","click","reader-idle","in-read",source(after.replace("the station","the old station")),"changes-count 2","undo-button shown"])
        shot("restored")
        rows.extend(["click","reader-idle","in-read",source(updated),"changes-count 3","undo-button hidden","open-removal 1","removal-state true true false"])
        shot("pair")
        rows.extend(["key 27 0","notice-idle","at-button 3 changes","click","at-button Mark Seen","click","reader-idle","changes-count 0",source(updated),"undo-button shown"])
        shot("cleared")
        rows.extend(["click","reader-idle","in-read","changes-count 3",source(updated),"menu 42","changes-count 0","undo-button shown"])
    elif mode=="boundary":
        shot("four-and-five")
    elif mode=="paragraph":
        shot("paragraph")
        rows.extend(["at-button Show Removed Text","click","removal-state true true false","key 13 0",
                     "reader-idle","in-read",source(initial),"changes-count 0","undo-button shown","menu 54",
                     "reader-idle","in-read","changes-count 1",source(updated)])
    else:
        shot("B-many-half")
        rows.extend(["at-button Show Removed Text","click","removal-state true true false"])
        shot("many-open")
        rows.extend(["at-button Restore Removed Text","click","reader-idle","changes-count 2",source(updated.replace(updated.split("\n")[2],before.split("\n")[2])),"undo-button shown","click","reader-idle","changes-count 3",source(updated)])
    rows+=["say"]
    steps.write_text("\n".join(rows)+"\n")
    with subprocess.Popen([exe,"--headless-drive",steps],env=env,text=True,stderr=subprocess.PIPE) as proc:
        wait_marker(proc,start)
        incoming=root/"incoming"
        incoming.write_text(updated)
        incoming.replace(note)
        stamp=note.stat().st_mtime_ns
        (root/".writer-done").touch()
        log=proc.communicate(timeout=20)[1]
        for name,frame in frames.items() if MAC else []:
            if not frame.exists(): continue
            with Image.open(frame) as im:
                assert im.size==(2168,1408)
                rgb=im.convert("RGB")
                controls=rgb.crop((0,1300,2168,1408))
                accent=max((n,c) for n,c in controls.getcolors(100000) if c[0]-c[2]>60)[1]
            dest=out/(name+".png")
            subprocess.run([tool,frame,dest,"100e0c" if dark else "e8e0d5","ede7dc" if dark else "1d1b18",bytes(accent).hex(),str(int(dark)),"0",note.name],env=env,check=True)
        if proc.returncode: raise AssertionError((mode,log[-1200:]))
        assert note.read_text()==updated and note.stat().st_mtime_ns==stamp
    print(mode,"passed",flush=True)

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    tool=root/"controls"
    if MAC:
        subprocess.run(["clang","-fobjc-arc","-framework","Cocoa","-framework","QuartzCore",
                        Path(__file__).with_name("frame_mac.m"),"-o",tool],check=True)
    test(root,tool,"review",after)
    test(root,tool,"many",dense,True)

    old="The red boat went past a tall tree in the old port at high tide."
    four="The blue boat came past a short tree in the new port at high tide."
    five=four.replace("high","low")
    sample="# Station log\n\n## North pier\n\n{}\n\n## South pier\n\n{}\n"
    test(root,tool,"boundary",sample.format(four,five),initial=sample.format(old,old),count=5)
    test(root,tool,"paragraph",before.replace("Use local time for every label on the chart.\n\n",""),count=1)

    # Clearing uses the note on disk as the next baseline. An incoming
    # revision must invalidate Undo even if the notice is still visible.
    again=root/"fresh"
    again.mkdir()
    env=profile(again,False,1084,704)
    note=again/"AGENTS.md"
    note.write_text(before)
    later=after.replace("chart","graph")
    script=again/"steps"
    script.write_text("\n".join([f"open {note}","reader-idle",f"shot {again}/first.png","wait-for-writer","reader-idle",
        "changes-count 3","at-button 3 changes","click","at-button Mark Seen","click","changes-count 0",source(after),"undo-button shown",
        f"shot {again}/second.png","wait-for-writer 2","reader-idle",source(later),"changes-count 1","undo-button hidden",
        "open-removal 0","removal-copy","say"])+"\n")
    with subprocess.Popen([exe,"--headless-drive",script],env=env,text=True,stderr=subprocess.PIPE) as proc:
        for label,suffix,text in [("first","",""),("second","2",after)]:
            wait_marker(proc,again/(label+".png"))
            if text: assert note.read_text()==text and note.stat().st_mtime_ns==stamp
            staged=again/"next"
            staged.write_text(later if suffix else after)
            staged.replace(note)
            stamp=note.stat().st_mtime_ns
            (again/(".writer-done"+suffix)).touch()
        log=proc.communicate(timeout=15)[1]
        assert not proc.returncode and "copied [chart]" in log,log[-900:]
        assert note.read_text()==later and note.stat().st_mtime_ns==stamp
        print("The next write starts a new comparison.",flush=True)
