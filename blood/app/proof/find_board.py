"""Share Find across tabs and verify both UTF-16 boundaries on a private board."""
from drive_cases import prove, source

limit = "😀"*32768
gap = "Water.\n\n"*65
cases = [
    ("board", ["Harbor", "A Harbor", "North"], ["menu 13", "menu 17", "find-board Harbor",
         "open {1}", "menu 14", "find-query Harbor", "match 1 0", "key 27 0", "open {2}",
         "menu 13", "menu 14", "find-query North", "match 1 0", source("North")]),
    ("oversize", [limit, limit+"a"], ["menu 51", "menu 13", "menu 17", "find-board "+limit,
         "open {1}", "menu 51", "menu 13", "menu 17", "find-board "+limit]),
    ("away", ["X\n\n"+gap+"X\n\n"+gap], ["size 800 480", "scroll -720", "menu 14", "type X", "match 2 0"]),
    ("visible", ["X\n\n"+gap+"X"], ["size 800 480", "menu 33", "at X", "menu 14", "type X", "match 2 1"]),
]
for i, value in enumerate(["😀"*100, "😀"*100+"x", "North\nSouth"]):
    cases.append((f"seed{i}", ["Harbor", value], ["menu 13", "menu 17", "open {1}", "menu 13",
                  "menu 14", "find-query "+(value if i==0 else "Harbor")]))
prove(cases)
