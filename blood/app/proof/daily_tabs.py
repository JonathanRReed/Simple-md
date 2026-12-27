"""Compare pin order and active pane identity with the shared tab layout examples."""
from drive_cases import prove, source

notes = ["Alpha", "Beta", "Gamma", "Delta"]


def order(indices, active):
    names = "|".join(f"pins-{i}.md" for i in indices)
    return ["menu 194", "choices "+names, "menu 194", source(notes[active])]


prove([
    ("pins", notes, ["open {1}", "open {2}", "open {3}", "menu 110", "menu 39", "menu 109", "menu 39",
        *order([2,0,1,3], 0), "menu 106", *order([0,2,1,3], 0),
        "menu 111", "menu 106", *order([0,2,3,1], 3),
        "menu 109", "menu 39", "menu 106", *order([0,3,2,1], 2),
        "menu 108", "menu 39", *order([3,2,1,0], 0)]),
    ("pair", notes, ["open {1}", "size 900 620", "menu 92", "at Beta", "at-right Alpha",
        "menu 39", "at Beta", "at-right Alpha", "menu 39", "at Beta", "at-right Alpha"]),
])
