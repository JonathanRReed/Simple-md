"""Follow the focus and hover sequence from read-interaction."""
from drive_cases import prove, source

raw="[Local](next.md) and [Remote](https://example.test/remote)"
prove([
    ("focus",[raw],["key 9 0","info-has next.md","at Remote","info-has https://example.test/remote",
        "to 20 400","info-has next.md","info-lacks https://example.test/remote","key 9 0",
        "info-has https://example.test/remote","key 9 2","info-has next.md","key 27 0","info-lacks next.md",source(raw)]),
    ("preview",[raw],["menu 84","preview-at Local","info-has next.md","to 10 410","info-lacks next.md",source(raw)]),
    ("live",[raw],["menu 59","writing-select 4 4","info-has next.md","writing-select 18 18","info-lacks next.md",source(raw)]),
    ("relative",["[Peer](./notes/peer.md#top)"],["at Peer","info-has notes/peer.md#top","info-lacks ./notes/peer.md"]),
    ("back",["# Origin\n\n[Visit](back-1.md#dock)\n\n"+"Waves.\n\n"*100+"# Dock","# Dock"],
        ["at Visit","click-back","tab-count 1","at Origin","off-page Dock"]),
])

# The tab may already be editing a different passage when the link arrives.
body="North\n\n"+"A crossing.\n\n"*60+"# Harbor\n\nSouth"
at=body.index("# Harbor")
for mode in (51,84,59):
    prove([("heading",[body,"[Visit](heading-0.md#harbor)"],[f"menu {mode}","open {1}",
           "at Visit","click","pane-id 1",f"carets {at},{at}",source(body)])])
