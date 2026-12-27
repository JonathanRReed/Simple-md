"""Drive the CodeMirror Vim insert commands, including its gi regression case."""
from drive_cases import prove, source

cases = []
for mode in (51, 59, 84):
    for i, (keys, expected) in enumerate([
        ("i", "  aXbc"), ("I", "  Xabc"), ("a", "  abXc"), ("A", "  abcX"),
        ("gI", "X  abc"), ("o", "  abc\nX"), ("O", "X\n  abc"),
    ]):
        cases.append((f"start{mode}-{i}", ["  abc"], [f"menu {mode}", "menu 167", "writing-select 3 3",
            "type "+keys, "vim-mode INSERT", "type X", "key 27 0", "vim-mode NORMAL", source(expected), "menu 167"]))
    cases.append((f"last{mode}", ["12\n  xxxx"], [f"menu {mode}", "menu 167", "writing-select 8 8",
        "type gIaa", "key 27 0", "type k", "carets 1,1", source("12\naa  xxxx"),
        "type gi", "vim-mode INSERT", "carets 5,5", "type Z", "key 27 0", "vim-mode NORMAL",
        source("12\naaZ  xxxx"), "menu 167"]))
prove(cases)
