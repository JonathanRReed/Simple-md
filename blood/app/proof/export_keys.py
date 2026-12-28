"""Check the buttons on the actual alert without presenting a sheet."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.getenv("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"session-proof"
    home.mkdir()
    note=home/"Coast.md"
    note.write_text("Ferry")
    steps=home/"steps"
    env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home/"profile"),
             SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu",
             SIMPLEMD_BLOOD_OUTPUT_TEST="retry",TMPDIR=str(home))
    for tag,extension,mime in [(46,"pdf","com.adobe.pdf"),(47,"html","public.html")]:
        occupied=home/f"result1.{extension}"
        occupied.write_text("Original")
        dest=home/f"result2.{extension}"
        steps.write_text(f"open {note}\nmenu {tag}\nsource-bytes Ferry\n")
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=15)
        assert not p.returncode,p.stderr[-600:]
        log=p.stderr
        assert "export key: Try Again 13\nexport key: Cancel 27" in log,log
        assert log.count(f"in {home} filter {mime}")==2 and log.count("reveal:")==1,log
        assert f"reveal: {dest}\n" in log and dest.stat().st_size>0 and occupied.read_text()=="Original"
    print("Return retries, Escape cancels, both formats reveal only a completed file.")
    (home/"result1.html").unlink()
    steps.write_text("menu 47\nsource-bytes Ferry\n")
    p=subprocess.run([sys.argv[1],"--headless-drive",steps,"-"],env=env,input="Ferry",capture_output=True,text=True,timeout=15)
    assert not p.returncode and "/Documents filter public.html" in p.stderr,p.stderr[-400:]
    assert f"reveal: {home}/result1.html" in p.stderr
    print("A pathless export suggests Documents.")
