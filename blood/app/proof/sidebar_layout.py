"""Exercise the common layout through real clicks, scrolling, tab activation and folder lookup."""
import os
from pathlib import Path
import sys
import subprocess
import tempfile

from PIL import Image, ImageChops
from frame_step import profile, NOTE

assert os.environ["MAC_SLOT_HELD"]
exe,out = map(lambda p:Path(p).resolve(),sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    tool=folder/"controls"
    subprocess.run(["clang","-fobjc-arc","-framework","Cocoa","-framework","QuartzCore",
                    Path(__file__).with_name("frame_mac.m"),"-o",tool],check=True)
    for n in (1,2,3,4,5):
        base=folder/f"scene-{n}"
        base.mkdir()
        dark=n in (1,4,5)
        width=420 if n==3 else 1100
        env=profile(base,dark,max(420,width-16),704)
        with (base/"home/config").open("a") as stream:
            stream.write("sidebar-width=244\n")
        name=["","Tidepool station readings and sample charts for the north coast before the winter survey, with notes on daylight saving time and missing observations.md","AGENTS.md","AGENTS.md","Stations.md","AGENTS.md"][n]
        note=base/name
        note.write_text(NOTE)
        steps=base/"steps"
        start=[]
        checks=[]
        if n in (2,5):
            for title in ["Stations","Tide tables","Measurements","Gauge heights","Charts","Pacific coast","Atlantic coast","Reports","Map keys","Local time","README","Forecast","Calibration","Offline use","Data sources","Units","Plot labels","SKILL","Field notes"]:
                tab=base/(title+".md")
                tab.write_text("# "+title+"\n")
                start.append(f"open {tab}")
        if n==4:
            headings=[f"{prefix} {suffix}" for prefix in ["North","South","East","West","Outer","Inner","Upper","Lower","Old","New"]
                    for suffix in ["Pier","Harbor","Beacon","Point","Breakwater","Cove","Island","Jetty","Bay","Light","Inlet","Channel","Ferry","Beach","Sound","Bridge","Reef","Dock","Quay","Station"]]
            note.write_text("".join(f"## {title}\n\nStation {i+1:03d} records the water level every six minutes. The gauge sits {i%10+2} meters below the walkway.\n\n" for i,title in enumerate(headings)))
        page=base/"page.png"
        start.extend([f"open {note}","reader-idle"])
        if n==3: start.extend(["size 404 704","window-size 404 704","reader-idle"])
        if n in (2,5):
            start += ["tab-count 20","menu 334","sidebar 244","reader-idle","selected-control AGENTS.md","at-button Before you edit","to 360 80"]
            checks += ["at-button Files","click","reader-idle","folder-choice Calibration.md","at-button Headings","click",
                       "at-button Checking a change","click","at-button Field notes.md","click","reader-idle","selected-control Field notes.md",
                       "menu 194","sidebar 0","menu 194","sidebar 244"]
        if n==4:
            start+=["menu 334","sidebar 244","reader-idle","at-button North Pier","to 360 80"]
            checks+=["to 90 255","scroll -6400","at-button New Station","click","reader-idle","drawn-block Station 200",
                     "at-button Files","click","reader-idle","folder-choice Stations.md","at-button Headings","click","at-button New Station"]
        if n==5:
            checks+=["menu 189","picker-label Filter tabs","type AGENTS","picker-query AGENTS","choices AGENTS.md",
                     "menu 334","sidebar 0","menu 59","writing-select 0 0","menu 334","type Z",
                     "picker-query", "carets 1,1","menu 54","menu 187","sidebar 244"]
        steps.write_text("\n".join([*start,f"shot {page}",*checks]))
        result=subprocess.run([exe,"--headless-drive",steps],env=env,timeout=25,capture_output=True)
        assert not result.returncode,(n,result.stderr[-600:])
        with Image.open(page) as im:
            rgb=im.convert("RGB")
        if n==3:
            # Headless surfaces have a 420 pt minimum on disk. The real
            # 420 pt frame gives the reader 404 pt. Keep only that viewport.
            assert rgb.size==(840,1408)
            rgb=rgb.crop((0,0,808,1408))
            rgb.save(page)
        ink=(237,231,220) if dark else (29,27,24)
        bg=rgb.getpixel((rgb.width-8,20))
        tint=bytes.fromhex('100e0c' if dark else 'e8e0d5')
        accent=max((num,c) for num,c in rgb.getcolors(100000) if c[0]-c[2]>60)[1]
        dest=out/("sidebar-dark.png" if n==5 else f"B-hard-{n}.png")
        if n in (2,4,5): env["FRAME_SIDEBAR"]="1"
        subprocess.run([tool,page,dest,bytes(tint).hex(),bytes(ink).hex(),bytes(accent).hex(),str(int(dark)),"0",name],env=env,check=True)
        with Image.open(dest) as frame:
            assert frame.size==(2*width,1520)
            assert not ImageChops.difference(frame.convert("RGB").crop((48,128,2*width-48,1472)),
                                              rgb.crop((32,32,rgb.width-32,1376))).getbbox()
        print(dest.name, "passed",flush=True)
