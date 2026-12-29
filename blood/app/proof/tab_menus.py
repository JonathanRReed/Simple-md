"""Right-click a background row without activating it, then use its menu."""
from drive_cases import prove

for label,command,expected in [
    ("others",314,[0,2]),
    ("below",315,[0,1,2]),
]:
    def names(order):
        return "choices "+"|".join(f"{label}-{i}.md" for i in order)
    prove([(label,["Pinned","First","Keep","Last"],[
        "menu 39","open {1}","open {2}","open {3}","menu 109","menu 194",
        names(range(4)),"to 45 160","right-tab","source-bytes First",
        "native-row 7 0 314 Close Other Tabs","native-row 7 1 315 Close Tabs Below",
        f"menu {command}",names(expected),"menu 110" if command==315 else "menu 109","source-bytes Keep",
        "menu 315",names(expected)])])

# The pin was opened last but sits above both ordinary tabs in the strip.
prove([("pin",["First","Second","Keep"],[
    "open {1}","open {2}","menu 39","menu 109","menu 194",
    "choices pin-2.md|pin-0.md|pin-1.md","to 45 96","right-tab","source-bytes First",
    "menu 315","choices pin-2.md","source-bytes Keep"])])
