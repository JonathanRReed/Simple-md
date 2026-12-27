"""Mac movement and deletion bindings and the Vim guard in editing-dom."""
from drive_cases import prove, source

raw = "first\nsecond\nthird"
cases = [
    ("movement", [raw], ["menu 51", "writing-select 9 9", "key 97 8", "carets 6,6", "key 101 10",
        "carets 6,12", "key 98 8", "carets 6,6", "key 102 8", "carets 7,7", "key 110 8",
        "carets 14,14", "key 112 8", "carets 7,7", "key 63233 1", "carets 18,18", "key 63232 3",
        "carets 18,0", source(raw)]),
    ("repeat", ["one one"], ["menu 51", "writing-select 0 3", "menu 163", "key 102 8",
        "carets 3,3 7,7", "key 104 8", source("on on"), "menu 54", source("one one")]),
]
for i, (key, mods, expected) in enumerate([
    (100,8,"first\nsecnd\nthird"), (104,8,"first\nseond\nthird"), (107,8,"first\nsec\nthird"),
    (111,8,"first\nsec\nond\nthird"), (116,8,"first\nseocnd\nthird"),
    (63232,4,"second\nfirst\nthird"), (63233,4,"first\nthird\nsecond"),
    (63232,6,"first\nsecond\nsecond\nthird"), (63233,6,"first\nsecond\nsecond\nthird"),
]):
    cases.append((f"key{i}", [raw], ["menu 51", "writing-select 9 9", f"key {key} {mods}",
                 source(expected), "menu 54", source(raw)]))
note = "- one\n- two\n\nplain line\nlast line"
at = note.index("plain")+2
last = note.index("last")
steps = ["menu 51", "menu 167"]
for key, mods in [(13,0),(127,0),(63272,0),(9,0), *[(ord(key),8) for key in "dokht"]]:
    steps += [f"writing-select {at} {at}", f"key {key} {mods}", "vim-mode NORMAL", source(note)]
steps += [f"writing-select {at} {at}", "key 13 0", f"carets {last},{last}",
          "writing-select 11 11", "type a", "vim-mode INSERT", "key 13 0",
          source(note.replace("two","two\n- ")), "key 27 0", "vim-mode NORMAL", "menu 167"]
cases.append(("guard", [note], steps))
cases += [
    ("boundaries",["abXc d"],["menu 51","writing-select 2 3","key 63232 4","carets 0,0",
        "writing-select 2 3","key 63233 4","carets 6,6",source("abXc d")]),
    ("multi",["abXc d\nabXc d"],["menu 51","writing-select 2 3","menu 164","key 63232 4","carets 0,0 7,7",
        "key 63233 4","carets 6,6 13,13",source("abXc d\nabXc d")]),
    ("selection", ["a\r\n猫\r\nend"], ["menu 51", "writing-select 3 8", "key 63233 4",
        source("a\r\nend\r\n猫"), "carets 8,11", "menu 54", source("a\r\n猫\r\nend")]),
    ("list", ["- one\n- two"], ["menu 51", "menu 167", "type x", source(" one\n- two"),
        "type u", source("- one\n- two"), "writing-select 6 6", "type i", "key 9 0",
        source("- one\n  - two"), "key 9 2", source("- one\n- two"), "key 27 0", "menu 167"]),
    ("table", ["| A | B |\n|---|---|"], ["menu 51", "menu 167", "writing-select 2 2", "type i",
        "key 9 0", "carets 6,6", "key 9 2", "carets 2,2", "key 27 0", "menu 167"]),
    ("unicode", ["a😀b"], ["menu 51", "writing-select 5 5", "key 116 8", source("ab😀"),
        "carets 6,6", "menu 54", source("a😀b"), "key 104 8", source("ab")]),
]
prove(cases)
