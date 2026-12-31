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

# Follow a link in the rendered table, change its definition and follow it again.
# Moving between the last cells must respect both the quote and the review lock.
cases = []
for i, nl in enumerate(("\n", "\r\n", "\r")):
    raw = nl.join(["> | Place | Time |", "> | --- | --- |", "> | [Pier][map] | Noon |",
                   "", '[map]: https://example.test/east', '  "Harbor"', "", "End"])
    at = raw.index("east")

    def follow(where):
        return [f"writing-select {len(raw)} {len(raw)}", "reader-idle", "at Pier",
                "command-click", "clipboard-is open https://example.test/"+where]

    cases.append((f"map{i}", [raw], [
        "menu 44", "review 1", "menu 59", "key 9 0", "key 9 2", "review 1", "in-read", source(raw),
        "menu 44", "review 0", "menu 59", *follow("east"), f"writing-select {at} {at+4}", "type west",
        *follow("west"), source(raw.replace("east", "west")), "menu 54", *follow("east"),
        "at Noon", "click", "key 9 0", source(raw.replace("Noon |", "Noon |"+nl+"> |  |  |")),
        "menu 54", source(raw)]))
prove(cases)

# A palette switch rebuilds the cell boxes from the retained table.
base = "# Port\n\n| Alpha | Beta |\n| --- | --- |\n|  | Yes |\n\nEnd"
edited = base.replace("Port", "Poxyzrt")
at = edited.index("|  |")+3
cases = []
for fresh in (False, True):
    steps = ["size 560 640", "menu 24", "menu 59", "writing-select 4 4"]
    if not fresh:
        steps.append("type xyz")
    cases.append((f"cell-{fresh}", [edited if fresh else base], [*steps, "menu 25", source(edited),
        "reader-idle", "to 62 155", "click", f"carets {at},{at}", "type X", source(edited[:at]+"X"+edited[at:])]))

table = "# Port\n\n| Heading |\n|---|\n"+"| Apple |\n"*30
for name, edits in [("edited", ["type x"]), ("undo", ["type x", "menu 54"]),
                    ("redo", ["type x", "menu 54", "menu 55"])]:
    expected = table if name=="undo" else table.replace("Port", "Poxrt")
    cases.append(("pin-"+name, [table], ["size 560 400", "menu 59", "writing-select 4 4",
        *edits, source(expected), "reader-idle", "scroll -300", "reader-idle",
        "off-page Port", "off-page Poxrt", "at Apple", "at Heading"]))
prove(cases)
