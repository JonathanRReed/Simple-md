"""Compare the Tasks list, heading edits and fold boundary for the same YAML."""
from drive_cases import prove, source

cases = []
for nl in ["\n", "\r\n", "\r"]:
    bom = "" if nl=="\n" else "\ufeff"
    for header, closed in [
        ("---\ntitle: x\n- [ ] sample\n--- \n\n", True),
        ("--- \ntitle: x\n- [ ] sample\n...\n---\n\n", True),
        ("---\ntitle: x\n- [ ] sample\n...\n\n", False),
        ("---\ntitle: x\n- [ ] sample\n\n", False),
        ("---\n---\n\n", False),
        ("---\n\n---\n", True),
    ]:
        raw = (header+"- [ ] visible").replace("\n", nl)
        first = "sample" if not closed and "sample" in raw else "visible"
        labels = ("[ ] sample|" if first=="sample" else "")+"[ ] visible"
        picker = ["menu 41", "choices "+labels]
        actions = [*picker, "key 27 0", "menu 51", "menu 95", f"folded {int(closed)}", "menu 96"]
        if "title" in raw:
            at = raw.index("title")
            actions += [f"writing-select {at} {at}", "menu 65"]
            if not closed:
                actions += [source(raw.replace("title", "# title")), "menu 54"]
            actions += [source(raw)]
        actions += ["menu 59", *picker, "key 13 0", "menu 67", source(raw.replace("[ ] "+first, "[x] "+first)),
                    "menu 54", source(raw)]
        cases.append((f"yaml{len(cases)}", [bom+raw], actions))
prove(cases)
