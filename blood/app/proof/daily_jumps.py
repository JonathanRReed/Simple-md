"""Exercise mark, jump and branch positions after edits without touching disk."""
from drive_cases import prove,source

cases=[]
body="  North\n  South\n  East\n  West"
for mode in (51,59,84):
    start=[f"menu {mode}","menu 167","writing-select 4 4"]
    cases.append((f"marks{mode}",[body],start+["type maG","carets 25,25","type 'a","carets 2,2",
        "type `a","carets 4,4","key 111 8","carets 2,2","key 111 8","carets 25,25",
        "key 105 8","carets 2,2","key 105 8","carets 4,4","menu 167",source(body)]))
    cases.append((f"mapped{mode}",[body],start+["type Ggg","carets 2,2","type ixyz","key 27 0",
        "key 111 8","carets 28,28","type 2G","carets 13,13","key 105 8","carets 13,13",
        source("  xyzNorth\n  South\n  East\n  West"),"menu 167"]))
prove(cases)
