"""Resolve links, notes and prose again after in-memory edits and undo."""
from drive_cases import prove, source

def replace(text, old, new):
    start = text.index(old)
    return [f"source-drag {start} {start+len(old)}", "type "+new, source(text.replace(old,new))]


def missing(items):
    return ["menu 98", "choices "+items, "key 27 0"]


headings = "# Dock\n\n# Port\n\n[Second](#port-1) [Third](#port-2)"
refs = "[Port][link]\n\n![Photo][photo]\n\n[link]: old.md\n[photo]: old.png"
notes = "First[^a] repeated[^a] and second[^b].\n\n[^b]: Bravo\n\n[^a]: Alpha"
stats = "North **pier**"
prove([
    ("duplicates", [headings], [*missing("#port-1|#port-2"),"menu 51",
        *replace(headings,"Dock","Port"),"menu 187",*missing("#port-2"),*missing("#port-2"),
        "menu 51","menu 54",source(headings),"menu 187",*missing("#port-1|#port-2")]),
    ("references", [refs], [*missing("old.md|old.png"),"menu 51",
        *replace(refs,"old.md","new.md"),*replace(refs.replace("old.md","new.md"),"old.png","new.png"),
        "menu 187",*missing("new.md|new.png")]),
    ("footnotes", [notes], ["key 9 0","note-is Alpha","key 9 0","note-is Alpha",
        "key 9 0","note-is Bravo","key 27 0","menu 51",*replace(notes,"Alpha","Delta"),
        "menu 187","key 9 0","note-is Delta"]),
    ("counts", [stats], ["size 800 600","to 750 585","reader-idle","info-has 2 words · 10 characters","menu 51",
        *replace(stats,"North","South ferry"),"menu 187","to 750 585","reader-idle","info-has 3 words · 16 characters",
        "menu 51","menu 54","menu 187","to 750 585","reader-idle","info-has 2 words · 10 characters"]),
])
