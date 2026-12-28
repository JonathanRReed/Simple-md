"""Exercise scope switching and result filtering using only synthetic Spotlight output."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
build=Path(__file__).resolve().parents[2]/"build"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    repo=root/"notes"
    repo.mkdir()
    home=root/"profile"
    home.mkdir()
    coast=repo/"Coast.md"
    coast.write_text("# Harbor")
    candidate=root/"West coast.md"
    candidate.write_text("West")
    paths=[coast,candidate,candidate,root/"Library/Coast.md",root/"Cache/Coast.md",root/"node_modules/Coast.md",
           root/".git/Coast.md",root/"Editor.app/Coast.md",root/"Coast.txt",root.parent/"Coast.md"]
    steps=root/"steps"
    env=dict(os.environ,SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=str(home),
        SIMPLEMD_BLOOD_TEST_SPOTLIGHT="".join(str(p)+"\n" for p in paths),SIMPLEMD_BLOOD_DRAW="cpu")

    def check(config,*actions,frame=""):
        (home/"state").unlink(missing_ok=True)
        if frame: (home/"state").write_text(f"window = 0 0 {frame}\n")
        (home/"config").write_text(config)
        steps.write_text("\n".join([f"open {coast}","menu 35","type Coast",*actions]))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=10)
        assert run.returncode==0,run.stderr[-500:]
        assert (home/"config").read_text()==config

    one="choices Coast.md"
    two="choices Coast.md|West coast.md"
    check("",one,f"shot {build}/search-after.png","key 9 0","key 13 0",two,"key 27 0",
          "menu 35","type Coast",two,"key 9 0","key 127 0","picker-query Coas",
          "key 9 0","type t","picker-query Coast","key 63233 0","key 13 0","source-bytes West")
    check("",one,"key 27 0","menu 37","type Coast","menu 35","picker-query Coast",one)
    check("open-quickly-scope = everywhere\n",two,"to 374 214","key 13 0","source-bytes West",frame="900 820")
    check("open-quickly-scope = everywhere\n",two,"to 354 198","key 13 0","source-bytes West")
    check("open-quickly-scope = everywhere\n",two,"picker-row West coast.md","click","source-bytes West")
    check("open-quickly-scope = everywhere\n",two,"key 9 0","key 13 0",one)
    print("Session scope, config default, deduplication, exclusions and keyboard transfer passed")
