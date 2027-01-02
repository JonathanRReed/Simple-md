"""Change the config while the same Git comparison is on screen."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from PIL import Image
from drive_cases import wait_marker
from watch_words_git_parity import atomic_write, git

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root/"pictures"
    out.mkdir(parents=True,exist_ok=True)
    repo=root/"repo"
    repo.mkdir()
    git(repo,"init","-b","main")
    note=repo/"Ferry.md"
    original="# At the landing\n\nWe caught the morning ferry before the rain."
    current=original.replace("morning","evening")
    note.write_text(original)
    git(repo,"add","Ferry.md")
    git(repo,"commit","-m","First crossing")
    note.write_text(current)
    for mode,tag in (("read",187),("live",59),("source",51),("side",84)):
        home=root/mode
        home.mkdir()
        config=home/"config"
        def choose(size):
            atomic_write(config,'appearance=light\nui-motion=off\nautosave=false\n'
                         'added-mark-color="#117744"\nremoved-mark-color="#b012aa"\n'
                         +("change-marks=false\n" if size=="off" else f"change-mark-size={size}\n"))
        choose("small")
        (home/"state").write_text("window = 0 0 860 420\n")
        steps=root/"steps"
        actions=[f"open {note}",f"menu {tag}","menu 317","stay 530","reader-idle"]
        sizes=["small","medium","large","off"]
        frames=[out/f"{mode}-{size}.png" for size in sizes]
        for i,path in enumerate(frames):
            path.unlink(missing_ok=True)
            (root/f".writer-done{i}").unlink(missing_ok=True)
            actions.extend(["git-state true 1 1 1 []",f"shot {path}"])
            if i<3: actions.extend([f"wait-for-writer {i}","stay 400","reader-idle"])
        steps.write_text("\n".join(actions)+"\n")
        with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
            SIMPLEMD_BLOOD_DRAW="cpu"),stderr=subprocess.PIPE,text=True) as child:
            try:
                for i,path in enumerate(frames[:-1]):
                    wait_marker(child,path)
                    choose(sizes[i+1])
                    (root/f".writer-done{i}").touch()
                log=child.communicate(timeout=20)[1]
                assert not child.returncode,(mode,log[-500:])
            finally:
                if child.poll() is None: child.kill()
        assert note.read_text()==current
        counts=[]
        for path in frames:
            with Image.open(path) as image:
                assert image.size==(1720,840)
                colors=image.convert("RGB").getcolors(100000)
                added=sum(n for n,(r,g,b) in colors if g-r>60 and g-b>25)
                removed=sum(n for n,(r,g,b) in colors if b-g>75 and r-g>75)
                counts.append((added,removed))
        print(mode,counts)
        assert counts[-1]==(0,0)
        for channel in zip(*counts):
            assert 0<channel[0]<channel[1]<channel[2],(mode,channel)
