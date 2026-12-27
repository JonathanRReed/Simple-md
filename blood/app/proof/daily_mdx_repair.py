"""A broken component locks rendered tasks but leaves the source editable."""
from drive_cases import prove, source

def exact(text):
    return source(text).replace("{","{{").replace("}","}}")

raw="- [ ] Actual\n\n<Card value={"
fixed=raw+"1} />"
repair=[f"writing-select {len(raw)} {len(raw)}", "type 1}} />", exact(fixed)]
prove([
    ("read-mdx", [raw], ["at Actual","drag Actual","menu 67",exact(raw),"in-read",
        "menu 51",*repair,"menu 50","at Actual","drag Actual","menu 67",exact(fixed.replace("[ ]","[x]"))]),
    ("live-mdx", [raw], ["menu 59",f"writing-select {len(raw)} {len(raw)}","drawn-block Line 3: Unclosed JSX tag","at-task 0","click",exact(raw),
        *repair,"no-block Unclosed JSX tag","at-task 0","click",exact(fixed.replace("[ ]","[x]"))]),
    ("split-mdx",[raw],["menu 84","drawn-block Line 3: Unclosed JSX tag",exact(raw),*repair,"no-block Unclosed JSX tag",
                         "at Actual",exact(fixed)]),
])
