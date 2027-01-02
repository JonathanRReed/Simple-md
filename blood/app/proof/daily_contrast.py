"""Check the outline rail and current folder row at both polarities."""
from PIL import Image
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
build=Path(__file__).resolve().parents[2]/"build"
before="--before" in sys.argv
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Coast.md"
    note.write_text("".join(f"## Harbor {i}\n\n- [ ] Watch the tide\n- [x] Open the gate\n\n"+"The boats are in.\n\n"*8 for i in range(20)))
    (root/"Bay.md").write_text("Bay")
    steps=root/"steps"
    for mode in ["light","dark"]:
        for style in (["contrast"] if before else ["editorial","contrast","forced"]):
            name=("before" if before else style)+"-"+mode
            folder=root/("."+name)
            folder.mkdir()
            palette="contrast" if style=="contrast" else "editorial"
            (folder/"config").write_text(f"appearance={mode}\ntheme-{mode}={palette}-{mode}\noutline-rail=true\n")
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(folder),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_TEST_ACCENT="1")
            if style=="forced": env["SIMPLEMD_BLOOD_TEST_CONTRAST"]="1"
            actions=[f"open {note}","reader-idle","rail-view start","to 12 256",f"shot {build}/rail-{name}.png",
                     "menu 37","choices Bay.md|Coast.md",f"shot {build}/folder-{name}.png",
                     "key 27 0","menu 36","reader-idle",f"shot {build}/picker-{name}.png",
                     "key 63233 0",f"shot {build}/picker-next-{name}.png"]

            steps.write_text("\n".join(actions))
            run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,timeout=10)
            assert not run.returncode,(name,run.stderr[-400:])
        if not before:
            for part in ["rail","folder"]:
                def pixels(key): return (build/f"{part}-{key}-{mode}.png").read_bytes()
                assert pixels("forced")==pixels("contrast")!=pixels("editorial"),(mode,part)
            image=Image.open(build/f"folder-forced-{mode}.png").convert("RGB")
            scale=image.width/860 # The first window is 860 points wide.
            def point(x,y): return image.getpixel((int(x*scale),int(y*scale)))
            active=point(60,4.5)
            assert active==point(190,112)==point(190,143) and active!=point(190,124)
            fill=(0,0,0) if mode=="light" else (255,255,255)
            assert all(point(270+x/2,100)==fill for x in range(3))
            assert point(275,100)!=fill
            # The command palette's selected row has a two-pixel outline at 2x.
            # Follow it one row down to distinguish it from a fixed border.
            image=Image.open(build/f"picker-forced-{mode}.png").convert("RGB")
            edge=point(400,150.5)
            assert edge==point(400,150)==point(154.5,166)==point(400,181)
            # The supplied accent is adjusted to 7:1 against white or black.
            assert edge==((159,53,15) if mode=="light" else (213,127,96)), (mode,edge)
            assert point(400,151.5)==point(400,155)
            assert edge!=point(400,155) and edge!=point(400,182.5)
            image=Image.open(build/f"picker-next-forced-{mode}.png").convert("RGB")
            assert point(400,150.5)!=edge and point(400,182.5)==edge==point(154.5,198)
    print("Light and dark rail and folder renders passed")
