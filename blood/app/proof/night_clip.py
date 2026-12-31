"""The previous clipboard and all source bytes survive a refused Cut."""
from drive_cases import prove,source
import sys

raw="猫 north\r\nSouth"
failure="notice-is Could not write to the clipboard."
if "--before" in sys.argv:
    prove([("original",[raw],["menu 51","writing-select 0 3","deny-copy","menu 57",source(" north\r\nSouth")])])
else:
    cases=[]
    for mode in (51,59,84):
        cases.append((f"cut{mode}",[raw],[f"menu {mode}","writing-select 0 3","menu 57","clipboard-is 猫",
            source(" north\r\nSouth"),"menu 54",source(raw),"writing-select 0 3","private-paste Keep",
            "deny-copy","menu 57",source(raw),"carets 0,3","clipboard-is Keep",failure]))
    for name,body,command,notice in [
        ("source",raw,11,"Markdown copied."), ("section","# Head\n\nWalk",40,"Section copied."),
        ("code","\x60\x60\x60\nexample\n\x60\x60\x60",89,"Code copied."),
        ("table","| One | Two |\n| --- | --- |\n| A | B |",86,"Table copied.")]:
        cases.append((name,[body],[f"menu {command}","notice-is "+notice,"deny-copy",f"menu {command}",failure,source(body)]))
    cases.extend([
        ("time",["```\nExample\n```"],["copy-feedback 89","code-confirmed 1","reader-idle","reader-idle","reader-idle","reader-idle","code-confirmed 0"]),
        ("heading",["# North\n\nCoast"],["menu 34","menu 183","notice-is Heading link copied.","deny-copy","menu 183",failure]),
        ("svg",["```mermaid\nflowchart LR\n A[Client] --> B[API]\n```"],
         ["size 900 640","reader-idle","to 450 80","click","picture-zoom 0","to 335 619","click",
          "notice-is SVG copied.","deny-copy","click","notice-is Could not copy the diagram."]),
    ])
    prove(cases)
    # Non-UTF-8 Copy as Markdown checks the focused reader in split view and the copied bytes.
    from pathlib import Path
    import os, subprocess, tempfile
    with tempfile.TemporaryDirectory() as td:
        root=Path(td).resolve()
        clean=root/"clean.md"; clean.write_text("Clean right")
        bad=root/"bad.md"; bad.write_bytes(b"Bad \xff right")
        sliced=root/"sliced.md"; sliced.write_bytes(b"Clean\n\nBad \xff right")
        warn="Markdown copied. \ufffd stands for what isn't UTF-8."
        for name,actions in [
            ("split-right-bad",[f"open {bad}",f"open {clean}","menu 92","menu 93","menu 11","clipboard-is Bad \ufffd right",f"notice-is {warn}"]),
            ("split-right-clean",[f"open {clean}",f"open {bad}","menu 92","menu 93","menu 11","clipboard-is Clean right","notice-is Markdown copied."]),
            ("clean-slice",[f"open {sliced}","size 800 500","drag Clean","menu 11","notice-is Markdown copied."]),
        ]:
            home=root/name; home.mkdir()
            (home/"config").write_text("autosave = false\n")
            steps=root/"steps"; steps.write_text("\n".join(actions))
            r=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
                SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
                capture_output=True,text=True,timeout=15)
            assert r.returncode==0,(name,r.stderr[-400:])
