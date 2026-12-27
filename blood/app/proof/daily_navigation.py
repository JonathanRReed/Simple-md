"""Search closed files and headings, then use Find and Copy Code after navigation."""
from drive_cases import prove, source

gap = "Across the lake.\n\n"*60
note = "# Westquay North\n\n"+gap+"## Westquay South\n\nLast"
link = "[Cross](history-1.md)"
code = "# Harbor\n\n```txt\nneedle\n```\n\nneedle"
cases = [
    ("section", ["# North\n\n**Water**\n\n## East\n\n```\n# Literal\n```\n\n# South"], [
        "menu 40", "clipboard-lines # North␊␊**Water**␊␊## East␊␊```␊# Literal␊```",
        "deny-copy", "menu 40", "notice-is Could not write to the clipboard."]),
    ("absent", ["No heading"], ["menu 40", "notice-is No Markdown section at this position.", "clipboard-is"]),
    ("path", ["First", "[Next](path-3.md)", "Third", "Second"], ["open {1}", "open {2}",
        "menu 109", "pane-id 2", "at Next", "click", "pane-id 2", source("Second"), "menu 102", source("Third"),
        "menu 108", source("First"), "menu 109", source("Second"), "menu 30",
        source("[Next](path-3.md)"), "menu 31", source("Second")]),
    ("pins", ["First", "Second"], ["open {1}", "menu 39", "menu 194",
        "choices pins-1.md|pins-0.md", "hints Pinned|session-proof", "menu 194",
        "menu 109", source("First"), "menu 36", "type Close Pinned Tab", "choices",
        "key 27 0", "menu 108", source("Second"), "menu 36", "type Close Pinned Tab",
        "choices Close Pinned Tab", "key 27 0", "menu 36", "type Unpin Tab",
        "choices Unpin Tab", "key 13 0", "menu 108", source("First")]),
    ("labels", ["> ## **Bold** and `x` [link](./path) ###\n\n- # **Nested** heading\n\n> Another\n> heading\n> ---"],
        ["menu 51", "menu 34", "outline-labels Bold and x link|Nested heading|Another heading"]),
    ("blank", ["```\nline\n\n```"], ["menu 89", "clipboard-lines line␊", "code-confirmed 1",
        "deny-copy", "menu 89", "notice-is Could not write to the clipboard.", "code-confirmed 0"]),
    ("recent", ["Closed", note], ["open {1}", "menu 102", source("Closed"), "menu 101",
        source(note), "menu 36", "type session-proof/recent-0", "choices recent-0.md",
        "key 13 0", source("Closed")]),
    ("history", [link, code], ["at Cross", "hover-is history-1.md", "click", source(code),
        "menu 14", "type needle", "match 2 0", "menu 15", "match 2 1", "key 27 0",
        "menu 30", source(link), "menu 31", source(code), "menu 89", "clipboard-is needle", "code-confirmed 1"]),
    ("escape", ["Lake"], ["menu 51", "writing-select 0 4", "menu 36", "type Outline",
        "choices Outline", "hints ⌥⇧⌘O", "key 27 0", "type Bay", source("Bay")]),
]
for name, down, up in [("arrows", "63233 0", "63232 0"), ("control", "110 8", "112 8")]:
    picker = ["menu 36", "type Westquay", "choices Westquay North|Westquay South", "hints Heading|Heading"]
    cases.append((name, [note], [*picker, "key "+down, "key 13 0", "at Last", "menu 51",
        *picker, "key 63275 0", "key "+up, "key 13 0", "carets 0,0", source(note)]))
prove(cases)
