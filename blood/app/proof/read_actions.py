"""Read the in-flight Find label and follow native tab orders through the desk."""
import os
from drive_cases import prove, source

# More than two regex slices even on a fast machine, with one final match.
text = "The ferry leaves at noon.\n\n"*4200 + "Dock 9"
# The Windows matcher supports a wildcard and anchors, but no character classes.
pattern = "^Dock .$" if os.name=="nt" or os.getenv("SIMPLEMD_WINE_CLI") else "Dock [0-9]"
prove([("pending", [text], ["menu 14", "menu 87", f"pending-pattern {pattern}",
                             "match 1 0", "info-has 1 of 1", "info-lacks Searching…"])])

prove([
    ("reveal", ["North", "South"], ["open {1}", source("South"), "tab-action 0 5",
                                    "clipboard-is reveal {0}", source("North")]),
    ("detach", ["North", "East", "South"], ["open {1}", "open {2}", "host-count 1",
        source("South"), "tab-action 1 104", "host-count 2", source("East"),
        "menu 105", "host-count 1", "tab-count 3", source("East")]),
    ("right", ["North", "East", "South"], ["open {1}", "open {2}", "tab-action 1 185",
        "tab-count 2", source("East"), "menu 108", source("North")]),
    ("others", ["North", "East", "South"], ["open {1}", "open {2}", "tab-action 1 184",
        "tab-count 1", source("East")]),
])
