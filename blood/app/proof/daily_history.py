"""Switch away and back before undoing. Check byte format as well as content."""
from drive_cases import prove
from writing_parity import state

raw = "\ufeffone\r\ntwo\rthree\n"
start = state("\ufeff«»"+raw[1:])[2]
changed = state("\ufeffx«»"+raw[1:])[2]
chunk = "x"*25000
end = 7+80*len(chunk)
prove([
    ("mixed", [raw, "Peer"], ["menu 51", "writing-select 0 0", start, "type x", changed,
                              "open {1}", "menu 188", changed, "menu 54", start, "menu 55", changed]),
    ("large", ["\ufeffstart\r\n", "Peer"], ["menu 51", "writing-select 7 7", "private-paste "+chunk,
        *["menu 162"]*80, f"carets {end},{end}", "open {1}", "menu 188",
        "menu 54", f"carets {end-25000},{end-25000}", "menu 54", f"carets {end-50000},{end-50000}",
        "menu 55", f"carets {end-25000},{end-25000}"]),
])
