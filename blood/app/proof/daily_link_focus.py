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
])
