"""Exercise the two reader panes and the Read command palette."""
from drive_cases import prove, source

left = "# Home\n\n"+"Harbor road.\n\n"*60
right = "# Across\n\n"+"Ferry pier.\n\n"*60
task = "- [ ] Walk"
prove([
    ("reader", [right, left], ["open {1}", "size 900 640", "menu 92", "split 0 0", "at Home",
                              "at-right Across", "to 450 300", "click", "key 63234 0", "ratio 46",
                              "key 63235 0", "ratio 50", "key 63235 0", "ratio 54",
                              "key 63273 0", "ratio 50", "move-split 10", "ratio 20",
                              "move-split 90", "ratio 80", "to 720 300", "click 2", "ratio 50",
                              "menu 93", "menu 33", "split 0 1", "menu 93", "menu 33",
                              "split 1 1", "menu 92", "split closed", source(left)]),
    ("stack", [right, left], ["open {1}", "size 900 640", "menu 92", "move-split 64", "ratio 64",
                             "menu 193", "stack 50", "move-stack 50", "stack 50", "at Home", "at-right Across", "click",
                             "menu 33", "split 0 1", "move-stack 32", "stack 32", "key 63233 0",
                             "stack 36", "menu 92", "ratio 64", "menu 193", "stack 36",
                             "menu 193", "split closed", source(left)]),
    ("tasks", [task], ["at Walk", "drag Walk", "menu 36", "type Toggle Task", "choices Toggle Task",
                       "key 13 0", source("- [x] Walk"), "menu 36", "type Bold", "choices"]),
])
