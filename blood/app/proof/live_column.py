"""Keep the opening words still when Live reveals Markdown in the same row."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root
    out.mkdir(parents=True,exist_ok=True)
    for mode in ["light","dark"]:
        home=root/mode
        home.mkdir()
        (home/"state").write_text("window = 0 0 1100 550\n")
        (home/"config").write_text(f"autosave=false\nappearance={mode}\nui-motion=off\n")
        raw="## Missing readings\n\nIf two readings are more than **four hours** apart, leave a gap."
        note=root/"Charts.md"
        note.write_text(raw)
        at=raw.index("four")
        shots=[out/f"column-{mode}-{key}.png" for key in ["plain","bold","edited","outside"]]
        steps=root/"steps"
        steps.write_text("\n".join([f"open {note}","menu 59","caret-phase off",f"writing-select {len(raw)} {len(raw)}",
            f"shot {shots[0]}",f"writing-select {at} {at+4}",f"shot {shots[1]}","type six","live-rendered",
            f"shot {shots[2]}",f"writing-select {len(raw)-1} {len(raw)-1}",f"shot {shots[3]}","menu 54"]))
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),text=True,capture_output=True,timeout=18)
        assert not p.returncode,p.stderr[-420:]
        left=[]
        for path in shots:
            with Image.open(path) as image:
                gray=image.convert("L")
                region=gray.crop((120,180,920,400))
                bounds=region.point(lambda v:255 if (v>145 if mode=="dark" else v<120) else 0).getbbox()
                assert bounds
                left.append(120+bounds[0])
        print(mode,left)
        assert max(left)-min(left)<=1,left

        # Start on another block. At 2x the list and quote text start
        # 57 and 42 pixels into the column. Leave the changing markers out.
        for name,prefix,indent in [("paragraph","",0),("heading","## ",0),("list","- ",57),("quote","> ",42)]:
            inset=left[0]+indent-6
            folder=root/f"{mode}-{name}"
            folder.mkdir()
            (folder/"state").write_text("window = 0 0 1100 420\n")
            (folder/"config").write_text((home/"config").read_text())
            raw=prefix+"If two readings are **four hours** apart.\n\nElsewhere."
            note=folder/"Charts.md"
            note.write_text(raw)
            actions=[f"open {note}","menu 59"]
            frames=[]
            for key,word in [("rest","Elsewhere"),("inside","two"),("bold","four"),("back","Elsewhere")]:
                at=raw.index(word)+1
                path=out/f"column-{mode}-{name}-{key}.png"
                frames.append(path)
                actions.extend([f"writing-select {at} {at}","caret-phase off","live-rendered",f"shot {path}"])
            steps.write_text("\n".join(actions))
            p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(folder),
                SIMPLEMD_BLOOD_EDIT_ONLY=str(folder),SIMPLEMD_BLOOD_DRAW="cpu"),text=True,capture_output=True,timeout=18)
            assert not p.returncode,p.stderr[-420:]
            positions=[]
            masks=[]
            for path in frames:
                with Image.open(path) as image:
                    first=image.convert("L").crop((inset,32,inset+116,142))
                    mask=first.point(lambda v:255 if (v>145 if mode=="dark" else v<120) else 0)
                    assert mask.getbbox(),(name,path)
                    positions.append(inset+mask.getbbox()[0])
                    masks.append(mask.tobytes())
            print(mode,name,positions)
            assert max(positions)-min(positions)<=1,(name,positions)
            # The first word must keep its face and size too.
            assert all(mask==masks[0] for mask in masks),(mode,name,"changed opening text")
