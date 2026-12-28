"""Cut must leave the selection intact if the private clipboard refuses it."""
from drive_cases import prove, source

cases = []
for mode in (51, 59, 84):
    start = [f"menu {mode}", "writing-select 1 4", "private-paste old"]
    cases.append((f"refused{mode}", ["a猫b"], [*start, "deny-copy", "menu 57",
        "clipboard-is old", source("a猫b"), "carets 1,4"]))
    cases.append((f"accepted{mode}", ["a猫b"], [*start, "menu 57",
        "clipboard-is 猫", source("ab"), "menu 54", source("a猫b")]))
prove(cases)
