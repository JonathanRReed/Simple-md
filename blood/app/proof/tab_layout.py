"""Exercise the tab sidebar and Zen with the same three open notes."""
from drive_cases import prove, source

notes = ["Lake", "North", "Pier"]
prove([
    ("list", notes, ["open {1}", "open {2}", "size 1000 640", "menu 194", "sidebar 180",
                     "key 63233 0", "key 13 0", source("Lake"), "sidebar 180",
                     "key 63232 0", "key 32 0", source("Pier"), "key 63273 0", "key 13 0", source("Lake"),
                     "key 63275 0", "key 13 0", source("Pier"), "resize-tabs 80", "sidebar 140",
                     "resize-tabs 900", "sidebar 420", "to 420 230", "click 2",
                     "sidebar 180", "menu 194", "sidebar 0", source("Pier")]),
    ("zen", notes, ["open {1}", "size 900 640", "zen-hint", "zen 1", "reveal 0",
                    "zen-edge 7 0", "zen-edge 6 1", "to 300 300", "zen-edge 633 0",
                    "zen-edge 634 1", "reader-idle",
                    "reveal 1", "to 300 300", "reveal 0", "menu 189", "reveal 1", "key 27 0",
                    "menu 36", "key 27 0", "zen 1", "key 27 0", "zen 0", source("North")]),
])
