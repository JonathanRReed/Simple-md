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
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 420 -- bash run.sh
```

The TypeScript drivers only run the reference and the old tests. The reader is Blood, with zero lines of app-specific Mac glue. The lock pins all 17 dependencies to f3fc22cb. The Markdown file and two local pictures are the only sample inputs.

The reference calls the old worker's `renderBlocks`, mounts each block with `mountRenderedHtml`, applies `DEFAULT_SETTINGS`, loads the original CSS and KaTeX fonts, wraps tables and runs Pele eagerly. The fixture supplies the read pane and Wrap buttons. It omits the window, toolbars, hover controls, editor and Electron process. HTTP and HTTPS are blocked. The native side opens a headless Metal target. Both use a 760 by 2400 point page at 2x, Editorial Light and Dark, a 58ch column measured at 613 px, 19 px Charter and 14 px system monospace.

## Coverage by package

The old app loads 33 diagram families through Pele 1.8.0. Blood handles flowchart, sequence, state and pie. The other 29 are ER, mind map, kanban, timeline, journey, class, quadrant, XY, Gantt, architecture, requirement, Sankey, packet, radar, treemap, info, Git graph, C4, block, railroad, agent flow, tree view, Cynefin, Wardley, event modeling, use case, Venn, Ishikawa and swimlane. This inventory comes from Pele's lazy registry and Blood's parser. Only the sample's flowchart and sequence have visual tests.

The old worker's 73 Shiki loaders in `app/src/main/markdown.ts` cover the following grammars, before aliases.

* javascript, typescript, jsx, tsx, html, css, scss, less, json, jsonc, json5, xml, vue, svelte, astro, graphql, http
* shellscript, shellsession, powershell, bat, fish, yaml, toml, ini, dotenv, docker, hcl, nix, nginx, cmake, make, diff
* python, rust, go, c, cpp, csharp, java, kotlin, swift, objective-c, ruby, php, zig, lua, elixir, erlang, haskell, ocaml, scala, clojure, dart, r, julia, solidity, asm, wasm, groovy, perl
* sql, prisma, proto, regexp, csv, markdown, mdx, latex, typst, git-commit, git-rebase, log

Blood's `syntax.lang_from_name` selects 12 specialized lexers. They cover Blood, Rust, Swift, Kotlin, JavaScript and TypeScript together including JSX and TSX, Python, shell including Bash and fish, JSON including JSONC and JSON5, C including C++ and Objective-C, SQL, YAML and TOML together, and diff. There is an opt-in generic lexer and a plain fallback. Aliases share a lexer and can lose language-specific token distinctions.

## Interaction and scope

The spike installs `on_click` with the safe destination on each visible link word. It doesn't open anything. For selection, retain a flattened visible string and a map of rendered spans to source bytes per block. Keep anchor and focus as block ID and UTF-8 offset, independent of mounted views. Route pointer capture through a common ancestor, locate the line by height and the run by x, then measure prefixes at cluster boundaries with `ui.snap_utf8_cluster`. Paint rectangles behind each intersecting line. Copy the selected visible bytes with explicit block separators. `ui.tokens.PositionedRun` supplies byte ranges and line positions. Bidirectional shaping, ligatures and dragging across unloaded blocks need separate tests.
