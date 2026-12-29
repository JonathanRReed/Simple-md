"""Right-click a background row without activating it, then use its menu."""
from drive_cases import prove

for label,command,expected in [
    ("others",312,[0,2]),
    ("below",313,[0,1,2]),
]:
    def names(order):
        return "choices "+"|".join(f"{label}-{i}.md" for i in order)
    prove([(label,["Pinned","First","Keep","Last"],[
        "menu 39","open {1}","open {2}","open {3}","menu 109","menu 194",
        names(range(4)),"to 45 160","right-tab","source-bytes First",
        "native-row 7 0 312 Close Other Tabs","native-row 7 1 313 Close Tabs Below",
        f"menu {command}",names(expected),"menu 110" if command==313 else "menu 109","source-bytes Keep",
        "menu 313",names(expected)])])
