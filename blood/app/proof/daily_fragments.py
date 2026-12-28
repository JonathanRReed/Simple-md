"""Check the UTF-16 fragment boundary through the actual outline command."""
from drive_cases import prove

cases = []
for label in ["a"*8191, "𐐨"*4095+"a"]:
    cases.append((f"exact{len(cases)}", ["# "+label], ["menu 44", "review 1", "menu 34", "menu 183", "clipboard-is #"+label]))
    cases.append((f"over{len(cases)}", ["# "+label+"x"], ["menu 44", "review 1", "menu 34", "private-paste untouched",
                   "menu 183", "notice-is No heading link is available.", "clipboard-is untouched"]))
prove(cases)
