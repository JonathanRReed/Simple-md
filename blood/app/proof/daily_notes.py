"""Select footnote text, including styles, and check the UTF-16 popup limits."""
from drive_cases import prove, source

short = "See[^n].\n\n[^n]: The **north**   pier.\n\nEnd"
cases = [("pick", [short], ["key 9 0", "note-exact The north pier.", "select-note", "menu 10",
                           "clipboard-is The north pier.", "key 27 0", "note-is closed", source(short)])]
for i, (text, expected) in enumerate([
    ("Math $x$ once.", "Math $x$ once."),
    ("a"*360,"a"*360), ("a"*361,"a"*359+"…"), ("😀"*180,"😀"*180),
    ("😀"*181,"😀"*179+"…"), ("a"*358+" and more","a"*358+"…"),
    ("Word "*95, "Word "*71+"Word…"),
]):
    body = "Read[^x].\n\n[^x]: "+text+"\n\nEnd"
    cases.append((f"note{i}",[body],["key 9 0","note-exact "+expected,"key 27 0","note-is closed",source(body)]))
prove(cases)
