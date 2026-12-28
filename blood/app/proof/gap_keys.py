"""Send physical key codes and modifiers through Desk.event with generated notes."""
from drive_cases import prove,source

raw="one ``` and ````\r\ntwo"
for mode in (51,59,84):
    prove([
        ("headings",["Ferry"],[f"menu {mode}","writing-select 0 5","hardware-key 20 9",source("### Ferry"),
         "hardware-key 23 9",source("##### Ferry"),"hardware-key 29 9",source("Ferry")]),
        ("fence",[raw],[f"menu {mode}",f"writing-select 0 {len(raw)}","menu 66",source("`````\r\n"+raw+"\r\n`````"),
         f"writing-select 0 {len(raw)+14}","menu 66",source(raw)]),
    ])
prove([("quick",["Ferry","Shore","Tide"],["open {1}","open {2}","open {0}",source("Ferry"),
    "menu 194","choices quick-0.md|quick-1.md|quick-2.md","menu 194","menu 109",source("Shore"),
    "menu 101","hardware-key 17 3",source("Shore"),"hardware-key 31 3","type quick-2","choices quick-2.md",
    "key 13 0",source("Tide")])])
for i,(body,wrapped) in enumerate([("a`b","``a`b``"),("`a","`` `a ``"),("a``b`c","```a``b`c```"),("plain","`plain`"),(" both ","`  both  `")]):
    prove([(f"inline{i}",[body],["menu 51",f"writing-select 0 {len(body)}","menu 145",source(wrapped),
        "menu 145",source(body),f"carets 0,{len(body)}"])])
long="`"*10+" edge"
prove([("long",["Before "+long+" after"],["menu 51",f"writing-select 7 {7+len(long)}","menu 145",
       source("Before "+"`"*11+" "+long+" "+"`"*11+" after"),"menu 145",source("Before "+long+" after")])])
