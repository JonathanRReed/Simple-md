"""Tab commands follow the selected tab in the visible strip."""
from drive_cases import prove

notes = ["Coast", "Hill"]
for layout in (92, 193):
    right = ["open {1}", f"menu {layout}", "menu 93", "focused-reader {0}"]
    for tag in (184, 185):
        prove([("bulk", notes, [*right, f"menu {tag}", "split closed", "at Coast",
                                "menu 194", "choices bulk-0.md"])])
prove([("pinnedfirst", notes, ["open {1}", "menu 39", "menu 185",
                               "menu 194", "choices pinnedfirst-1.md"])])
