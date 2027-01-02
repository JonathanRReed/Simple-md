"""Exercise the changes button and list through rendered controls on private notes."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops
from drive_cases import wait_marker, source
from frame_step import profile

assert os.environ["MAC_SLOT_HELD"]
# The title bar in the pictures is drawn by AppKit, so only a Mac makes them. The steps run everywhere.
MAC=sys.platform=="darwin"
exe=Path(sys.argv[1]).resolve()
before="""# Working on Tidepool

Tidepool draws tide charts for small harbors. Keep the station log in local time.

## Running the tests

Use the old fixtures from the winter survey.

Run the importer before checking the charts.

## Before you commit

Compare the chart with the saved snapshot.

Leave the original readings alone.
"""
after=before.replace("local","UTC").replace("old ","").replace("the importer","the importer twice").replace("saved","reference")
places=["Aberdeen","Belfast","Cork","Dover","Exeter","Falmouth","Galway","Harwich","Ipswich","Jersey","Kirkwall","Liverpool"]
many="# Updating station data\n\n"+"\n\n".join(f"## {name}\n\nRead the {name} archive before updating the chart. Check each height against the station log." for name in places)+"\n"
twelve=many.replace("archive","report")
one=before.replace("old ","")

def check(folder,name,old,new,count,steps,dark=False,width=1100):
    root=folder/name
    root.mkdir()
    note=root/"AGENTS.md"
    note.write_text(old)
    env=profile(root,dark,max(420,width-16),704)
    marker=root/"ready.png"
    page=root/"page.png"
    start=[f"open {note}","reader-idle"]
    if width==420: start+=["size 404 704","window-size 404 704","reader-idle"]
    start.extend([f"shot {marker}","wait-for-writer","reader-idle","in-read",source(new),
                  f"listed-count {count}",f"changes-count {count}"])
    if name!="keys":
        label="1 change" if count==1 else f"{count} changes"
        start.extend([f"at-button {label}","click","reader-idle",f"shot {page}"])
    script=root/"steps"
    script.write_text("\n".join([*start,*steps,"say"])+"\n")
    with subprocess.Popen([exe,"--headless-drive",script],env=env,text=True,stderr=subprocess.PIPE) as proc:
        try:
            wait_marker(proc,marker)
            incoming=root/"incoming"
            incoming.write_text(new)
            incoming.replace(note)
            stamp=note.stat().st_mtime_ns
            (root/".writer-done").touch()
            log=proc.communicate(timeout=25)[1]
        finally:
            if proc.poll() is None: proc.kill()
    if MAC and page.exists():
        with Image.open(page) as im: rgb=im.convert("RGB")
        assert rgb.size==(max(420,width-16)*2,1408)
        if width==420:
            rgb=rgb.crop((0,0,808,1408))
            rgb.save(page)
        warm=bytes.fromhex("100e0c" if dark else "e8e0d5")
        ink=bytes.fromhex("ede7dc" if dark else "1d1b18")
        accent=max((n,c) for n,c in rgb.getcolors(100000) if c[0]-c[2]>60)[1]
        dest=out/(name+".png")
        subprocess.run([tool,page,dest,warm.hex(),ink.hex(),bytes(accent).hex(),str(int(dark)),"0",note.name],env=env,check=True)
        with Image.open(dest) as result:
            assert result.size==(width*2,1520)
            actual=result.convert("RGB").crop((48,128,width*2-48,1472))
            assert not ImageChops.difference(actual,rgb.crop((32,32,rgb.width-32,1376))).getbbox()
    assert not proc.returncode,(name,log[-850:])
    assert note.read_text()==new and note.stat().st_mtime_ns==stamp
    print(name,"passed",flush=True)

with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else folder/"frames"
    out.mkdir(parents=True,exist_ok=True)
    tool=folder/"controls"
    if MAC:
        subprocess.run(["clang","-fobjc-arc","-framework","Cocoa","-framework","QuartzCore",
                        Path(__file__).with_name("frame_mac.m"),"-o",tool],check=True)
    cases=[
        ("light",before,after,4,["at-button Change 1, Replaced local with UTC","click","reader-idle",
          "removal-state true true false","at-button Restore change 2, Removed old","click","reader-idle",
          source(after.replace("the fixtures","the old fixtures")),"listed-count 3","changes-count 3",
          "at-button 3 changes","at-button Mark Seen","undo-button shown","click","reader-idle",source(after),"listed-count 4"]),
        ("dark",before,after,4,["at-button Mark Seen","click","reader-idle","listed-count 0","changes-count 0",
          "undo-button shown","click","reader-idle","listed-count 4","changes-count 4",source(after),"at-button 4 changes"],True),
        ("narrow",before,after,4,["at-button Restore change 3, Added twice","click","reader-idle","listed-count 3",
          source(after.replace("importer twice","importer")),"at-button Mark Seen"],False,420),
        ("one",before,one,1,["menu 42","reader-idle","changes-count 0","undo-button shown","click","reader-idle",
          "changes-count 1","at-button 1 change","click","at-button Restore change 1, Removed old","click",
          "reader-idle","listed-count 0",source(before)]),
        ("twelve",many,twelve,12,["at-button Change 8, Replaced archive with report","scroll -580","reader-idle",
          "at-button Change 12, Replaced archive with report","click","reader-idle","drawn-block Liverpool",
          "removal-state true true false","at-button Mark Seen","key 27 0","removal-state false false false"]),
        ("keys",before,one,1,["key 9 0","key 9 0","key 13 0","key 63233 0","key 63232 0","key 13 0",
          "removal-state true true false","key 27 0","removal-state false false false","key 13 0","key 63235 0",
          "key 13 0","reader-idle","listed-count 0",source(before)])]
    failures=[]
    for case in cases:
        try: check(folder,*case)
        except AssertionError as err: failures.append(err.args)
    assert not failures, failures
