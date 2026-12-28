"""Exercise Live beyond the previous app's file limit and on incomplete JSX."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=Path("build").resolve()) as tmp:
    root = Path(tmp)
    steps = root/"steps"

    def check(name, raw, actions):
        path = root/name
        path.write_text(raw)
        steps.write_text(f"open {path}\nsize 520 700\nmenu 59\n{actions}\n")
        subprocess.run([exe,"--headless-drive",steps],check=True,timeout=25,
                       env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"settings"),
                                SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"))
        assert path.read_text()==raw

    body = ("Walking along the river. "*20+"\n\n")*600
    assert len(body)>250000
    for suffix in ("md","mdx"):
        check("Harbor."+suffix,body,"live-wrapped\ntype x\nlive-wrapped\nmenu 54\nlive-wrapped")
    check("Nested.mdx","<Box>"*129+"child"+"</Box>"*129,
          "drawn-block Nested MDX shown as source")
    print("Live stayed selected and wrapped above 250,000 characters through typing and undo. Excess depth showed a diagnostic.")
