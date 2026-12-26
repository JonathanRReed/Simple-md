# One Markdown page in Blood 0.0.23

**Use Blood for the native reader prototype. It can draw this page convincingly. It cannot replace the existing renderer across the library yet.** The largest risk is preserving the old app's interpretation of real documents. A page can look right while silently losing a raw HTML section, diagram or footnote.

In [light](pictures/light.png) and [dark](pictures/dark.png), Chromium is on the left and Blood is on the right. I inspected both after changing the table sizing, code controls, alert, checkboxes, diagram metrics, link underlines and image clipping.

| Part | Verdict for this reader | What remains |
| --- | --- | --- |
| Text | Good enough for this page | The same mixed paragraph wraps at the same word. Budget 2 to 4 weeks for shaped runs, nested styles, robust breaks, selection and link routing. |
| Tables | Fixable by us, 1 to 2 weeks | The visible cells wrap and align. Both start with the serial number column offscreen. Blood still needs horizontal scrolling, full cell layout and controls. |
| Code | Fixable by us, 2 to 4 days for the sample | Keep the panel and theme. Match token roles, wire Copy and Wrap, and add grammar support separately. Full Shiki coverage would be much larger. |
| Math | Fixable by us, 2 to 4 weeks for common equations | The fraction, sum, matrix and radical are readable. Use actual font metrics, glyph variants and baseline placement. Broader KaTeX compatibility needs separate qualification. |
| Diagrams | Blood can't yet cover the old catalog | Both examples draw, with differences below. The missing 29 families require new implementations or a different native library. |
| Pictures | Good enough for these two files | The PNG and SVG decode and display side by side. Plan 1 to 2 weeks for resource resolution, budgets, failure UI, local policy and cache work. |
| Raw HTML | Blood can't yet render GitHub HTML through md and ui | The safe default escapes markup. Budget at least 4 to 8 weeks for a restricted tree, policy, layout and fixtures. No claim of arbitrary browser compatibility. |

Estimates are engineering time for one developer. They exclude release work and are independent estimates, with overlap.

## Visible differences, largest first

* **Medium, diagrams.** The flowchart has square corners, different node widths and heavier arrowheads. The sequence uses wider participant spacing, different message positions and a shorter dash pattern. The labels sit differently in both themes.
* **Medium, math.** The sum is larger and heavier, the matrix parentheses are shorter and heavier, and spaces around the fraction, matrix and radical differ. The bar over x sits higher. The radical joins its bar differently. Blood uses fallback TeX metrics and paints Unicode code points in STIX Two Math. KaTeX has its own fonts. This adapter ignores glyph IDs.
* **Small, text.** Headings are wider because the CSS tightens letters by 0.015 em. Word-by-word shaping changes spaces, link and strike positions and some baselines. Small raster differences show on the moon emoji and Japanese text. List marker shapes and indents differ. The dark unchecked box is less filled. The inline code chip and alert have slightly different corner and border treatment.
* **Small, code and table.** Shiki colors the binding, type, console, Python parameter and f-string interpolation differently. It italicizes some numbers. Button fill, border, label spacing and code baselines differ by a few pixels. Table column stops and rules differ slightly.
* **Small, pictures and footnote.** Rounded corners and SVG antialiasing differ at the edges. The footnote marker, underline length, return arrow and gaps differ. The page bottoms are close in both themes.

## Boundaries

This is a feasibility test with one width and a known fixture. The reader keeps the first 96 block events, walks inlines to EOF, and lays out whole blocks until the viewport is filled. It recognizes one note alert, a numeric footnote and the sample's math paragraph forms. It does not implement general TeX discovery, nested inline style stacks, long-word wrapping, all Markdown blocks or arbitrary resource loading. It uploads only the two fixture images. The controls are drawn and inactive. Raw blocks have no native layout. Unhandled input must fall back to visible source before any product use. The HTML comparison tests the package's GFM output independently of these adaptations.

## What this tests

Run this in `blood/spikes/page` on the Apple Silicon Mac with the shared old app and the cached Playwright Chromium shell.

