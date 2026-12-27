"""Select each task by its position in Tasks, then compare the entire source."""
from drive_cases import prove, source

fixtures = [
    ("mixed", "- [ ] a\n\n1. [x] b\n\n  * [X] c\n", ["[ ] a", "[x] b", "[X] c"]),
    ("nested", "> - [ ] quoted\n\n1) [x] ordered\n   - [ ] nested\n",
        ["[ ] quoted", "[x] ordered", "[ ] nested"]),
    ("hidden", "---\n- [ ] metadata\n---\n\n```md\n- [ ] example\n```\n\n    - [ ] indented\n\n- [ ]\n\n- [ ] actual\n",
        ["[ ] actual"]),
    ("math", "$$\n- [ ] math-only\n$$\n\n- [ ] actual\n", ["[ ] actual"]),
    ("alert", "$$\n\\begin{aligned}\n- [ ] math-only\n\\end{aligned}\n$$\n\n> [!NOTE]\n> - [ ] actual\n",
        ["[ ] actual"]),
    ("yaml", "\ufeff--- \r\ntitle: x\r\n- [ ] YAML\r\n--- \r\n\r\n- [ ] visible", ["[ ] visible"]),
]
def exact(value):
    return source(value).replace("{", "{{").replace("}", "}}")


cases = []
for name, body, labels in fixtures:
    raw = body.removeprefix("\ufeff")
    for index, label in enumerate(labels):
        pos = raw.rfind("\n", 0, raw.index(label))+1
        new = ("[x]" if label[1]==" " else "[ ]")+label[3:]
        cases.append((name+str(index), [body], ["menu 51", "menu 41", "choices "+"|".join(labels),
            *(["key 63233 0"]*index), "key 13 0", f"carets {pos},{pos}", "menu 67",
            exact(raw.replace(label, new)), "menu 54", exact(raw)]))
prove(cases)
