"""The strip, palette and Last Tab all route through the same split readers."""
from drive_cases import prove

cases=[]
for command in [92,193]:
    cases.append((f"split{command}",["Coast","Hill"],["open {1}",f"menu {command}",
        "focused-reader {1}","menu 108","focused-reader {0}","at Hill","at-right Coast",
        "menu 188","focused-reader {1}","menu 188","focused-reader {0}",
        "menu 109","focused-reader {1}","menu 36","key 13 0","focused-reader {0}",
        "menu 101","split closed","at Hill","menu 188","at Hill"]))
prove(cases)
