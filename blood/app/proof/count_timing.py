"""Selection counts yield to edits and ignore collapsed selections."""
from drive_cases import prove

body="North pier.\n\n"*20000
for mode in (51,59,84):
    prove([("typing",[body],["reader-idle",f"menu {mode}","writing-select 0 0","count-state empty",
        f"writing-select 0 {len(body)}","count-state deferred","writing-select 5 5","type x","carets 6,6",
        "count-state typing","type y","carets 7,7","count-state typing","menu 54",
        f"writing-select 0 {len(body)}","count-state deferred","reader-idle","count-state 40000",
        "writing-select 1 1","count-state empty"])])
