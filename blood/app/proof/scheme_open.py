"""Check the app-side URL order and the command argument. Never register or invoke a scheme."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import quote

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"session-proof"
    home.mkdir()
    note=home/"Ferry Schedule.md"
    note.write_text("# Coast\n\n"+"Water\n\n"*100+"# Arrival\n\nPort")
    profile=home/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave=false\n")
    steps=home/"steps"
    env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu")
    def run(actions,*args):
        steps.write_text("\n".join(actions))
        p=subprocess.run([sys.argv[1],"--headless-drive",steps,*args],env=env,capture_output=True,text=True,timeout=12)
        assert not p.returncode,p.stderr[-700:]
    def url_path(p):
        s = p.as_posix()
        return s[2:] if sys.platform == "win32" and len(s) >= 3 and s[1] == ":" else s
    scheme="simplemd-blood://open?path="
    url=scheme+quote(url_path(note),safe="")
    bad="open-scheme 1 "+url+"&line=0"
    what="notice-is This link needs a readable Markdown file."
    run([bad,what,"background-notice 1 New","notice-is New","open-scheme 11000 "+url+"&line=0",
         "notice-is New","open-scheme 13000 "+url+"&line=0",what])
    run(["open-scheme 10 "+url+"&heading=arrival","at Arrival"])
    run(["open-scheme 10 "+url+"&line=203","mode-place"])
    run(["at Arrival"],url+"&heading=arrival")
    missing=home/"Missing.md"
    run(["open-scheme 1 "+scheme+url_path(missing),what])
    assert not missing.exists()
    (home/"Other.txt").write_text("Other")
    (home/"Other.md").symlink_to(home/"Other.txt")
    run(["open-scheme 1 "+scheme+url_path(home/"Other.md"),what])
    print("Scheme paths, locations, refusal interval and missing and unsupported destinations passed.")
