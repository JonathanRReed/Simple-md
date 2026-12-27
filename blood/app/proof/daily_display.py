"""Check Vim logical boundaries, matching symbols and wrapped row motions."""
from drive_cases import prove,source

cases=[]
for mode in (51,59,84):
    body="  a(b[c]d)\n  last"
    cases.append((f"symbol{mode}",[body],[f"menu {mode}","menu 167","writing-select 2 2",
        "type %","carets 9,9","type %","carets 3,3","type 2l%","carets 7,7",
        "type 0","carets 0,0","type ^","carets 2,2","type $","carets 9,9",
        "type G","carets 13,13","type gg","carets 2,2","menu 167",source(body)]))
    cases.append((f"lines{mode}",["abcd\nefgh\nijkl"],[f"menu {mode}", "menu 167","writing-select 0 0",
        "type 2l2j","carets 12,12","type h2k","carets 1,1","menu 167"]))
    if mode==59:
        body="0123 "*100+"0"
        cases.append(("live-wrap",[body],["size 620 580","menu 59","menu 167","writing-select 0 0",
            "type 2gj","visual-row 2 0","type gk","visual-row 1 0","type g$","visual-row 1 end",
            "type g0","visual-row 1 0","type gk","carets 0,0","menu 167",source(body)]))
        continue
    body="  "+"0123 "*80+"0"
    cases.append((f"wrap{mode}",[body],["size 620 580",f"menu {mode}", "menu 167", "writing-select 4 4",
        "type 2gj","visual-row 2 4","type gk","visual-row 1 4","type g0","visual-row 1 0",
        "type g$","visual-row 1 end","type g0gk","visual-row 0 0","type g^","carets 2,2",
        "menu 167",source(body)]))
prove(cases)
