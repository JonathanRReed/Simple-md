"""Fail the whole search when preparing the rendered document exceeds the budget."""
from drive_cases import prove

line = "On the river. "*70+"\n\n"
body = "Harbor\n\n"+line*2000
prove([("limit", [body], ["menu 14", "menu 87", "type Harbor", "find-error File too large",
                           "match 0 0", "menu 87", "match 1 0", "at Harbor"])])
