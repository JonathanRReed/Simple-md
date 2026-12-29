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
    prove([
        ("find", ["boat boat ship", "stop"], [*right, "menu 14", "type boat", "right-match 2 0",
            "menu 13", "private-paste ship", "menu 12", "find-query ship", "right-match 1 0",
            "menu 54", "right-match 2 0", "menu 13", "menu 57", "right-match 0 0"]),
    ])
    prove([
        ("paths", notes, [*right, "menu 5", "clipboard-is reveal {0}", "menu 117", "clipboard-is {0}",
                          "menu 93", "menu 5", "clipboard-is reveal {1}", "menu 117", "clipboard-is {1}"]),
    ])
    prove([
        ("palette", notes, [*right, "menu 36", "type Copy Code", "to 50 12", "click",
                            "focused-reader {0}", "picker-query", "menu 40", "clipboard-is # Coast"]),
    ])
    for tag in (50, 51, 59, 84, 70, 71):
        steps = [*right, f"menu {tag}", "source-bytes #␠Coast"]
        if tag in (50, 51, 59, 84):
            steps += ["writing-select 2 2", "type X", "source-bytes #␠XCoast", "menu 54",
                      "source-bytes #␠Coast", "menu 109", "source-bytes #␠Hill"]
        prove([(f"edit{tag}", notes, steps)])
    prove([("outline", notes, [*right, "menu 34", "outline-is 1", "source-bytes #␠Coast"])])

prefix = "This full line has enough words before the "
wide = ["open {1}", "size 1060 640", "menu 92", "move-split 20", "ratio 20", "at-right Harbor"]
prove([
    ("wide", [prefix + "Harbor to reach across.", "Hill"], [*wide, "click 2", "menu 10", "clipboard-is Harbor"]),
    ("link", [prefix + "[Harbor](link-1.md) to reach across.", "Hill"], [*wide, "hover-is link-1.md"]),
])
