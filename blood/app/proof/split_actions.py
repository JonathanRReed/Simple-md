"""Use distinct notes so a command sent to the other reader fails visibly."""
from drive_cases import prove

for layout in (92, 193):
    right = ["open {1}", f"menu {layout}", "menu 93", "focused-reader {0}"]
    notes = ["# Coast", "# Hill"]
    prove([
        ("section", notes, [*right, "menu 40", "clipboard-is # Coast",
                            "menu 93", "menu 40", "clipboard-is # Hill"]),
    ])
