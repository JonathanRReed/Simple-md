"""The strip, palette and Last Tab all route through the same split readers."""
from drive_cases import prove

cases=[]
for command in [92,193]:
    cases.append((f"split{command}",["Coast","Hill"],["open {1}",f"menu {command}",
        "focused-reader {1}","menu 108","focused-reader {0}","at Hill","at-right Coast",
        "menu 188","focused-reader {1}","menu 188","focused-reader {0}",
        "menu 109","focused-reader {1}","menu 36","key 13 0","focused-reader {0}",
        "menu 101","split closed","at Hill","menu 188","at Hill"]))
    name=f"close{command}"
    side="Right pane" if command==92 else "Bottom pane"
    cases.append((name,["First","Second","Third"],["open {1}","open {2}",f"menu {command}","menu 109","focused-reader {1}",
        f"selected-control {name}-1.md, {side}","menu 101","at Third","at-right First","menu 108","focused-reader {0}",
        "menu 101","split closed","at Third"]))
    name=f"edited{command}"
    cases.append((name,["First","Second"],["menu 51","type x","open {1}",f"menu {command}","menu 108","focused-reader {0}",
        "info-has Edited",f"selected-control {name}-0.md, Edited, {side}","menu 109",f"menu {command}","menu 108","menu 54","source-bytes First"]))
cases.append(("drag",["One","Two","Three"],["open {1}","open {2}","menu 108","menu 39","menu 194",
    "grab-tab 2","over-tab 0 before","drag-edge before","release-tab 0 before","choices drag-2.md|drag-0.md|drag-1.md",
    "selected-control drag-2.md, Pinned","grab-tab 0","over-tab 2 after","drag-edge after","release-tab 2 after",
    "choices drag-0.md|drag-1.md|drag-2.md","selected-control drag-2.md"]))
cases.append(("banner",["One","![Boat](https://127.0.0.1:9/boat.png)"],["open {1}","reader-idle","info-has Load pictures",
    "menu 36","palette-order 2 Load pictures","key 27 0"]))
for tag in (3,309):
    cases.append((f"new{tag}",["Existing"],[f"menu {tag}","carets 0,0","host-count 1","type Start",
        "source-bytes Start","menu 108","source-bytes Existing","menu 109","source-bytes Start","menu 54","source-bytes"]))
prove(cases)
