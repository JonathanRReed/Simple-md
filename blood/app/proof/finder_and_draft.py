"""Start with a waiting draft while Finder asks for another file, as a double click does.

`build` makes a driver that queues the open before the first round, where take_orders
finds a file that AppKit delivered during startup. Product code stays the same.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
exe = root/"build/finder"
if sys.argv[1] == "build":
    app = root/"app"
    cache = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
    mirror = cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
    subprocess.run([app/"alone", "check", "app"], check=True)
    drive = mirror/"app/drive.blood"
    original = drive.read_text()
    mark = "    let at = Driver {}\n    let held_output: Option<Output> = .None\n    settle(id"
    assert original.count(mark) == 1
    try:
        drive.write_text(original.replace(mark, """    let at = Driver {}
    let held_output: Option<Output> = .None
    if steps.starts_with("finder ") {
        let (first,rest) = cut(steps,'\\n')
        let d = std.hot.box_take<Desk>(id)
        d.open_file(first[7..first.len()].clone(),0,jobs)
        std.hot.box_put<Desk>(id,move d)
        steps = rest
    }
    settle(id""").replace("fn drive(steps: str,", "fn drive(mut_steps: str,", 1).replace(
            "    let at = Driver {}\n    let held_output: Option<Output> = .None\n    if steps.starts_with",
            "    let steps = mut_steps.clone()\n    let at = Driver {}\n    let held_output: Option<Output> = .None\n    if steps.starts_with", 1))
        subprocess.run([root/"bloodw", "build", "app.main", "--release", "-o", exe], cwd=mirror, check=True)
    finally:
        drive.write_text(original)
    sys.exit()

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    box = Path(tmp).resolve()
    (box/"home").mkdir()
    (box/"home/config").write_text("autosave = false\n")
    first, second = box/"first.md", box/"second.md"
    first.write_text("alpha\n")
    second.write_text("- [ ] bravo\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(box/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(box))

    def run(steps, kill=False):
        (box/"steps").write_text(steps)
        with subprocess.Popen([exe, "--headless-drive", box/"steps"], env=env, stderr=subprocess.PIPE, text=True) as child:
            out = []
            for line in child.stderr:
                out.append(line)
                if kill and line.startswith("windows "):
                    child.kill()
                    break
            child.wait(timeout=20)
        return "".join(out)

    run(f"open {first}\nmenu 51\ntype unsaved\nsay\n", kill=True)
    assert len(list((box/".drafts").glob("*.smd"))) == 1
    seen = run(f"finder {second}\nsay\n")
    print("start:", seen)
    edited = run(f"finder {second}\nsay\nmenu 51\nsay\ntype X\nsource-bytes X-␠[␠]␠bravo␊\n")
    print("edit:", edited)
    assert "windows 2" in seen, "the draft is hidden behind the opened file"
    assert "FAILED" not in edited, "typing went to the draft of another file"
