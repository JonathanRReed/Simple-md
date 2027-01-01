"""Keep the production file policy. Substitute an inactive window and local input."""
import os
from pathlib import Path
import hashlib
import subprocess
from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
app = root / "app"
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood")) / "cache/alone"
mirror = cache / hashlib.sha1(str(app).encode()).hexdigest()[:12]
subprocess.run([app/"alone","check","app"],check=True)

def swap(text, old, new):
    # A line that reads differently now would leave the shipped behavior in place without a word.
    assert text.count(old) == 1, old
    return text.replace(old, new)

with candidate(mirror) as stage:
    # Leave the command-line open, settings and journal initialization as shipped.
    main = stage/"app/main.blood"
    text = swap(main.read_text(), "Mac.start(if window { 1 } else if steps is .Some(_) { 2 } else { 0 })", "Mac.start(1)")
    script = r"at destination\nclick 1\nmenu 51\ntype refused\nmenu 52\nsay\nopen "
    script += str(stage/"notes/target.md")+r"\nmenu 51\ntype allowed\nmenu 52\nsay\nmenu 7\nquit?"
    start = text.index("        if steps is .Some(s) { code = drive")
    stop = text.index("        let end = std.hot.box_into_inner",start)
    main.write_text(text[:start]+'        code = drive("'+script+'",id,mut papers,jobs,news,io)\n'+text[stop:])
    desk = stage/"app/desk.blood"
    shown = swap(desk.read_text(), "start_hidden: beside != 0 || d.office.testing", "start_hidden: true")
    # The window appears with its first page. Show it behind the others, as in the window proofs.
    desk.write_text(swap(shown, "if d.office.testing { Mac.front(host) } else { let _ = ui.WindowHost.set_visible(host, 1) }", "Mac.front(host)"))
    exe = stage/"policy"
    subprocess.run([root/"bloodw","build","app.main","--release","-o","policy"],cwd=stage,check=True)
    notes = stage/"notes"
    notes.mkdir()
    first = notes/"first.md"
    second = notes/"target.md"
    first.write_text("[destination](target.md)")
    second.write_bytes(b"contents\r\n")
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(stage/"profile"))
    env.pop("SIMPLEMD_BLOOD_EDIT_ONLY",None)
    run = subprocess.run([exe,first],timeout=7,capture_output=True,env=env,text=True)
    print(run.stderr,flush=True)
    run.check_returncode()
    assert run.stderr.count("Open this file directly") == 1
    assert first.read_text()=="[destination](target.md)"
    assert second.read_bytes()==b"allowedcontents\r\n"
    assert not list((stage/"profile/drafts").glob("*.smd"))
    print("Followed link refused. Explicit open allowed. Both files verified.")
