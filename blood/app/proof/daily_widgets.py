"""Check the caret after an empty link and the cells of a quoted table in Live."""
from drive_cases import prove, source

raw = "Intro\n\nSee [](url) here.\n\nEnd"
table = "> | A | B |\n> | --- | --- |\n> | one | two |\n\nEnd"
prove([
    ("leave", [raw], ["menu 59", "writing-select 14 17", "writing-select 0 0", "carets 0,0",
                      "at url", "type x", source("x"+raw), "menu 54", source(raw)]),
    ("quoted", [table], ["menu 59", f"writing-select {len(table)} {len(table)}", "no-block >", "at one",
                         "at two", "click", f"carets {table.index('two')+1},{table.index('two')+1}", source(table)]),
])
