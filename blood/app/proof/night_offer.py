"""No handler lookup or registration. The driver records requests and supplies replies."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    steps=root/"steps"
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    def run(*actions):
        steps.write_text("\n".join(actions))
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=12)
        assert not p.returncode,p.stderr[-700:]
    sent="query .md 5000|register .md .markdown .mdown .mkd .mdx 10000"
    run("offer hidden","handler 0 check","handler 1 unknown","offer hidden","handler 2 ours","offer hidden",
        "handler 3 other","offer set","click","info-has Setting default…","click","handler 2502","handler-calls "+sent,
        "handler 2503","handler-calls "+sent+"|query .md 5000","handler 2504 ours","offer hidden",
        "handler 3000 other","offer hide","click","offer hidden","menu 7","quit?")
    state=(root/"profile/state").read_text()
    assert "hide-default-offer = true" in state
    run("handler 0 other","offer hidden","handler-calls")
    env["SIMPLEMD_BLOOD_HOME"]=str(root/"results")
    run("handler 0 other","offer set","click","handler-result md=ok mdx=refused mkd=unregistered",
        "notice-is SimpleMD Blood now opens .md. macOS declined .mdx. macOS does not recognize .mkd.","offer hidden",
        "handler 1 other","offer set","click","handler-result bad","notice-is Invalid default app result.","offer hidden")
    env["SIMPLEMD_BLOOD_HOME"]=str(root/"settings")
    run("handler 0 other","default-button 2","menu 97","handler-calls query .md 5000","handler 1 ours","default-button 1",
        "menu 97","handler 2 other","default-button 2","default-button 4","default-button 3",
        "handler-result md=ok","default-button 1","handler-calls query .md 5000|"+sent)
    env["SIMPLEMD_BLOOD_HOME"]=str(root/"fresh-window")
    note=root/"Trip.md"
    note.write_text("First")
    run("handler 0 ours",f"open {note}","source-bytes First","handler 1 other","reopen new-window",
        "handler-calls query .md 5000","handler 2 other","offer set")
    print("Offer, disabled pending click, recheck, dismissal and restart passed")
