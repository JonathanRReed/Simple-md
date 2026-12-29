"""Use distinct notes so a command sent to the other reader fails visibly."""
from drive_cases import prove

for layout in (92, 193):
    right = ["open {1}", f"menu {layout}", "menu 93", "focused-reader {0}"]
    notes = ["# Coast", "# Hill"]
    prove([
        ("section", notes, [*right, "menu 40", "clipboard-is # Coast",
                            "menu 93", "menu 40", "clipboard-is # Hill"]),
    ])
    coast = "```\nCoast code\n```"
    prove([
        ("code", [coast, "```\nHill code\n```"], [*right, "menu 89", "clipboard-is Coast code",
                                               "menu 93", "menu 89", "clipboard-is Hill code"]),
        ("onecode", [coast, "Hill"], [*right, "menu 36", "type Copy Code", "choices Copy Code",
                                      "key 13 0", "clipboard-is Coast code"]),
    ])
    tables = ["| Port | Tide |\n|---|---|\n| Z | 2 |\n| A | 1 |",
              "| Name | Count |\n|---|---|\n| K | 3 |\n| J | 2 |"]
    prove([
        ("table", tables, [*right, "menu 86", "clipboard-lines Port\tTide␊Z\t2␊A\t1",
                           "menu 85", "choices Port|Tide", "key 13 0", "menu 86",
                           "clipboard-lines Port\tTide␊A\t1␊Z\t2", "menu 93", "menu 86",
                           "clipboard-lines Name\tCount␊K\t3␊J\t2"]),
    ])