```sh
../../bloodw check && ../../bloodw lint
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 240 -- bash run.sh
```

The TypeScript drivers only run the reference and the old tests. The reader is Blood, with zero lines of app-specific Mac glue. The lock pins all 17 dependencies to f3fc22cb. The Markdown file and two local pictures are the only sample inputs.

The reference calls the old worker's `renderBlocks`, mounts each block with `mountRenderedHtml`, applies `DEFAULT_SETTINGS`, loads the original CSS and KaTeX fonts, wraps tables and runs Pele eagerly. The fixture supplies the read pane and Wrap buttons. It omits the window, toolbars, hover controls, editor and Electron process. HTTP and HTTPS are blocked. The native side opens a headless Metal target. Both use a 760 by 2400 point page at 2x, Editorial Light and Dark, a 58ch column measured at 613 px, 19 px Charter and 14 px system monospace.

## Queued measurements

December 26, 2026 at 00:47 local time. Apple M4 Pro, 14 cores, 24 GiB, macOS 27.4 build 26D5036g. The one, five and fifteen minute load averages were 8.87, 13.19 and 14.48 in all five rounds. The release executable was 3,442,689 bytes. [Raw timings](timings.txt) include two initial picture captures excluded from the statistics.

Each row uses five fresh processes. Times are medians in milliseconds. Memory columns are the largest resident set and largest macOS memory footprint in MiB reported by `/usr/bin/time -l` across those runs. They measure the whole process and overlap.

| Input and viewport | Full parse | Layout | First draw | Scroll median / p95 | RSS | Footprint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sample.md, full page | 0.049 | 4.30 | 29.51 | No scroll | 35.8 | 272.1 |
| sample.md, first screen | 0.050 | 3.60 | 21.38 | 2.10 / 2.59 | 33.2 | 250.8 |
| 1 MB, first screen | 3.197 | 3.62 | 20.91 | 2.10 / 2.65 | 37.8 | 255.3 |
| 5 MB, first screen | 16.418 | 4.27 | 21.10 | 2.08 / 2.53 | 67.6 | 285.2 |

The generator repeats the 1,307-byte sample with a blank line and pads the remainder with spaces to exactly 1,000,000 or 5,000,000 bytes. The parser walks all block events and inline content to EOF. The 5 MB case emitted 152,880 block events. It finished every time. The extra cost is mostly parsing. First draw remained the largest single phase and includes UI tree construction, host layout, encoding and synchronous offscreen Metal presentation. Layout measures the app's own text measurement and mark placement. File I/O, window and font setup, image decode and upload, and PNG writing are outside the timers.

The 760 by 1000 point screen at 2x ends inside the first code panel. Layout completes that block. The sample-only footnote is appended below the viewport, which accounts for extra marks on the small input. Scroll measures 24 redraws of an already laid out strip per run, moving eight points per frame. Each median and nearest-rank p95 uses 120 frames. This excludes newly exposed block layout, live input and display pacing. It says little about jumping deep into a large file or one huge paragraph.

## Markdown fidelity

[Per-input comparisons](comparison.json) use the old app's DOM normalizer and diff on safe `md.Options.gfm()` HTML. An exact match has no edits. The two sets have different reference sources.

| Expected output | Same | Different | Only heading IDs differ |
| --- | ---: | ---: | ---: |
| 41 pinned GitHub articles | 0 | 41 | 3 |
| 42 distinct fidelity inputs rendered by the old app | 15 | 27 | 0 |

The second set expands the loops in the 20 passing legacy tests, removes duplicate source strings and adds the DOM test's input. These are whole-tree comparisons against the old worker, not 42 independent GitHub snapshots. The comparator measures package output before the native adaptations. It does not test layout or execute document markup.

The largest GitHub edit categories are below. The normalizer counts subtree edits and can classify downstream effects of one missing wrapper under several categories. Counts describe the differences, not independent parser defects.

