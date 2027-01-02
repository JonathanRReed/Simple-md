"""Vim operators use the same byte and undo checks in Source, Live and Split."""
from drive_cases import prove, source

for mode in (51,59,84):
    cases=[]
    for index,(body,keys,expected) in enumerate([
        ("one two", "dw", "two"), ("one two", "ywP", "one one two"), ("one two","cwA","A two"),
        ("one two", "diw", " two"), ("one two","yiwP","oneone two"), ("one two","ciwA","A two"),
        ("one two", "daw", "two"), ("one two","yawP","one one two"), ("one two","cawA","Atwo"),
        ("one\r\ntwo","dd","two"), ("one\r\ntwo","yyp","one\r\none\r\ntwo"),
        ("one\r\ntwo","ccA","A\r\ntwo"), ("one\ntwo", "J", "one two"),
        ("one\r\n  two\r\n  three", "3gJ", "one  two  three"),
        ("one\n  two\n  three","3J","one two three"), ("one","rX","Xne"),
        ("one","x","ne"), ("one","lX","ne"), ("one","RxY","xYe"),
        ("one","RRain","Rain"), ("猫👩‍🚀abc","R猫X","猫Xabc")
    ]):
        cases.append((f"op{mode}-{index}", [body], [f"menu {mode}", "menu 167","writing-select 0 0",
            "type "+keys, "key 27 0", "vim-mode NORMAL", source(expected), "menu 167"]))
    for i,(before,after) in enumerate([("issue -2","issue 1"),("0x0f","0x12"),("0b011","0b110"),("007","012")]):
        cases.append((f"number{mode}-{i}",[before],[f"menu {mode}", "menu 167","writing-select 0 0",
            "type 3","key 97 8",source(after), "type u",source(before),"key 114 8", source(after),
            "type 3","key 120 8",source(before), "menu 167"]))
    cases.append((f"repeat{mode}",["11"],[f"menu {mode}","menu 167","writing-select 0 0","key 97 8","type .",source("13"),
        "type u",source("12"),"key 114 8",source("13"),"menu 167"]))
    prove(cases)
