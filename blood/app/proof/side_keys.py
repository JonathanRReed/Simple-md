"""Exercise the preview divider without sending any input to a public window."""
from drive_cases import prove, source

text = "Before\n\n"+"A paragraph.\n\n"*1000
refresh = ["menu 84", "type New", "at NewBefore", "menu 54", "at Before", source("Before")]
# Use several blocks. A one-block note also drew immediately in the delayed build.
multi = "Before\n\nSome **text** below."
frames = ["menu 84", "first-preview XBefore", "drawn-block Some text below.",
          "first-preview XXBefore", "first-preview XXXBefore", "at XXXBefore", "at below",
          source("XXX"+multi), "first-preview XXXXBefore", "menu 59", "at below", "menu 84",
          "at XXXXBefore", source("XXXX"+multi)]
long = "<Callout>\n\n" + "Coast.\n\n"*150 + "</Callout>"
prove([
    ("frames", [multi], frames),
    ("frames-mdx", [multi], frames),
    ("shrink-mdx", [long], ["menu 84", f"writing-select {len(long)} {len(long)}", "linked down",
        f"writing-select 0 {len(long)}", "type North", source("North"), "at North",
        "menu 54", source(long)]),
    ("first", ["Before"], ["menu 84","first-preview XBefore","menu 54",source("Before")]),
    ("first-mdx", ["Before"], ["menu 84","first-preview XBefore","menu 54",source("Before")]),
    ("preview", ["Before"], refresh),
    ("preview-mdx", ["Before"], refresh),
    ("keys", [text], ["size 900 640", "menu 84", "to 450 300", "click", "divider 50",
                      "key 63234 0", "divider 46", "key 63235 0", "divider 50",
                      "drag-divider 95", "divider 80", "key 63235 0", "divider 80",
                      "drag-divider 5", "divider 20", "key 63234 0", "divider 20",
                      "key 63273 0", "divider 50", "key 27 0", "key 63235 0",
                      "carets 1,1", "divider 50", source(text)]),
    ("reset", [text], ["size 900 640", "menu 84", "drag-divider 33", "divider 33",
                       "to 297 300", "click 2", "divider 50", source(text)]),
    ("travel", [text], ["size 900 640", "menu 84", "to 805 310",
                        "scroll -12000", "linked down", "scroll -9500", "linked down",
                        "to 100 310", "scroll 500", "linked up", "scroll -800", "linked down", source(text)]),
])