1. **Headings, 700 edits.** GFM disables heading IDs. The React README differs only in nine IDs. We can generate GitHub slugs, resolve collisions and map fragment links in app code. Other heading content differences need separate fixes.
2. **Grammar and structure, 530 edits.** GitHub produces blocks and inline structures the base parser does not, including enriched fences and frontmatter tables. We can recognize extensions and build the missing nodes in our reader. Some edits reflect tree alignment after HTML escaped. A general CommonMark parsing defect would need a separate reproducer.
3. **HTML and sanitization, 294 edits.** The VS Code and Bun snapshots lose alignment. Rust differs at its first div. We can implement an allowlisted HTML reader, but the Markdown package alone cannot do this. Math also accounts for 178 edits and needs delimiter handling before inline Markdown consumes escapes.

### Raw HTML decision

The tiny test passed a details block with an align attribute, summary, kbd, sub, picture and img through the HTML command. Safe mode escaped all tags. The event parser exposes raw blocks and inline HTML, which we can feed to our own restricted HTML parser. It supplies neither a sanitized tree nor layout. Enabling unsafe passthrough would also relax URL checks. Keep the original bytes, filter tags and attributes, resolve image sources under the document resource policy, and lay out disclosure state, keyboard labels, subscripts, themed pictures and alignment. Estimate 4 to 8 weeks for that subset and regression tests. The spike currently skips raw blocks.

## Coverage by package

The old app loads 33 diagram families through Pele 1.8.0. Blood handles flowchart, sequence, state and pie. The other 29 are ER, mind map, kanban, timeline, journey, class, quadrant, XY, Gantt, architecture, requirement, Sankey, packet, radar, treemap, info, Git graph, C4, block, railroad, agent flow, tree view, Cynefin, Wardley, event modeling, use case, Venn, Ishikawa and swimlane. This inventory comes from Pele's lazy registry and Blood's parser. Only the sample's flowchart and sequence have visual tests.

The old worker's 73 Shiki loaders in `app/src/main/markdown.ts` cover the following grammars, before aliases.

* javascript, typescript, jsx, tsx, html, css, scss, less, json, jsonc, json5, xml, vue, svelte, astro, graphql, http
* shellscript, shellsession, powershell, bat, fish, yaml, toml, ini, dotenv, docker, hcl, nix, nginx, cmake, make, diff
* python, rust, go, c, cpp, csharp, java, kotlin, swift, objective-c, ruby, php, zig, lua, elixir, erlang, haskell, ocaml, scala, clojure, dart, r, julia, solidity, asm, wasm, groovy, perl
* sql, prisma, proto, regexp, csv, markdown, mdx, latex, typst, git-commit, git-rebase, log

Blood's `syntax.lang_from_name` selects 12 specialized lexers. They cover Blood, Rust, Swift, Kotlin, JavaScript and TypeScript together including JSX and TSX, Python, shell including Bash and fish, JSON including JSONC and JSON5, C including C++ and Objective-C, SQL, YAML and TOML together, and diff. There is an opt-in generic lexer and a plain fallback. Aliases share a lexer and can lose language-specific token distinctions.

These 54 old grammar names have no corresponding specialized lexer family in Blood. The reader must also map aliases such as shellscript to shell.

html, css, scss, less, xml, vue, svelte, astro, graphql, http, shellsession, powershell, bat, fish, ini, dotenv, docker, hcl, nix, nginx, cmake, make, go, csharp, java, ruby, php, zig, lua, elixir, erlang, haskell, ocaml, scala, clojure, dart, r, julia, solidity, asm, wasm, groovy, perl, prisma, proto, regexp, csv, markdown, mdx, latex, typst, git-commit, git-rebase, log.

## Interaction and scope

The spike installs `on_click` with the safe destination on each visible link word. It doesn't open anything. For selection, retain a flattened visible string and a map of rendered spans to source bytes per block. Keep anchor and focus as block ID and UTF-8 offset, independent of mounted views. Route pointer capture through a common ancestor, locate the line by height and the run by x, then measure prefixes at cluster boundaries with `ui.snap_utf8_cluster`. Paint rectangles behind each intersecting line. Copy the selected visible bytes with explicit block separators. `ui.tokens.PositionedRun` supplies byte ranges and line positions. Bidirectional shaping, ligatures and dragging across unloaded blocks need separate tests.
