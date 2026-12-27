"""Whole-word Vim searches wrap, skip prefixes and select complete matches."""
from drive_cases import prove, source

cases=[]
for mode in (51,59,84):
    body="cat catalog cat cat"
    start=[f"menu {mode}","menu 167","writing-select 1 1"]
    end=["menu 167",source(body)]
    cases.append((f"word{mode}",[body],start+["type *","carets 12,12","type n","carets 16,16",
        "type n","carets 0,0","type #","carets 16,16","type N","carets 0,0",
        "type gn","vim-mode VISUAL","carets 0,3","type d",source(" catalog cat cat"),"type u"]+end))
    cases.append((f"back{mode}",[body],start+["type ?cat","key 13 0","carets 0,0",
        "type n","carets 16,16","type N","carets 0,0","type lllgn","carets 0,3","key 27 0"]+end))
    cases.append((f"forward{mode}",[body],start+["type /cat","key 13 0","carets 4,4","type n",
        "carets 12,12","type N","carets 4,4","type gn","carets 4,7","key 27 0",
        "writing-select 10 10","type gN","carets 4,7","key 27 0"]+end))
prove(cases)
