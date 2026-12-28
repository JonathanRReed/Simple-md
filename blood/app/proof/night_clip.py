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
