"""Target short regressions around editing, navigation and review."""
from drive_cases import prove, source

gap = "Before.\n\n"*80
headings = "# Harbor\n\n"+gap+"## Eastgate\n\nLast"
front = "---\ntitle: North\n---\n\nHello"
para = "walking around the lake "*45
chapter = "# One\n\nBody.\n\n# Two\n\nSecond.\n\n# Three\n\nEnd."
cases = [
    ("fold-before-mdx", [chapter, "Peer"], ["menu 51", "writing-select 21 21", "menu 95",
         "fold-lines 5 8", "writing-select 0 0", "private-paste <New />␊␊", "menu 162",
         "open {1}", "menu 188", source("<New />\n\n"+chapter), "mdx-range 0 7",
         "fold-lines 7 10", "menu 54", source(chapter), "fold-lines 5 8",
         "writing-select 2 2", "type x", "fold-lines 5 8", "menu 54", source(chapter),
         "writing-select 17 17", "type x", "folded 0"]),
    ("range-mdx", ["# Title\n\n<Card />", "Peer"], ["menu 51", "key 63235 1", "type X", "mdx-range 10 18",
         "menu 95", "folded 1", "open {1}", "menu 188", "folded 1", "mdx-range 10 18", "menu 54", "mdx-range 9 17"]),
    ("jump", [headings], ["menu 36", "type Eastgate", "choices Eastgate", "key 13 0", "at Last",
                          "menu 51", "menu 36", "type Harbor", "key 13 0", "carets 0,0"]),
    ("locations", ["# 海\n\n[West](west.md)\n\n[East](east.md)"], ["menu 51", "menu 98", "link-state complete",
        "choices west.md|east.md", "key 63233 0", "key 13 0", "carets 24,24"]),
    ("location", ["# Start\n\n[Missing](nowhere.md)"], ["menu 51", "menu 98", "choices nowhere.md",
                  "key 13 0", "carets 9,9"]),
    ("live", [para], ["size 500 640", "menu 51", "menu 58", "menu 59", "live-wrapped",
                      "type x", "live-wrapped", "menu 54", source(para)]),
    ("first", ["- one"], ["menu 51", "key 9 0", source("- one")]),
    ("plain", ["one"], ["menu 51", "key 9 0", source("\tone"), "menu 54", source("one")]),
    ("front", [front], ["menu 51", "menu 95", "folded 1", "menu 96", "source-drag 0 3",
                         "type xx", "menu 95", "folded 0", "menu 54", "menu 95", "folded 1", source(front)]),
    ("vim-list", ["- one"], ["menu 51", "menu 167", "type A", "vim-mode INSERT", "key 13 0",
                            source("- one\n- "), "key 27 0", "vim-mode NORMAL"]),
    ("tasks", ["- [ ] One\n- [x] Two"], ["menu 51", "menu 13", "menu 67", source("- [x] One\n- [ ] Two"),
                                         "menu 54", source("- [ ] One\n- [x] Two")]),
    ("list-lock", ["| A |\n|---|\n| B |"], ["menu 44", "menu 59", "key 9 0", "review 1",
                                        "in-read", source("| A |\n|---|\n| B |")]),
    ("code", ["```\nword\n```"], ["menu 51", "writing-select 4 8", "menu 62", source("```\nword\n```")]),
]
prove(cases)
