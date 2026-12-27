"""Visit each of three editor previews after changing the shared reading style."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    (home/"config").write_text("""reading-font-family=Helvetica
reading-line-height=1.8
content-width=63
writing-font-size=20
writing-line-height=1.5
source-wrap=true
source-line-numbers=true
code-font-family=Menlo
""")
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    actions=[]
    for name in ("Hill","Grove","Canal"):
        note=root/(name+".md")
        note.write_text(f"# {name}\n\n"+"Walk. "*80)
        actions.extend([f"open {note}","menu 84","source-layout 25.5 Menlo","reading-layout 5 180 63",f"at {name}"])
    for github in [True,False]:
        actions.append("menu 48")
        for i,name in enumerate(("Hill","Grove","Canal")):
            actions.extend([f"menu {108+i}",f"at {name}","source-layout 25.5 Menlo",
                            "preview-style "+("github" if github else "editorial")])
            if not github: actions.append("reading-layout 5 180 63")
    steps=root/"steps"
    for omit in [False,True]:
        sequence=actions.copy()
        if omit: sequence.remove("menu 48")
        steps.write_text("\n".join(sequence))
        result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=15)
        if omit: assert result.returncode and "FAILED preview-style github" in result.stderr, result.stderr
        elif result.returncode: sys.exit(result.stderr)
print("All three split panes changed style, omitted action rejected")
