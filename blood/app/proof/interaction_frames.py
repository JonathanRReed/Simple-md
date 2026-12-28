"""Read the first submitted pixels, then redraw the settled state independently."""
from pathlib import Path
from PIL import Image, ImageChops
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    errors = []
    for mode in ("light", "dark"):
        for draw in ("cpu", "metal"):
            root = Path(tmp).resolve() / mode / draw / "session-proof"
            root.mkdir(parents=True)
            one, two = root/"Ferry.md", root/"Pier.md"
            one.write_text("# First sailing\n\n"+"The pier opens at sunrise.\n\n"*60)
            two.write_text("# Last sailing\n\n"+"The gate closes at dusk.\n\n"*60)
            home = root / f"{mode}-{draw}"
            home.mkdir()
            (home/"config").write_text(f"appearance={mode}\nautosave=false\nui-motion=off\nfolder-files-collapsed=true\n")
            steps = root/"steps"
            actions = [f"open {one}", "reader-idle"]
            cases = []
            def sample(name, action):
                cases.append(name)
                actions.extend([f"shot {home}/{name}-before.png", f"first-shot {home}/{name}-first.png {action}",
                                f"shot {home}/{name}-settled.png"])
            sample("open", f"open {two}")
            sample("tab", "menu 188")
            actions.append("at First")
            sample("wheel", "scroll -84")
            sample("resize", "size 710 580")
            sample("panel", "menu 34")
            actions.extend(["menu 34", "menu 51", "writing-select 0 0", "source-at 8"])
            sample("click", "click")
            sample("typing", "type x")
            actions.extend(["menu 54", "menu 187", "reader-idle"])
            sample("tab-close", "menu 101")
            # Keep the asynchronously loaded directory closed for this comparison.
            sample("sidebar", "menu 194")
            sample("sidebar-close", "menu 194")
            sample("find", "menu 14")
            sample("find-close", "key 27 0")
            sample("palette", "menu 36")
            sample("palette-close", "key 27 0")
            sample("split", "menu 84")
            sample("split-close", "menu 187")
            steps.write_text("\n".join(actions))
            env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                       SIMPLEMD_BLOOD_DRAW=draw)
            run = subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=25,
                                 capture_output=True,text=True)
            assert not run.returncode, run.stderr[-500:]
            for name in cases:
                def frame(stage):
                    return Image.open(home/f"{name}-{stage}.png").convert("RGB")
                first = frame("first")
                if not ImageChops.difference(first,frame("before")).getbbox():
                    errors.append((mode,draw,name,"stale"))
                changed = ImageChops.difference(first,frame("settled")).getbbox()
                if changed:
                    errors.append((mode,draw,name,changed))
                reference = Path(tmp) / f"{mode}-{name}.png"
                if draw == "cpu":
                    first.save(reference)
                else:
                    delta = ImageChops.difference(first, Image.open(reference))
                    if any(high > 2 for low, high in delta.getextrema()):
                        errors.append((mode, name, "CPU and Metal differ", delta.getextrema()))
                if os.getenv("READING_PICTURES"):
                    out = Path(os.environ["READING_PICTURES"])
                    out.mkdir(exist_ok=True, parents=True)
                    for stage in ("before", "first", "settled"):
                        frame(stage).save(out/f"{mode}-{draw}-{name}-{stage}.png")
    assert not errors, errors
    print("First and settled pixels match on CPU and Metal in both appearances", *cases)
