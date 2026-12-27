"""Cross the paste-context labels with all 16 destinations in Live."""
from drive_cases import prove, source

urls = ["https://example.test/"+path for path in [
    "releases/a(b", "a)b", "a(b(c)", "a)b(c", "<tag>", "a(b<c>", r"path\file", r"a\)b",
    "?q=1&copy;2&amp;3", "?a=[x]&b={{y}}", "a\"b'c", "a*b_c~d`e", "#frag(ment", "a\\", "(((",
]] + ["https://en.wikipedia.org/wiki/Foo_(bar)"]
cases = []
for i, label in enumerate(["Build notes", "a]b", "a[b", "[x]", "]][[", "ends with \\", r"kept \] escape",
                           "x*y_z", "a `]` b", "a ``[`` b ] c", "two\nlines", "[[nested] open"]):
    raw = "Intro\n\nBefore "+label+" after.\n\nEnd"
    shown = label.replace("\n", " ").replace(r"\]", "]").replace(" ", "␠")
    steps = ["menu 59"]
    for url in urls:
        steps += [f"writing-select 14 {14+len(label)}", "private-paste "+url, "menu 12"]
        if "`" in label:
            steps.append(source(raw.replace(label, url)))
        else:
            steps += ["writing-select 0 0", f"live-link {url} {shown}"]
        steps += ["menu 54", source(raw)]
    cases.append((f"label{i}", [raw], steps))
prove(cases)
