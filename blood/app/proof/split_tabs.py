"""Tab commands follow the selected tab in the visible strip."""
from drive_cases import prove

notes = ["Coast", "Hill"]
for layout in (92, 193):
    right = ["open {1}", f"menu {layout}", "menu 93", "focused-reader {0}"]
    prove([("across", ["[Harbor](across-1.md)", "Harbor"], [*right, "at-right Harbor", "click",
            "tab-count 2", "focused-reader {1}", "menu 117", "clipboard-is {1}"])])
    for tag in (184, 185):
        prove([("bulk", notes, [*right, f"menu {tag}", "split closed", "at Coast",
                                "menu 194", "choices bulk-0.md"])])
prove([("pinnedfirst", notes, ["open {1}", "menu 39", "menu 185",
                               "menu 194", "choices pinnedfirst-1.md"])])
for layout in (92, 193):
    prove([("pin", notes, ["open {1}", f"menu {layout}", "menu 93", "menu 39", "notice-is Tab pinned",
                           "menu 108", "focused-reader {0}", "menu 36", "type Unpin Tab", "choices Unpin Tab",
                           "key 27 0", "menu 192", "split closed", "at Hill", "menu 194", "choices pin-1.md"])])
    prove([("detach", notes, ["open {1}", f"menu {layout}", "menu 93", "menu 104", "host-count 2",
                              "source-bytes Coast"])])
    prove([("replace", ["Spare", "boat boat", "Hill"], ["open {1}", "open {2}", f"menu {layout}",
            "menu 93", "menu 14", "type boat", "right-match 2 0", "menu 101", "at-right Spare",
            "focused-reader {2}", "find-focus 0", "menu 14", "find-query boat", "match 0 0"])])
    prove([("third", ["Spare", "Coast", "Hill"], ["open {1}", "open {2}", f"menu {layout}", "menu 93",
            "menu 185", "focused-reader {1}", "at Spare", "at-right Coast", "menu 117", "clipboard-is {1}"])])
    prove([("last", ["Coast", "Hill", "Spare"], ["open {1}", f"menu {layout}", "menu 93",
            "open {2}", "menu 188", "focused-reader {0}", "menu 188", "source-bytes Spare"])])
