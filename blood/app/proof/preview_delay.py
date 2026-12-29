"""Inspect the retained preview and its real deadline before and after a burst."""
from drive_cases import prove, source

raw = "Before\n\nSome **text** below."
prove([("delay"+suffix, [raw], ["menu 84", "preview-edit initial", "at XBefore", "at below",
    "preview-edit burst", "preview-edit measured", "at XXXBefore", "at below", source("XXX"+raw),
    "preview-edit burst", "menu 59", "at below", "menu 84", "at XXXXBefore", source("XXXX"+raw)])
    for suffix in ("","-mdx")])

# Shortening a long MDX page can remove the old top block while the
# previous frame is still displayed. The new index must already be valid.
long = "<Callout>\n\n" + "Coast.\n\n"*150 + "</Callout>"
prove([("shrink-mdx", [long], ["menu 84", f"writing-select {len(long)} {len(long)}", "linked down",
       f"writing-select 0 {len(long)}", "type North", source("North"), "at North",
       "menu 54", source(long)])])
