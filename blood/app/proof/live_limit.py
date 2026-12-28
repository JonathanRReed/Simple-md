"""Cross the UTF-16 cutoff with a non-BMP edit. Inspect submitted rows on each side."""
from drive_cases import prove, source

large = "Live Preview is off because this file is large."
prefix = "North **shore**.\n\n" + "Walk along the shore. "*18 + "\n\n"
text = prefix + ("a sentence.\n\n"*20000)[:249998-len(prefix)] + "🌊"
assert len(text.encode("utf-16-le"))//2 == 250000
malformed = "North\n\n<Card value={"
cases = []
for suffix in ("", "-mdx"):
    cases.append(("limit"+suffix, [text], ["size 520 700", "menu 59", "live-rendered", "type x",
        "live-plain", "notice-is "+large, "carets 1,1", "menu 54", "live-rendered", source(text),
        "menu 55", "live-plain", "menu 51", "menu 59", "live-plain", "menu 54", "live-rendered"]))
    cases.append(("restore"+suffix, ["z"+text], ["size 520 700", "menu 59", "live-plain",
        "notice-is "+large, "writing-select 0 1", "key 127 0", "live-rendered", source(text)]))
for command in (62,65):
    cases.append((f"syntax{command}-mdx", [malformed], ["menu 59", "writing-select 0 5",
        f"menu {command}", "notice-is Couldn’t check the MDX for this edit.", source(malformed).replace("{","{{"),
        "writing-select 20 20", "type 1}} />", "writing-select 0 5", "menu 62",
        source("**North**\n\n<Card value={{1}} />")]))
prove(cases)
