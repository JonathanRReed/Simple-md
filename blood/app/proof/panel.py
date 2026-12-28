"""The editor must ignore editing commands while the palette owns the filter."""
from drive_cases import prove, source

cases = []
for mode in (51,59,84):
    for action in (57,12,62):
        cases.append((f"palette-{mode}-{action}", ["Keep"], [
            f"menu {mode}", "writing-select 0 4", "private-paste other",
            "menu 36", "type Bold", "choices Bold", f"menu {action}", source("Keep")]))
prove(cases)
