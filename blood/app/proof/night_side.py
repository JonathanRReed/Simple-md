"""Click a same-document preview link, revisit it, and recover a failed paint."""
from drive_cases import prove, source

raw="# Start\n\n[Next](#pier)\n\n"+"The ferry waits.\n\n"*60+"## Pier\n\nJetty\n\n"+"Walk.\n\n"*50
prove([
    ("anchor",[raw],["size 850 510","menu 84","preview-at Next","command-click","at Jetty","linked",
        "menu 30","at Start","off-page Jetty","menu 31","at Jetty","linked","menu 59","menu 84","linked",source(raw)]),
    ("failure",["North"],["menu 84","missing-shape on","info-has Could not draw the preview.",
        "writing-select 5 5","type east",source("Northeast"),"missing-shape off","info-lacks Could not draw the preview.",
        "at Northeast","menu 54",source("North")]),
])
