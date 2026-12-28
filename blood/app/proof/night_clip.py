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
    prove(cases)
