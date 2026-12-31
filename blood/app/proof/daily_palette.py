"""Use the real palette to check ordering, applicability and Mac shortcut labels."""
from drive_cases import prove, source


def query(name, *expected):
    return ["menu 36", "type "+name, "choices"+(" "+"|".join(expected) if expected else ""), "key 27 0"]


body = "| One | Two |\n| --- | --- |\n| A | B |\n\nParagraph."
cases = [
    ("tabs",["First","Second","Third"],["open {1}", "open {2}", "menu 36", "key 13 0", source("First")]),
    ("read",["Text"],[*query("Bold"), *query("Select All"), *query("Format Table"), *query("Delete Column"),
        "menu 36", "type Outline", "choices Outline", "hints ⌥⇧⌘O", "key 27 0",
        "menu 39", *query("Unpin Tab","Unpin Tab"), "menu 39", "menu 44", *query("Unlock Tab","Unlock Tab")]),
]
for mode in [51,59,84]:
    cases.append((f"edit{mode}",[body],[f"menu {mode}", f"writing-select {len(body)} {len(body)}",
        *query("Format Table"), *query("Delete Column"), *query("Insert Table","Insert Table"),
        "menu 36", "type Bold", "choices Bold", "hints ⌘B", "key 27 0",
        "writing-select 2 2", *query("Format Table","Format Table"), *query("Delete Column","Delete Column"),
        f"writing-select 2 {len(body)}", *query("Delete Column","Delete Column"),
        *query("Select All",*([] if mode==59 else ["Select All Occurrences"])), source(body)]))
    long_row = body.replace("| A | B |","| "+"a"*12500+" | B |")
    at = long_row.index(" | B |") - 1
    cases.append((f"longrow{mode}",[long_row],[f"menu {mode}",f"writing-select {at} {at}",
        *query("Delete Column","Delete Column")]))
for tag, title, query, expected in [(36, "Search commands, files and headings", "Bold", "Bold"),
                                    (35, "Open Quickly", "focus35", "focus35-0.md")]:
    cases.append((f"focus{tag}", ["Keep"], ["menu 51", "writing-select 0 4", f"first-picker {tag} {title}",
        "key 9 0", "type "+query, "choices "+expected, "menu 13", "key 9 2", "type "+query,
        "choices "+expected, "key 27 0", "carets 0,4", source("Keep"),
        "type Z", source("Z"), "menu 54", source("Keep")]))
prove(cases)
