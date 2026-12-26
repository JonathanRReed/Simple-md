# Problems met in Blood 0.0.23

Local notes. Nothing here has been reported. Each entry: what happens, the smallest example, what we do instead.

## Reader gaps in 0.0.23

These are package limits. The page spike did not find a compiler or Metal crash.

* `md.to_html_with("# A", md.Options.gfm())` gives `<h1>A</h1>`. GitHub needs a slug and collision handling. Supply that per document.
* In the same call, `"X[^1]\n\n[^1]: a note"` leaves both markers in paragraphs. `"> [!NOTE]\n> X"` keeps the marker inside an ordinary quote. `r"$x$"` stays literal. The spike recognizes one sample form of each outside the parser. A complete reader needs extensions before inline parsing, including a definition index and delimiter handling.
* `"<kbd>X</kbd>"` becomes escaped text with safe defaults. Passing arbitrary raw HTML through would also relax URL checks. The native app needs a sanitizer, allowed element layout and resource policy.
* `mermaid.parse("classDiagram\nclass A")` has no class diagram implementation. Keep source visible for unsupported types. `syntax.lang_from_name("go")` chooses plain text. See the inventories in `spikes/page/RESULT.md`.
