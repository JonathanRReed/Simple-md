"""Headless. Exercise two surfaces, contextual services and both split directions."""
from drive_cases import prove

prove([("notices", ["North"], ["reopen new-window","host-count 2",
    "last-notice 1 Ready","notice-is Ready","last-notice 0 Hidden","notice-is Ready"])])
prove([("options", ["Coast"], ["at Coast","context-options 0 1","read-select 0 5","context-options 1 1",
    "context-service 19","clipboard-is lookup Coast","context-service 310","clipboard-is share {0}",
    "menu 51","writing-select 0 5","source-at 2","context-options 1 1",
    "menu 3","to 80 80","context-options 0 0"])])
for tag in (92,193):
    prove([("peer",["First","Second","Third"],["open {1}","open {2}",f"menu {tag}",
        "menu 109","focused-reader {1}","menu 188","focused-reader {2}","menu 188","focused-reader {1}",
        "menu 101","at Third","at-right First","menu 188","focused-reader {2}",
        "menu 108","focused-reader {0}","menu 188","focused-reader {2}",
        "menu 188","focused-reader {0}"])])
for layout,move in [([],63234),(["menu 194"],63232)]:
    prove([("access",["First","Second","Third"],["menu 39","open {1}","open {2}",*layout,
        "menu 189",f"key {move} 0","key 127 0","source-bytes Third",
        *([] if layout else ["menu 194"]),"choices access-0.md|access-2.md","selected-control access-2.md",
        "menu 51","writing-select 0 0","type x","selected-control access-2.md, Edited","menu 54",
        "menu 108","selected-control access-0.md, Pinned"])])
