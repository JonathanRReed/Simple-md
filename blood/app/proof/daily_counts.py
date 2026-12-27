"""The limit is in UTF-16 units. Use one astral character at the boundary."""
from drive_cases import prove

tasks = "- [x] A\n- [x] B\n- [ ] C\n\n"
line = "The road is clear. "*5+"\n\n"
n, extra = divmod(2_000_000-len(tasks)-2, len(line))
exact = tasks+line*n+"x"*extra+"😀"
start = ["size 800 600", "menu 186", "reader-idle"]
prove([
    ("none", ["Only words"], [*start, "info-has 2 words", "info-lacks tasks"]),
    ("round", [tasks], [*start, "info-has 2/3 tasks · 67%", "menu 51", "info-has 2/3 tasks · 67%"]),
    ("exact", [exact], [*start, "menu 51", "reader-idle", "info-has 2/3 tasks · 67%"]),
    ("large", [exact+"x"], [*start, "info-has Large file (counts off)", "info-has 2/3 tasks · 67%",
        "menu 51", "reader-idle", "info-has Large file (counts off)", "info-lacks tasks",
        "to 730 584", "info-has Counts stop above 2,000,000", "to 300 300", "info-lacks Counts stop"]),
])
