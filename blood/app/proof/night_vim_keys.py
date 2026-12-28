"""Use the marked text client, not a substitute Vim parser."""
from drive_cases import prove,source

cases=[]
for mode in [51,59,84]:
    start=[f"menu {mode}","menu 167","writing-select 0 0"]
    cases.append((f"guard{mode}",["one two"],start+["key 63235 4","carets 3,3","key 63235 1","carets 7,7",
        "key 9 0","key 127 0","key 63272 0","key 104 8",source("one two"),
        "ime-mark に","preedit-is に","key 13 0","key 9 0","key 127 0","key 63272 0","key 104 8",
        "preedit-is に",source("one two"),"ime-commit 日","preedit-is",source("one two日"),"menu 54",source("one two"),"menu 167"]))
    cases.append((f"highlights{mode}",["one one"],start+["type /one","key 13 0","match 2 0",
        "type :noh","key 13 0","match 0 0","type n","carets 0,0","menu 167"]))
    cases.append((f"remap{mode}",["abc"],start+["type :nmap zzq x","key 13 0","type zzq",source("bc"),
        "type :imap Q <Esc>","key 13 0","type iQ","vim-mode NORMAL","type i","client-insert Q","vim-mode NORMAL",
        "type :iunmap Q","key 13 0","type iQ","key 27 0",source("Qbc"),"menu 167"]))
prove(cases)
