"""Check Source editing against the old editor-bindings cases."""
import sys
from drive_cases import prove, source
from night_edits import play

end = "key 63233 1"
down = "key 63233 0"
cases = []
for i, (before, after) in enumerate([
    ("- a\n- ", "- a\n"), ("1. a\n2. ", "1. a\n"), ("- [ ] a\n- [ ] ", "- [ ] a\n"),
    ("- a\n- b\n- ", "- a\n- b\n"), ("- a\r\n- ", "- a\r\n"),
    ("- a", "- a\n- "), ("- [x] a", "- [x] a\n- [ ] "), ("> a", "> a\n> "), ("3. a", "3. a\n4. "),
]):
    cases.append((f"enter{i}", [before], ["menu 51", end, "key 13 0", source(after), "menu 54", source(before)]))

for i, (before, after) in enumerate([
    ("1. a\n2. b", "1. a\n   2. b"), ("10. a\n11. b", "10. a\n    11. b"),
    ("1.  a\n2.  b", "1.  a\n    2.  b"), ("- a\n- b", "- a\n  - b"),
    ("- [ ] a\n- [ ] b", "- [ ] a\n  - [ ] b"), ("> 1. a\n> 2. b", "> 1. a\n>    2. b"),
    ("1. a\n2. b\n   more\n   - child\n3. c", "1. a\n   2. b\n      more\n      - child\n3. c"),
]):
    cases.append((f"tab{i}", [before], ["menu 51", down, "key 9 0", source(after),
                                        "key 9 2", source(before)]))
for i, before in enumerate(["```\nx\n```", "---\ntitle: T\n---\n\nBody", "# First\nBody\n# Next\n"]):
    cases.append((f"fold{i}", [before], ["menu 51", down, "menu 95", "folded 1",
                                         "menu 96", "folded 0", source(before)]))
chapter = "# One\n\n## Two\n\nBody\n\n# Three\n\nEnd"
group = "1. a\n2. b\n3. c\n4. d"
continued = "1. a\r\n2. b\n   continued\r\n3. c"
cases.extend([
    ("selected", [group], ["menu 51", down, "key 63233 2", "key 63235 2", "key 9 0",
                            source("1. a\n   2. b\n   3. c\n4. d"), "menu 54", source(group)]),
    ("boundary", [continued], ["menu 51", down, "key 63233 2", "key 63233 2", "key 9 0",
                               source("1. a\r\n   2. b\n      continued\r\n3. c"), "menu 54", source(continued)]),
    ("sections", [chapter], ["menu 51", "menu 190", "folded 2", "menu 191", "folded 0", source(chapter)]),
    ("escape", ["word"], ["menu 51", "menu 13", "carets 0,4", "key 27 0", "carets 4,4",
                          "key 27 0", "in-read", source("word")]),
    ("switch", [chapter, "Peer"], ["menu 51", "menu 95", "folded 1", "open {1}", "menu 188", "folded 1", source(chapter)]),
])
bulk = "start\r\n"+("0123456789"*100+"\n")*2100
cases.extend([
    ("large", [bulk, "Peer"], ["menu 51", "menu 13", "key 127 0", "open {1}", "menu 188",
                               "menu 54", source(bulk), "menu 55", source(""), "menu 54", source(bulk)]),
    ("history", ["Start", "Peer"], ["menu 51", end, "private-paste x", *["menu 162"]*250,
                                   source("Start"+"x"*250), "open {1}", "menu 188",
                                   *["menu 54"]*250, source("Start"), "menu 55",
                                   source("Startx"), "menu 54", source("Start")]),
])
prove(cases)


# Give the longer replay its own session. The original checks above keep
# their normal timeout and switch to another on-disk document.
play(sys.argv[1], "Start", ["menu 51", end, "private-paste x", *["menu 162"]*250,
    source("Start"+"x"*250), "menu 3", "menu 188", *["menu 54"]*250, source("Start"),
    "menu 55", source("Startx"), *["menu 55"]*249, source("Start"+"x"*250),
    *["menu 54"]*249, source("Startx"), "menu 54", source("Start")])
