"""Generated notes only. The same words over a selection count as typed: the next letter goes after them."""
from drive_cases import prove, source

cases=[]
for mode in (51,59,84):
    for j,key in enumerate(["type ","client-insert "]):
        cases.append((f"letter{mode}-{j}",["cat dog"],[f"menu {mode}","writing-select 0 3",
            key+"c",key+"a",key+"t",source("cat dog"),key+"s",source("cats dog")]))
        cases.append((f"same{mode}-{j}",["c dog"],[f"menu {mode}","writing-select 0 1",
            key+"c",source("c dog"),"carets 1,1",key+"a",key+"t",source("cat dog")]))
        cases.append((f"backwards{mode}-{j}",["c dog"],[f"menu {mode}","writing-select 1 0",
            key+"c","carets 1,1",key+"a",source("ca dog")]))
    cases.append((f"paste{mode}",["cat dog"],[f"menu {mode}","writing-select 0 3",
        "private-paste cat","menu 12",source("cat dog"),"carets 3,3","type s",source("cats dog")]))
right="key 63235 0"
choose=["menu 51",right,right,"key 63235 2","menu 164","carets 2,3 9,10"]
raw="abXc d\nabXc d"
cases.append(("cursors",[raw],[*choose,"type X",source(raw),"carets 3,3 10,10","type Y",
    source("abXYc d\nabXYc d"),"menu 54",source(raw)]))
prove(cases)
