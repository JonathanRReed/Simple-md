"""Compare ordinary Paste with explicit conversion on a private clipboard."""
from drive_cases import prove, source

cases = []
for mode in (51, 59, 84):
    start = [f"menu {mode}", "writing-select 0 4"]
    undo = ["menu 54", source("Keep"), "carets 0,4"]
    sheet = "private-paste A␉B␊1␉2"
    cases.append((f"cells{mode}", ["Keep"], [
        *start, sheet, "menu 12", source("A\tB\n1\t2"), *undo,
        sheet, "menu 162", source("A\tB\n1\t2"), *undo,
        sheet, "menu 72", source("| A | B |\n| --- | --- |\n| 1 | 2 |"), *undo]))
    cases.append((f"address{mode}", ["Keep"], [
        *start, "private-paste ␉https://example.test/path␊", "menu 12",
        source("[Keep](https://example.test/path)"), *undo,
        "private-paste ␉words here␊", "menu 12", source("\twords here\n"), *undo]))
    cases.append((f"prose{mode}", ["Keep"], [
        *start, "private-paste https://", "menu 12", source("https://"), *undo,
        "private-paste https://one.test/\u00a0more", "menu 12", source("https://one.test/\u00a0more"), *undo]))
prove(cases)
