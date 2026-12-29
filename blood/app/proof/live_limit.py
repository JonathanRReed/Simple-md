"""Live keeps rendering when edits cross the old UTF-16 boundary in either direction."""
from drive_cases import prove, source

prefix = "North **shore**.\n\nFollow the **river**.\n\n" + "Walk along the shore. "*18 + "\n\n"
text = prefix + ("a sentence.\n\n"*20000)[:249998-len(prefix)] + "🌊"
assert len(text.encode("utf-16-le"))//2 == 250000
malformed = "North\n\n<Card value={"
cases = []
rendered = ["live-rendered", "live-wrapped", "drawn-block Follow the river.", "no-block Follow the **river**."]
for suffix in ("", "-mdx"):
    cases.append(("cross"+suffix, [text], ["size 520 700", "menu 59", *rendered,
        "type x", *rendered, "carets 1,1", source("x"+text),
        "menu 54", *rendered, source(text), "menu 55", *rendered,
        "menu 51", "menu 59", *rendered, "menu 54", *rendered, source(text)]))
    cases.append(("large"+suffix, ["z"+text], ["size 520 700", "menu 59", *rendered,
        "type x", *rendered, source("xz"+text), "writing-select 0 2", "key 127 0",
        *rendered, source(text)]))
for command in (62,65):
    cases.append((f"syntax{command}-mdx", [malformed], ["menu 59", "writing-select 0 5",
        f"menu {command}", "notice-is Couldn’t check the MDX for this edit.", source(malformed).replace("{","{{"),
        "writing-select 20 20", "type 1}} />", "writing-select 0 5", "menu 62",
        source("**North**\n\n<Card value={{1}} />")]))
prove(cases)
