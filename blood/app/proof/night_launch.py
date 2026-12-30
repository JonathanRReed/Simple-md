"""Deliver native file orders before the first window and while draining the queue."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    files=[root/name for name in ["Start.md","Next.md","Last.md","Not text.pdf","Broken.md"]]
    for p in files: p.write_text(p.stem)
    files[-1].write_bytes(b"\x00\x01")
    steps=root/"steps"
    def run(name,commands,args=(),state="",**extra):
        profile=root/name
        profile.mkdir()
        (profile/"state").write_text(state)
        if extra.get("SIMPLEMD_BLOOD_RESTORE"):
            (profile/"tabs").write_text(f"window\nselected {files[0]}\n")
        (profile/"config").write_text("autosave=false\nreading-font-family=Georgia\ncontent-width=61\nreading-line-height=1.72\n")
        steps.write_text("\n".join(commands))
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu",**{k:str(v) for k,v in extra.items()})
        p=subprocess.run([sys.argv[1],"--headless-drive",steps,*args],env=env,capture_output=True,text=True,timeout=15)
        assert not p.returncode,(name,p.stderr[-450:])
    run("orders",["source-bytes Next","menu 108","source-bytes Start","menu 109","source-bytes Next"],
        SIMPLEMD_BLOOD_TEST_OPEN=files[0],SIMPLEMD_BLOOD_TEST_DURING_OPEN=files[1])
    run("extension",["notice-is Cannot open Not text.pdf as text.","welcome-action new"],SIMPLEMD_BLOOD_TEST_OPEN=files[3])
    run("binary",["source-bytes Last","menu 194","choices Broken.md|Last.md"],
        SIMPLEMD_BLOOD_TEST_OPEN=files[4],SIMPLEMD_BLOOD_TEST_DURING_OPEN=files[2])
    run("first",["reading-layout 3 172 61","source-bytes Start"],args=[files[0]])
    state="".join(f"pin = {p}\n" for p in files[1:3])
    run("barrier",["source-bytes Start","sleeping-pins Last.md","release-pin","source-bytes Start",
        "sleeping-pins Next.md|Last.md","menu 194","choices Next.md|Last.md|Start.md","menu 194",
        "menu 108","source-bytes Next","sleeping-pins Last.md","menu 109","source-bytes Last","sleeping-pins",
        "reading-layout 3 172 61"],args=[files[0]],state=state,SIMPLEMD_BLOOD_HOLD_PIN=files[1])
    run("no-request",["source-bytes Last","sleeping-pins Next.md","menu 194","choices Next.md|Last.md"],state=state)
    run("remembered",["source-bytes Start","sleeping-pins Next.md|Last.md","menu 194",
        "choices Next.md|Last.md|Start.md","menu 194","source-bytes Start"],state=state,SIMPLEMD_BLOOD_RESTORE="1")
    print("Native orders, extension policy, launch theme, held first pin and lazy pin order passed")
