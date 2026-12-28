"""Generated notes only. Insert above a rendered task and exercise the next click."""
from drive_cases import prove, source

cases = []
for i, ending in enumerate(["\n", "\r\n", "\r"]):
    for j, tail in enumerate(["",ending]):
        raw = ending.join(["Before", "Keep","After"])+tail
        at = len("Before"+ending)
        cases.append((f"html{i}{j}",[raw],["menu 51",f"writing-select {at} {at}",
            "private-html <p>One</p><p>Two</p>","menu 72",
            source(raw[:at]+"One"+ending*2+"Two"+raw[at:]),"menu 54",source(raw)]))
raw="- [ ] North\n- [ ] South"
prefix="A new line.\n"
cases.append(("tasks",[raw],["menu 59","at-task 1","writing-select 0 0","insert-and-click A new line.␊",source(prefix+raw),"at-task 1","click",
    source(prefix+"- [ ] North\n- [x] South"),"menu 54",source(prefix+raw)]))
for mode in (51,59):
    cases.append((f"learn{mode}",["A qzzwrd now"],[f"menu {mode}","spelling-choice 2 8","menu 203",
        "learned qzzwrd",source("A qzzwrd now")]))
prove(cases)
