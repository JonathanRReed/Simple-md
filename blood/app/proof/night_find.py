"""The first editor frame clears stale results and arms a new revision timer."""
from drive_cases import prove,source

prove([(f"recount{mode}",["Lake"],[f"menu {mode}","writing-select 0 0","menu 14",
    "recount-edit A","recount-edit B",source("ABLake"),"reader-idle","recount-complete",source("ABLake")])
    for mode in (51,59,84)])
