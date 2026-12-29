"""Click Live checkboxes in display order, including notes moved after the prose."""
from drive_cases import prove, source

cases = []
for i,(raw,ordinal) in enumerate([("- [ ] only\n",1),("- not a task [ ]\n",0)]):
    for mode in (50,59):
        cases.append((f"absent{i}-{mode}",[raw],[f"menu {mode}",f"task-count {ordinal}",
            f"no-task {ordinal}","no-task 999999",source(raw)]))
for i, (raw, order) in enumerate([
    ("Reference[^n].\n\n[^n]: - [ ] footnote-task\n\n- [ ] ordinary-task\n",
     ["ordinary-task", "footnote-task"]),
    ("Second[^b], then first[^a].\n\n[^a]: - [ ] first-footnote\n      - [ ] nested-footnote\n\n"
     "[^b]: - [ ] second-footnote\n\n> - [ ] ordinary-quote\n",
     ["ordinary-quote", "second-footnote", "first-footnote", "nested-footnote"]),
]):
    for index, name in enumerate(order):
        cases.append((f"task{i}-{index}", [raw], ["menu 59", f"task-count {len(order)}",
            f"at-task {index}", "click", source(raw.replace("[ ] "+name, "[x] "+name)), "menu 54", source(raw)]))
broken = "- [ ] Actual\n\n<Card value={"
fixed = broken+"1} />"
def exact(body):
    return source(body).replace("{", "{{").replace("}", "}}")

cases.append(("repair-mdx", [broken], ["menu 59", f"writing-select {len(broken)} {len(broken)}",
    "at-task 0", "click", exact(broken), "type 1}} />", exact(fixed),
    "at-task 0", "click", exact(fixed.replace("[ ]", "[x]")), "menu 54", exact(fixed)]))
# Reuse the previous coordinates after deleting the target. A stale click must not toggle its neighbor.
raw = "- [ ] First\n- [ ] Second"
cases.append(("gone", [raw], ["menu 59", "task-count 2", "at-task 1", f"writing-select 11 {len(raw)}",
    "key 127 0", "task-count 1", "click", source("- [ ] First"), "menu 54", source(raw)]))
prove(cases)
