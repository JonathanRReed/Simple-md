"""Check the displayed heading path, rail targets and task progress."""
from drive_cases import prove, source

gap = "Water.\n\n"*60
note = "# North\n\n"+gap+"## East\n\n"+gap+"### South\n\n"+gap
tasks = "- [x] A\n- [ ] B\n- [ ] C\n"
prove([
    ("back", [note.replace("## East","## East\n\n[Cross](back-1.md)"), "# Pier"],
        ["size 900 640","rail-at 1","click","scroll -12","off-page North","at Cross","click","at Pier",
         "menu 30","off-page North","at Cross","off-page South"]),
    ("threshold", ["###### North\n\n"+gap], ["size 900 640", "menu 21", "menu 21", "reader-idle",
        "scroll -48", "info-lacks North", "scroll -1", "info-has North", "path-click", "outline-is 1", "menu 22"]),
    ("rail", [note], ["size 900 640", "rail-at 1", "hover-is H2 · East", "to 200 200", "hover-is",
                      "rail-at 1", "click", "at East", "scroll -120", "info-has North › East",
                      "rail-at 2", "click", "scroll -120", "info-has East › South", "path-click", "outline-is 1"]),
    ("focus", [note], ["size 900 640","key 9 0","hover-is H1 · North","to 300 320","hover-is H1 · North",
        "key 63233 0","hover-is H2 · East","key 63275 0","hover-is H3 · South","key 63232 0","hover-is H2 · East",
        "key 63273 0","hover-is H1 · North","at North","key 63233 0","key 13 0","at East","off-page North"]),
    ("hold", [note], ["size 900 640","rail-at 1","hover-is H2 · East","rail-hold","hover-is H2 · East",
        "key 27 0","to 200 200","hover-is"]),
    ("wheel", [note], ["size 900 640", "rail-at 1", "rail-wheel line", "rail-wheel page",
                       "rail-wheel precise", "rail-wheel control", source(note)]),
    ("movement", [note], ["size 900 640", "rail-threshold", "progress 54 65"]),
    ("scrub", [note], ["size 900 640", "rail-view start", "rail-drag 20 70", "progress 63 78",
                       "rail-view moved", "rail-cancel", "progress 40 56", "rail-control -2000", "progress 40 56", "rail-drag 70 0",
                       "progress 0 1", "to 10 300", "click", "progress 40 56", "scroll -400", "progress 47 65",
                       "rail-drag 10 100", "progress 95 101", source(note)]),
    ("long", ["# "+"😀"*91+"\n\n"+gap], ["rail-at 0", "hover-is H1 · "+"😀"*90+"…"]),
    ("progress", [tasks], ["menu 186", "info-has 1/3 tasks · 33%", "to 740 584"]),
    ("heading", [note], ["menu 34", "key 63275 0", "menu 183", "clipboard-is #south", source(note)]),
])
