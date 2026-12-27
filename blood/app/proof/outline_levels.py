"""Use separate disposable profiles. Click a depth-four heading near the midpoint."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder).resolve()
    note=root/"Ferry.md"
    text="The lake was calm.\n\n"*90
    note.write_text("# North pier\n\n"+text+"#### Ferry return\n\n"+text)
    for level,enabled in [(3,True),(4,True),(4,False)]:
        profile=root/f"prefs-{level}-{enabled}"
        profile.mkdir()
        (profile/"config").write_text(f"outline-rail = {str(enabled).lower()}\noutline-rail-levels = {level}\nui-motion = off\n")
        steps=root/"steps"
        steps.write_text(f"""open {note}
size 800 600
to 12 300
click
say
menu 34
type retrun ferry
key 13 0
say
""")
        result=subprocess.run([sys.argv[1],"--headless-drive",steps],text=True,capture_output=True,
                              env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile)),timeout=10)
        assert result.returncode==0,result.stderr
        first,last=map(float,re.findall(r"offset ([\d.]+)",result.stderr))
        # A marker goes to its heading, the bare rail to the clicked place. Without a rail nothing moves.
        assert (first>500)==enabled and last>500,result.stderr
        def after_click(more):
            # The app reopens a note where it was left, so start without a history.
            for path in profile.iterdir():
                if path.name!="config": path.unlink()
            steps.write_text(f"open {note}\nsize 800 600\nto 12 300\nclick\n{more}\n")
            return subprocess.run([sys.argv[1],"--headless-drive",steps],text=True,capture_output=True,
                                  env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile)),timeout=10).returncode==0
        # Heights above are estimates, so ask whether the heading is within 150 points of the top.
        marker=enabled and level==4
        assert after_click("size 800 150\nat Ferry")==marker,(level,enabled)
        if marker:
            # The path of headings waits until the heading itself has scrolled away: it would cover it.
            assert not after_click("info-has Ferry")
            assert after_click("scroll -120\ninfo-has North pier › Ferry return")
