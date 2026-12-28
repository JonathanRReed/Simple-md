"""Filter history, selection and private clipboard stay separate from the note."""
from drive_cases import prove, source

cases = []
for mode in (51, 59, 84):
    start = [f"menu {mode}", "writing-select 0 4"]
    cases.append((f"choose{mode}", ["Keep"], [*start, "menu 36", "type Bold", "choices Bold",
        "key 13 0", source("**Keep**"), "menu 54", source("Keep")]))
    cases.append((f"refuse{mode}", ["Keep"], [*start, "menu 36", "type Bold", "menu 13",
        "private-paste old", "deny-copy", "menu 57", "picker-query Bold", "clipboard-is old", source("Keep")]))
    for tag in (35, 36, 41, 194, 37, 98, 34):
        raw = "Keep\n\n# Heading\n\n- [ ] task\n\n[Lost](absent.md)"
        opened = [f"menu {tag}"]
        if tag == 194:
            opened += ["menu 189"]
        if tag == 98:
            opened += ["link-state complete"]
        if tag == 37:
            opened += [f"picker-row test{mode}x{tag}-0.md"]
        actions = ["type 猫", "menu 13", "menu 10", "clipboard-is 猫",
                   "private-paste Bold␊ignored", "menu 12", "menu 13", "menu 57", "clipboard-is Bold",
                   "menu 54", "menu 13", "menu 10", "clipboard-is Bold", "menu 54", "menu 13",
                   "menu 10", "clipboard-is 猫", "menu 55", "menu 13", "menu 10", "clipboard-is Bold",
                   "type New", "menu 13", "menu 10", "clipboard-is New"]
        cases.append((f"test{mode}x{tag}", [raw], [*start, *opened, *actions, source(raw), "carets 0,4"]))
    vim = [f"menu {mode}", "menu 167", "writing-select 0 4", "key 27 0", "type :", "vim-mode :"]
    cases.append((f"vim{mode}", ["Keep"], [*vim, "menu 62", "menu 57", source("Keep"), "vim-mode :",
        "private-paste s/K/B/", "menu 12", source("Keep"), "vim-mode :s/K/B/", "key 13 0", source("Beep"), "menu 167"]))
    tags = [*range(62,70), 72, 73, 99, *range(130,167), 195, 196]
    cases.append((f"block{mode}", ["Keep"], [*start,"menu 36","type Bold",
        *[action for tag in tags for action in (f"menu {tag}", "picker-query Bold", source("Keep"), "carets 0,4")]]))
cases.append(("nested", ["# Keep"], ["menu 51", "writing-select 2 6", "menu 34", "menu 36",
    "type Bold", "key 13 0", source("# **Keep**"), "menu 54", source("# Keep")]))
cases.append(("field-limit", ["Keep"], ["menu 51", "menu 36", "private-paste "+"😀"*129,
    "menu 12", "picker-query "+"😀"*128, "menu 13", "type Bold", "choices Bold", source("Keep")]))
cases.append(("find", ["Keep"], ["menu 14", "type Keep", "match 1 0", "menu 13", "menu 57",
    "clipboard-is Keep", "find-query", "menu 54", "find-query Keep", "match 1 0", "menu 13",
    "private-paste e", "menu 12", "find-query e", "match 2 0", "menu 54", "find-query Keep", source("Keep")]))
# The sidebar preference survives process restarts. Each case starts undocked.
for case in cases:
    prove([case])
