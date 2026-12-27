"""Electron editor-bindings, inline-commands, writing-edges and writing-commands cases."""
from drive_cases import prove, source

cases = []


def edit(name, raw, a, b, action, result):
    steps = ["menu 51", f"writing-select {a} {b}", action, source(result), "menu 54", source(raw)]
    cases.append((name, [raw], [step.replace("{", "{{").replace("}", "}}") for step in steps]))


edit("empty", "a word b", 3, 3, "type *", "a w*ord b")
for i, char in enumerate(["a", "{", "#"]):
    edit(f"other{i}", "a word b", 2, 6, "type "+char, "a "+char+" b")
for i, raw in enumerate(["```\nlet word = 1\n```", "Use `word` here", "---\ntitle: word\n---\n\nBody",
                         "    word in code\n", '<div title="word">\n\n</div>', "[label](https://word.test)",
                         '<Card title="word" />', "Value {word}"]):
    a = raw.index("word")
    edit(f"literal{i}" + ("-mdx" if i >= 6 else ""), raw, a, a+4, "type *", raw.replace("word", "*"))

for i, (raw, tag, expected) in enumerate([
    ("**one\ntwo**", 62, "one\ntwo"), ("***one\ntwo***", 62, "*one\ntwo*"),
    ("_one\ntwo_", 63, "one\ntwo"), ("~~one\ntwo~~", 144, "one\ntwo"),
    ("~one\ntwo~", 144, "one\ntwo"), ("> **one\n> two**", 62, "> one\n> two"),
    ("- **one\n  two**", 62, "- one\n  two"), ("*one\n\n two*", 63, "**one*\n\n *two**"),
]):
    edit(f"span{i}", raw, 0, len(raw), f"menu {tag}", expected)
edit("inside", "**one\ntwo**", 2, 9, "menu 62", "one\ntwo")

for i, nl in enumerate(["\n", "\r\n", "\r"]):
    for tag, mark in [(153, "- "), (155, "- [ ] "), (148, "## "), (156, "> "), (154, "1. ")]:
        raw = nl.join(["- first", "  continued", "- second", ""])
        first = {153:"", 156:"> - "}.get(tag, mark)
        expected = nl.join([first+"first", "   continued" if tag == 154 else "  continued",
                            ("2. " if tag == 154 else first)+"second", ""])
        edit(f"continue{i}-{tag}", raw, 0, len(raw), f"menu {tag}", expected)
        if tag != 154:
            raw = nl.join(["Alpha", "", "Beta", ""])
            edit(f"blank{i}-{tag}", raw, 0, len(raw), f"menu {tag}", nl.join([mark+"Alpha", "", mark+"Beta", ""]))
    for j, (raw, tag, end, expected) in enumerate([
        ("Title\n=====\n\nBody text\n",148,None,"## Title\n\n## Body text\n"),
        ("Title\n-----\nnext\n",149,5,"### Title\nnext\n"), ("Title\n=====",146,None,"Title"),
        ("Para\n\n---\n",65,4,"# Para\n\n---\n"), ("- item\n---\n",65,6,"# item\n---\n"),
    ]):
        raw = raw.replace("\n", nl)
        edit(f"title{i}-{j}", raw, 0, end or len(raw), f"menu {tag}", expected.replace("\n", nl))
    for tail, tag in [("# ",146), ("#",65), ("```"+nl+"```",66), ("---",157)]:
        raw = "Intro"+nl+tail
        a = 5+len(nl)
        edit(f"end{i}-{tag}", raw, a, len(raw) if tag == 66 else a, f"menu {tag}", raw+nl*2+"---" if tag == 157 else "Intro")
    raw = nl.join(["---","title: x","---","",'import X from "x";',"","```","- [ ] code","```","","Body"])
    for j, a in enumerate([0, raw.index("title"), raw.index("---",3), raw.index("import"), raw.index("code")]):
        cases.append((f"protected{i}-{j}-mdx", [raw], ["menu 51", f"writing-select {a} {a}",
            *[step for tag in [153,154,155,148,156,146,157,158,67,66] for step in (f"menu {tag}",source(raw))]]))
bullets = "- a\n  detail\n  - b\n  - c\n- d"
numbers = "1. a\n   detail\n   1. b\n   2. c\n2. d"
edit("numbers", bullets, 0, len(bullets), "menu 154", numbers)
edit("bullets", numbers, 0, len(numbers), "menu 153", bullets)
edit("nested-tasks", numbers, 0, len(numbers), "menu 155", bullets.replace("- ", "- [ ] "))
edit("first-item", bullets, 0, 3, "menu 154", "1. a\n   detail\n   - b\n   - c\n- d")
quote = "- a\n  > in quote\n  > - b\n- c\n\t- d"
edit("nested-quote", quote, 0, len(quote), "menu 154", "1. a\n   > in quote\n   > 1. b\n2. c\n     1. d")
locked = "- [ ] First\n\n| A | B |\n| --- | --- |\n| a | b |"
commands = [12, 54, 55, 57, *range(62, 70), 71, 72, 99, *range(130, 147), *range(148, 163), 166]
cases.append(("locked", [locked], ["menu 44", "menu 13", "private-paste replacement",
    *[step for tag in commands for step in (f"menu {tag}", "review 1", "in-read", source(locked))]]))
prove(cases)
