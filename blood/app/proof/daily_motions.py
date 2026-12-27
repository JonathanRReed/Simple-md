"""Check motion destinations in bytes on the same source in all writing modes."""
from drive_cases import prove, source

cases = []
for mode in (51, 59, 84):
    for name, body, commands in [
        ("words", "one-two  three four", [("w",3), ("e",6), ("b",4), ("ge",3), ("gE",0),
            ("E",6), ("W",9), ("B",0), ("2W",15), ("2ge",6), ("2w",15), ("2gE",6)]),
        ("sentences", "One.  Two? Three!\r\nFour.\r\n\r\nFive.",
            [(")",6), ("2)",19), ("(",11), (")",19), (")",26), (")",28), ("(",26), ("2(",11)]),
        ("paragraphs", "Red\nBlue\n\n\nGreen\n\nGold", [("}",9), ("}",17), ("{",10), ("{",0), ("2}",17)]),
    ]:
        actions = [f"menu {mode}", "menu 167", "writing-select 0 0"]
        for keys, target in commands:
            actions.extend(["type "+keys.replace("{","{{").replace("}","}}"), f"carets {target},{target}"])
        cases.append((f"{name}{mode}", [body], actions+[source(body), "menu 167"]))
prove(cases)
