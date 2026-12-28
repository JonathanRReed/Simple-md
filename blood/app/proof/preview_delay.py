"""Inspect the retained preview and its real deadline before and after a burst."""
from drive_cases import prove, source

raw = "Before\n\nSome **text** below."
prove([("delay"+suffix, [raw], ["menu 84", "preview-edit initial", "at XBefore", "at below",
    "preview-edit burst", "preview-edit measured", "at XXXBefore", "at below", source("XXX"+raw),
    "preview-edit burst", "menu 59", "at below", "menu 84", "at XXXXBefore", source("XXXX"+raw)])
    for suffix in ("","-mdx")])
