"""Resolve links, notes and prose again after in-memory edits and undo."""
from drive_cases import prove, source

def replace(text, old, new):
    start = text.index(old)
    return [f"source-drag {start} {start+len(old)}", "type "+new, source(text.replace(old,new))]


def missing(items):
    return ["menu 98", "choices "+items, "key 27 0"]


headings = "# Dock\n\n# Port\n\n[Second](#port-1) [Third](#port-2)"
live = "See[^n].\n\n## Port\n\n[Here](#port) [There](#ports)\n\n[^n]: Harbor."
end = live.index("Port")+4
refs = "[Port][link]\n\n![Photo][photo]\n\n[link]: old.md\n[photo]: old.png"
notes = "First[^a] repeated[^a] and second[^b].\n\n[^b]: Bravo\n\n[^a]: Alpha"
stats = "North **pier**"
def fresh(text,start,end):
    # This sample has only ASCII prose and bold markers. Recount from the
    # selected and edited bytes independently of the app's incremental totals.
    def count(raw):
        plain=raw.replace("**","")
        words=len(plain.split())
        return f"{words} word{'s' if words!=1 else ''} · {len(plain)} characters"
    return [f"read-select {start} {end}","reader-idle",
            f"info-has {count(text[start:end])} selected / {count(text)}"]

edited=stats.replace("North","South ferry")
prove([
    ("duplicates", [headings], [*missing("#port-1|#port-2"),"menu 51",
        *replace(headings,"Dock","Port"),"menu 187",*missing("#port-2"),*missing("#port-2"),
        "menu 51","menu 54",source(headings),"menu 187",*missing("#port-1|#port-2")]),
    ("live-heading", [live], ["menu 59", *missing("#ports"), f"writing-select {end} {end}",
        "type s", source(live.replace("Port", "Ports")), *missing("#port"),
        "note-target reference", "command-click", f"carets {live.rindex('[^n]')+5},{live.rindex('[^n]')+5}",
        "menu 54", source(live), *missing("#ports")]),
    ("references", [refs], [*missing("old.md|old.png"),"menu 51",
        *replace(refs,"old.md","new.md"),*replace(refs.replace("old.md","new.md"),"old.png","new.png"),
        "menu 187",*missing("new.md|new.png")]),
    ("footnotes", [notes], ["key 9 0","note-is Alpha","key 9 0","note-is Alpha",
        "key 9 0","note-is Bravo","key 27 0","menu 51",*replace(notes,"Alpha","Delta"),
        "menu 187","key 9 0","note-is Delta"]),
    ("selections", [stats], ["size 1000 640", "menu 51", *replace(stats,"North","South ferry"),
        "menu 187",*fresh(edited,0,11),*fresh(edited,6,11),
        "menu 51","menu 54","menu 187",*fresh(stats,0,5)]),
    ("narrow", [stats+"\n\n"+"Boat "*1100+"\n\n- [x] Ferry\n- [ ] Port"], ["size 420 320", "menu 186",
        "read-select 0 1","reader-idle","info-lacks 1 words ·","info-lacks · 1 characters selected","info-has 1 word · 1 character selected",
        "read-select 0 5","reader-idle","info-lacks 1 words ·","info-has 1 word · 5 characters selected"]),
    ("counts", [stats], ["size 800 600","to 750 585","reader-idle","info-has 2 words · 10 characters","menu 51",
        *replace(stats,"North","South ferry"),"menu 187","to 750 585","reader-idle","info-has 3 words · 16 characters",
        "menu 51","menu 54","menu 187","to 750 585","reader-idle","info-has 2 words · 10 characters"]),
])

keys = ["key 63233 1", "carets 5,5", "key 63232 1", "carets 0,0"]
prove([(f"edges{mode}", ["North"], [f"menu {mode}", "menu 33", "carets 5,5", "menu 32", "carets 0,0", *keys])
       for mode in (51, 59, 84)])
