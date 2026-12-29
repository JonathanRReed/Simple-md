# MDX in Blood

Only a path ending in .mdx, in any case, selects the new tokens. Open
[components.mdx](../../app/proof/components.mdx) in Read, click Imports
and exports, then use Command+E or a mode shortcut to edit. Command+/
toggles JSX comments. The Markdown command uses HTML comments.

The original [comparison](pictures/mdx/components.png) shows 0.5.0 on the left and
Blood on the right in both themes. I reviewed both with the same file,
the old reference driver and a 760 by 760 headless render. The first
picture showed import lines expanded and ran Badge into its child.
The final one separates them. The old app uses less vertical space.
Blood shows the Chart data attribute and preserves comment text.

## Evidence

The [manifest](../markdown/mdx.tsv) at 3b09556 pins 82 files each from
withastro/docs, facebook/docusaurus, vercel/swr-site and
cloudflare/cloudflare-docs. I selected files under 90,000 bytes in
SHA-256 order of repository name and path, first 10 per repository
for development, next 72 held back. There were no test files in the
installed micromark MDX extension. The other fixture comes from
the old app's test/fixtures/mdx-editing.mdx.

Run these from blood inside mac-slot. The probe builds with bloodw
in the app's fixed mirror. Each comparison uses the installed old
app's findMdxRanges. It reads source as data. It converts UTF-16 to
UTF-8 offsets and compares kinds, names, nesting bounds, the presence
of an error, and the kinds and positions of syntax spans.

```sh
python3 -B pkg/markdown/mdx_fetch.py
pkg/markdown/mdx_compare dev
pkg/markdown/mdx_compare held
cp ../app/test/fixtures/mdx-editing.mdx build/mdx/fixture-0.mdx
pkg/markdown/mdx_compare builds
app/alone test -k markdown.MDX -k page.MDX --engine native --release
tools/when-free app/proof/mdx "$bin"
python3 -B app/proof/mdx_output.py "$bin"
python3 -B app/proof/hostile.py "$bin"
```

The first development run failed a token assertion. The parser had
counted indentation as part of a fence marker. After separating the
prefix, 35 of 40 matched. Accepting indented closing fences and handling
multiline and adjacent tags brought that to 40. All 193 ranges matched.

| Run | Files | Exact ranges | Also exact syntax | Matching ranges |
|---|---:|---:|---:|---:|
| First held run at 9f73f36 | 288 | 281 | 280 | 2096 of 2106 |
| Repeat after the fixture fix at cd917b3 | 288 | 282 | 281 | 2100 of 2106 |
| Old app fixture after the fix | 1 | 1 | 1 | 13 of 13 |

Each row used one run. Load was 8.95, 9.22, 9.50 for the first held
run and 10.94, 9.96, 9.77 for the repeat. The fixture first matched
9 of 13 ranges. Its adjacent tags and expressions belonged to the same
flow. I fixed that case before repeating the comparison without reading
individual held failures. The fixture rerun started at 11.18, 9.92, 9.75.
The comparison does not check every error location or JS grammar rule.

* MDX-01 through MDX-05. The hostile file made no request to a loopback
  listener. The export proof checks for a side effect, active elements,
  escaped source after 128 levels, a line number and editing that source.
* MDX-06 through MDX-08 and MDX-12. Source and Live use the same incremental
  token tape and metadata parser. A randomized test at seed 227 makes
  500 edit attempts and compares each accepted tree to a fresh parse.
  The window proof switches through Side by Side. It checks source bytes.
  No comparison covers every rendered editor frame.
* MDX-09 through MDX-11. The inactive editor proof exercises Command+/
  and undo on a disposable uppercase file, followed by Read. It checks
  the Markdown variant too. The range probe uses a release build.
  At load 10.31, 12.74, 12.85 the default and release probes emitted
  byte-identical range, syntax and error JSON for all 329 inputs in one
  run of the builds command.

## Limits

This is a lexical scanner. It recognizes quotes, comments and balanced
expressions but does not validate JavaScript. Regular expression literals,
complex templates, multiline expressions crossing block boundaries and
invalid JSX can disagree with the old parser. A valid closing tag has no
label in Read. Live reveals the source at a tag. A diagnostic shows the failing line.
The depth limit still uses the full source fallback.

## Component layout, December 26

The page indexes tags by source position and parent. It splits paragraphs
at component boundaries and joins paragraphs within card groups. CodeGroup
uses the fence title or language. Steps accepts Step children or headings.
The layout test compares visible text, hit counts, icons and card grouping
for 20 trees in six forms. It opens the disclosures before comparing.
That checks structure and content. Margins, line wrapping and the extra
list indentation can still differ.

I froze [72 paths](mdx-components.tsv) at 7061fd9 before rendering.
I took 24 per repository, sorted by SHA-256 of the path, from MDX files
of 1,200 to 25,999 bytes. This set includes translations and partials.
The [counter](mdx_sample_tests.blood) uses the test shaper. For each
named tag it lays out its indexed block, even in closed panels. It checks
the relevant title weight, card link target, small icon word, disclosure
hit and icon, group buttons, step number, pill styling or fallback name.
For a heading-based Steps group it checks the heading count. It does
not compare the result with a deployed site. The parser determines which
tags enter the count. A missed tag can escape the check.

I saw five failures on the first run. Clerk uses headings under Steps.
After adding support for those headings, all 62 pages with named tags
passed the checks, across 614 tags. The remaining ten had no named tags.
I inspected the first 760 by 900 points of rows 0, 1, 2, 3, 24, 35,
38, 40, 48, 49, 50 and 51 in light and dark. The first review exposed
lowercase kbd captions. I added them to the pill renderer. Unknown
components such as TutorialHero and StoryEmbed keep their source captions.
Heading expressions such as `{#overview}` stay visible.

The [small example](component-cases.mdx) covers the indented tabs, accordion, two cards, Tip,
warning and steps. The before pictures use 095f65a. The after pictures use 200508e.

| Theme | Before | After |
| --- | --- | --- |
| Light | [Before](pictures/mdx/before-light.jpg) | [After](pictures/mdx/after-light.jpg) |
| Dark | [Before](pictures/mdx/before-dark.jpg) | [After](pictures/mdx/after-dark.jpg) |

Run these commands in mac-slot from blood. The sample script also checks
the saved bytes after typing a closing angle bracket and after one undo.

```sh
python3 -B pkg/markdown/mdx_fetch.py components
python3 -B pkg/page/mdx_sample.py "$bin"
"$bin" --headless-render pkg/page/component-cases.mdx build/example.png --width 740 --height 920 --theme dark
"$bin" --headless-render build/mdx/view-35.mdx build/35.png --width 760 --height 900 --theme light
```

At load 15.16, 11.55, 9.20, one run of
`MDX_UNIQUE=1 pkg/markdown/mdx_compare held` matched all 277 files
including syntax and all 2,026 ranges. One run of
`pkg/markdown/mdx_compare typing` on 200 alternating 5 MB prose pairs
gave p95 of 9,334 ns for MDX and 9,750 ns for Markdown. The baseline at
load 10.26, 8.42, 6.76 gave 15,708 and 15,541 ns. Load differed.
These runs measure replacement and parsing only. An edit to a page
with components rebuilds its reading index. Prose alone keeps the
incremental path.

### Checks on 200508e

I ran each command once in the queue. At load 8.63, 10.48, 9.02,
`app/alone test -k page. -k markdown. -k app. --engine native --release
--timeout 120` passed 125 tests. Check passed. Lint reported one existing
suggestion to rename Theme.make in page. The app and Markdown had zero
findings. I ran mdx_output.py, hostile.py, atlases.py and real.py from
app/proof against the release executable. The four shared atlas frames
matched fresh renders. All 120 real files passed. The sample command
started at load 12.09, 11.16, 9.39 and confirmed 72 distinct hashes.
The 24 session tests passed at starting load 15.16, 11.55, 9.20 with
`pkg/session/alone test -k session. --engine native --release --timeout 120`.

I rerendered the twelve pages in both themes. I also used the small
example as a plain .md file at 740 by 920 in light mode. Its PNG matched
the baseline byte for byte in one run per build. The baseline pictures
started at load 8.58, 7.27, 6.23 for MDX and 10.26, 8.42, 6.76 for Markdown.

At load 21.18, 13.17, 10.14, one pass of `tools/proofs "$bin"` passed
all 26 checks. `tools/proofs "$bin" open_policy.py` also passed.

I ran the unchanged editor proofs once each on the same source.
At load 13.91, 13.94, 11.03, `python3 -B app/proof/editor_measure.py
mixed 50000` verified all 50,000 steps on each of seeds 17, 51, 227
and 1229. At load 16.87, 13.75, 11.65, `python3 -B app/proof/editor_measure.py
kills 1000` verified 18,331 acknowledgements across 1,000 interruptions.
Those proofs exercise the shared editor and journal on Markdown files.

During development the compiler rejected string slicing, a borrowed
number and a test missing a shaper. One test checked only the first
block before layout settled. A stronger comparison caught extra breaks
between sibling cards. I fixed those cases and repeated the suite.
The headless driver rejected a window-only shortcut. The saved-byte
test uses the undo menu command.

### Remaining limits

* Cards with several paragraphs share a grid. Fences, tables and other
  block types keep their own renderer. Printed pages show all panels.
  HTML uses ordinary static text, escaped tag disclosures and allowed links.
* The active paragraph row reveals its tag pair. Other Markdown constructs
  can take priority. Names appear in a temporary message and Tab takes
  the first match. Matching edits cover capitalized component names.
  Composition suppresses assistance while marked text is present.
  The app has no Vim mode to exercise. Physical input methods and spoken
  VoiceOver output still need a person.
* Expression attributes stay inert, including `cols={2}`. Width decides
  how many cards fit. Long attribute lists can exceed the message area.
  The outline and word count include ordinary child prose and omit
  attribute values and expressions.

## Edit cost

`pkg/markdown/mdx_compare typing` in mac-slot measures text replacement
and incremental parsing in two 5,000,000-byte prose files, one for each
mode. It alternates the order, drops 20 warmups and keeps 200 pairs.
At load 8.03, 8.36, 8.92 the first pass took 8,375 ns median and
15,000 ns p95 for Markdown, 10,167 and 16,417 for MDX. I moved the
brace lookup into the existing SIMD scan. At load 14.27, 10.02, 9.50
the same command gave 8,416 and 10,750 for Markdown, 8,333 and
10,458 for MDX. The range scores repeated unchanged. This is a paired
comparison of the two modes on prose. It excludes layout, input,
journal and display costs and does not establish parity on complex JSX.

## Duplicate content

The split used repository paths. Ten held paths repeat other held
content and one repeats a development file. After both sets have been
fetched, run `MDX_UNIQUE=1 pkg/markdown/mdx_compare held` to exclude
them by SHA-256. At load 22.12, 17.85, 13.96, one pass of the judge
over the final probe output matched 271 of 277 distinct unseen files
on ranges and 270 on ranges plus syntax. It matched 2,020 of 2,026
reference spans and emitted 2,020. These documents share repositories,
templates and translations. They are not 277 independent grammars.

## Reading sample and parser repeat, December 26

I froze [66 paths](mdx-read.tsv) at 6cfe819 before rendering. Each
repository contributed 22 documentation paths between 1,500 and 40,000
bytes, sorted by SHA-256 of the path. The files had distinct hashes.
The original parser comparison used different repositories.

I exported the 66 files as HTML and checked the article, diagnostic
text and active tags. The first pass reported seven diagnostics.
Three pages used component names starting with a dollar sign. Three
used blank lines in Image tags. One used blank lines in an expression.
The final pass found no line diagnostics and no script, iframe, object,
embed or button elements. The scanner now accepts the dollar sign and
checks whether an apparent error at a paragraph break is part of a
balanced token. The scanner limits how many bytes it can reread after
a failed scan.

I reviewed the first screen of four documents per repository in both
themes. The numbers below are zero-based rows in the manifest. The
command was `simplemd-blood --headless-render IN OUT --width 760 --height
900 --theme THEME`. For HTML I used `--headless-render IN OUT --html`.
I ran each combination once per pass in mac-slot. The final pass at
d656c5a started at load 5.49, 6.74, 7.44.

* [Next.js](pictures/mdx/next.jpg) covers 1, 4, 5 and 7.
* [Supabase](pictures/mdx/supabase.jpg) covers 22 through 25.
* [Tailwind](pictures/mdx/tailwind.jpg) covers 44 through 47.
* [Generated sample](pictures/mdx/reader.jpg) shows the alert, tab row,
  code, accordion, steps and cards at 760 by 1,150 points.

The older 277 files became regression cases when I inspected the seven
differences. Six were comments with blank lines. The seventh was a
boolean attribute followed by a space and a slash. The reference parser
includes the space in the attribute span. One queued run of
`MDX_UNIQUE=1 pkg/markdown/mdx_compare held` at load 13.47, 9.12, 8.43
matched all 2,026 ranges and all syntax in 277 files. One run of
`pkg/markdown/mdx_compare dev` in the same job matched 193 ranges and
all syntax in 40 files. These comparisons check offsets and kinds.
They cannot tell whether the rendered page reads well.

The final comparison at d656c5a repeated those results in one run per
set at load 7.15, 6.93, 7.36. On the generated sample, both HTML and
PDF text contained Shell, Python, the folded paragraph and both card
titles in one export per format at load 6.39, 6.77, 7.29. Neither
contained closing labels for the tabs, callout, accordion or steps.
The active panel still repeats its label below the tab row. Tailwind
examples inside expressions stay visible as code.

## Final checks on d656c5a

I ran each check once on this revision in mac-slot. The app, Markdown
and page tests passed 117 cases with `app/alone test -k page. -k markdown.
-k app. --engine native --release --timeout 120`. Check passed. Page
lint still advises renaming the existing Theme.make. Markdown and app
lint reported zero findings. The same job ran mdx_output.py, hostile.py,
atlases.py and real.py at starting load 5.49, 6.74, 7.44. All four atlas
comparisons matched and all 120 real files passed. The session package
passed 24 tests with `pkg/session/alone test -k session. --engine native
--release --timeout 120`.

* At load 6.14, 6.59, 7.31, `tools/proofs "$bin"` passed all 26 checks
  and `tools/proofs "$bin" open_policy.py` passed.
* At load 7.33, 6.82, 7.38, `python3 -B app/proof/editor_measure.py mixed
  50000` verified 50,000 steps on each seed, 17, 51, 227 and 1229.
* At load 6.10, 6.68, 7.25, `python3 -B app/proof/editor_measure.py kills
  1000` recovered all 18,333 acknowledgements across 1,000 interruptions.

Earlier runs exposed a caption allocated for a short expression and a
second frame after adjacent closing tags. Both regression tests passed
after the fixes. The app test workspace refused 15 session tests at the
native service boundary. The session runner passed them. I built the
missing read_pdf helper for the output proof and used a fresh destination
after the exporter refused to overwrite an earlier HTML file.

## Frames and site pages, December 26

The index keeps a card's original Markdown leaves together. The renderer
measures the leaves at column width and keeps their source offsets.
Tabs, disclosures, lists and steps use source order to decide which
frames continue across a block. Blank tag slices no longer decide
the margins between visible blocks.

[Docusaurus 3](https://docusaurus.io/docs/markdown-features#mdx-vs-commonmark)
uses MDX for both extensions by default. It also lets a project choose
CommonMark. Blood has no project setting for that choice. Only MDX
recognizes [admonitions](https://docusaurus.io/docs/markdown-features/admonitions).
Ordinary Markdown still shows the colons. A directive needs a matching
closing line. Code fences keep the text as written.

### Source and layout checks

The three reported files are [a](examples/a.mdx), [b](examples/b.mdx)
and [d](examples/d.mdx). [Geometry tests](mdx_geometry_tests.blood)
check both 340 and 660 point columns with the test shaper. They cover
the end of Tabs, the start of Steps, list indentation, card boundaries,
code and table placement, visible text and the bounds of rows, marks
and horizontal scrolling areas. A separate [card test](mdx_tests.blood)
checks a list and the exact Mermaid input sent to the chart renderer.

I used the release executable at 3bd0718. All 130 app, page and Markdown
tests passed in one queued run at load 7.83, 8.23, 10.01. Check passed.
Lint reported zero findings for Markdown and app. Page still has the
existing advice on Theme.make. The session package uses that public name.
At 5886954 I added coverage of step rails beside code and tables,
local picture bounds and accessibility order. All 131 tests passed
at load 24.10, 23.55, 16.67 with the same check and lint results.

```sh
app/alone check app
for package in page markdown app; do app/alone lint "$package"; done
app/alone test -k page. -k markdown. -k app. --engine native --release --timeout 120
python3 -B app/proof/mdx_pages.py "$bin"
python3 -B app/proof/mdx_output.py "$bin"
python3 -B app/proof/hostile.py "$bin"
```

The last three ran once at starting load 6.78, 8.11, 10.02. The first
checked HTML structure, PDF export and the accompanying plain text.
It selected and deleted a closing tag and the next character, then
checked the saved bytes with and without undo in Source, Live and split
view. The suffix included a second tab, a non-ASCII letter and CRLF.
The hostile inputs made no connection to the local listener.

Earlier runs exposed an inline code box below its heading and a step
line that crossed the gap above its frame. A paired HTML break in row
65 left a closing tag on the JSX stack. I fixed all three. Two older
tests assumed one piece per card and the first hit target was always
a link. They now check how the pieces group and that the link and
attribute disclosure both exist. The compiler also caught a borrowed
vector mismatch and a moved tag name.

### Reading 80 public pages

I froze [the paths](mdx-sites.tsv) at 73e171a. I took the first 16
paths by SHA-256 of the path under each of five documentation roots,
with file sizes of 500 through 24,000 bytes. The first six per site
were for development. All 80 downloaded files had distinct hashes.
None of these repositories occurs in the earlier MDX manifests.

Run `python3 -B pkg/markdown/mdx_fetch.py sites` in mac-slot. The
zero-based row number and split give `build/mdx/site-SPLIT-N.mdx`.
I used one HTML export and two first-screen renders per file on the
final pass. I reran development during the work. The 50 held files
ran once, at load 9.40, 8.55, 10.07. All 80 opened and exported with
unchanged source bytes. None emitted a line diagnostic or active
script, iframe, object, embed or button element.

```sh
"$bin" --headless-render "$file" "$html" --html
"$bin" --headless-render "$file" "$light" --width 760 --height 1020 --theme light
"$bin" --headless-render "$file" "$dark" --width 760 --height 1020 --theme dark
```

I inspected the first screen of all 80 in both themes on contact sheets.
For the 30 development pages I checked the text
of the public sites against the local output. I did not compare
browser screenshots. I counted a screen if I could read its main
text, examples and structure without an unresolved example, missing
preview, missing picture or stray source. Folded imports, a text
description of an icon and horizontal scrolling in code were acceptable.
This is a judgment about the first screen only.

| Site | Development | Held | Misses by row |
| --- | ---: | ---: | --- |
| [Nextra](https://nextra.site/docs/guide/image) | 5/6 | 4/10 | 5, 6, 8, 9, 11, 14, 15 need generated examples, API docs or server exports. |
| [Starlight](https://starlight.astro.build/components/card-grids/) | 5/6 | 9/10 | 21 shows an icon name. 27 lacks the badge preview. |
| [Fumadocs](https://fumadocs.dev/docs/ui/components/tabs) | 2/6 | 1/10 | 32, 34, 36, 37, 39 through 44 and 47 lack generated setup or category content. 45 lacks screenshots. 46 shows type source. |
| [Ionic](https://ionicframework.com/docs/theming/css-variables) | 5/6 | 4/10 | 50, 54, 56 through 59 and 61 have unresolved demos, API lists or property panels. |
| [LangSmith](https://docs.langchain.com/langsmith/agent-server) | 6/6 | 6/10 | 75 and 78 need imported content. 76 and 79 lack pictures. |

I counted 23 of 30 development screens and 24 of 50 held screens,
or 47 of 80 overall. Some imported examples depend on a build step,
other files or remote pictures. The reader leaves them inert. It
cannot reproduce the generated site from those files alone.

### Edit cost on 5 MB of prose

One run of `pkg/markdown/mdx_compare typing` per build alternated 200
pairs after 20 warmups. At 857be7d, starting load 10.52, 11.89, 11.81,
replacement and incremental parse took 8,708 ns p95 for Markdown and
8,791 ns for MDX. At 3bd0718, load 6.78, 8.11, 10.02, those times
were 8,708 and 8,625 ns.

I also ran the fresh typing section of `app/proof/editor_measure.py`
in a disposable copy of each revision. I used menu 51 and the script's
5 MB prose file with each extension. Each run inserted 100 characters
at each position. The cells below are medians of three p95 measurements
in milliseconds. Work excludes the GPU wait. The last column includes
it and gives the slowest p95 across all nine samples.

| Build | File | Start | Middle | End | Slowest work | Slowest with GPU |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 857be7d | .md | 0.7001 | 0.5065 | 0.2611 | 0.7198 | 6.9189 |
| 3bd0718 | .md | 0.6920 | 0.5073 | 0.2573 | 0.7150 | 6.9288 |
| 857be7d | .mdx | 0.6977 | 0.4721 | 0.2478 | 0.7067 | 6.5479 |
| 3bd0718 | .mdx | 0.7310 | 0.5201 | 0.2667 | 1.6899 | 7.8798 |

Load at the first sample was 6.79, 8.18, 10.08 before and 10.75,
9.54, 10.23 after. The worst Markdown work time fell, but the middle
median rose by 0.0008 ms. The results do not establish zero overhead.
Work stayed below 2 ms. The offscreen GPU time exceeded that budget
on both builds. Neither test measures physical display time or
bounds the cost of rebuilding the reading index on a large JSX page.

### Pictures and limits

I kept five 760 point headless renders from one pass at load 9.47,
9.27, 10.16. [Tabs and Steps](examples/a-light.jpg) and
[the dark version](examples/a-dark.jpg) use height 920.
[Broken input](examples/b-light.jpg) uses 800.
[Columns and fields](examples/d-light.jpg) and
[the dark version](examples/d-dark.jpg) use 1,230.

The grid preserves Markdown blocks, but interactive components nested
inside a card still share its layout. They do not have all the controls
of standalone panels. File trees use indentation and rules. Code-driven
labels, custom icons and site-generated examples cannot be resolved
in general. Long tab labels and narrow nested grids still need review.
PDF and HTML expand panels, and diagrams print as source. Copy preserves
MDX source. There is no rich-text clipboard writer in this build.
Tests inspect accessibility nodes. I did not listen to VoiceOver.

### Window and recovery checks

All 26 default names in `tools/proofs "$bin"` passed across two runs.
The first started at load 9.49, 8.62, 10.05. The output proof needed
`build/read_pdf`. I compiled it with the command in
[NUMBERS.md](NUMBERS.md). I stopped the first batch while the focus
guard waited at long-table and released the slot. At load 18.59,
22.49, 16.99 I resumed with output, long-table through writer.py and
open_policy.py. Every name in that batch passed.

One run of `python3 -B app/proof/editor_measure.py mixed 50000` with
disposable seed substitutions verified 200,000 steps on seeds 83177,
83183, 83189 and 83203. Load was 10.80, 9.63, 10.24. This harness
uses three Markdown documents. It checks the source, native text
client, selection and layout against a fresh parse.

One run of `python3 -B app/proof/editor_measure.py kills 1000` with
seed offsets 83323 and 84911 verified all 17,772 acknowledgements
across 1,000 interruptions. Load was 14.53, 20.35, 16.64. I changed
only the seeds in disposable copies of the two proof drivers.

One run of `tools/proofs "$bin" start` passed at load 8.74, 11.86,
15.86 after 1,600 seconds in the queue.

## Static imports and copy

The previous round missed 33 first screens. The Nextra and Ionic
misses were generated examples, demos and API panels. Starlight lost
one icon and a live preview. Fumadocs lost generated categories and
setup examples, a screenshot and type information. Two LangSmith
pages needed imports and two needed pictures. Static files can supply
some of that material. A build step, server response or running demo
remains unavailable.

The worker sends the page before it reads local Markdown imports. It
uses the same directory walk as the link checker. It accepts relative
default imports below the document's directory, up to four levels and
24 read attempts. The limit is 128 KiB per file and 512 KiB for input
and expanded text together. A preview maps to the host tag. Relative
links in a child, project aliases, parent paths, computed values and
live refresh of an imported file remain open. The reader never writes
an imported document. [Local proof](local_imports.py) checks HTML,
PDF text, original bytes, images, recursion, size and path boundaries.

The [manifest](mdx-static.tsv) at 4dc5aa4 pins eight files per repository
across ten new documentation projects. I ordered candidates of 450 to
5,000 bytes by the SHA-256 of the path, kept one version per path and
used three development files per project. The 80 file hashes differed.
Several projects use the same site framework. I did not establish
eight distinct underlying frameworks.

I reviewed the first 760 by 1,120 points in both themes for rows 0 to 7,
8 to 10, 16 to 24, 25 to 32, 33, 34, 40 to 42, 48 to 56, 57, 58, 64 to
66 and 72 to 74. I compared the source with HTML across the full files.
[The checker](proof/static.py) flags missing words in order, missing
code, pictures, expressions and custom components. I inspected flags
for comments, numbered lists, directives and supported tags. I counted
a file only if I could account for the author's content. I excluded
missing fence filenames even when all code was present. I did not count
unresolved imports, remote pictures or live demos as successes.

At 7eba25c, one pass at starting load 10.84, 16.01, 19.58 counted
6 of 30 development and 15 of 50 held pages. The 21 counted rows were
0, 1, 3, 4, 6, 7, 14, 18, 19, 22, 28, 39, 41, 46, 49, 51, 52, 53,
54, 56 and 63. This is a conservative content review. The earlier
47 of 80 used different files and a first-screen rule. The held files
ran once. The filename repair at e00369d came afterward.

Run these in mac-slot from blood with a fresh build/corpus directory.

```sh
python3 -B pkg/page/proof/static.py dev --fetch --render "$bin"
python3 -B pkg/page/proof/static.py held --fetch --render "$bin"
python3 -B pkg/page/local_imports.py "$bin"
```

### README comparison

I compared the article markup returned by GitHub's README API with
the exported articles for [60 Markdown blobs](readmes.tsv). The source
and reference were collected together. The [comparison](proof/readmes.py)
needs gh, Python and lxml. It skips a changed blob. I did one pass on
8ddc068 at load 12.78, 15.81, 14.69 and one on 7eba25c at load 10.84,
16.01, 19.58. These are counts of files with different tag counts,
not visual scores. GitHub adds heading links and rewrites image URLs.

| Element | Before | After |
| --- | ---: | ---: |
| Links | 60 | 60 |
| Images | 57 | 57 |
| List containers | 53 | 22 |
| Alignment | 23 | 11 |
| Explicit breaks | 14 | 14 |
| Strong emphasis | 14 | 18 |
| Quotes | 11 | 7 |
| Tables | 1 | 0 |

The exporter preserves links around offline badges, gives missing
pictures a labelled fallback, groups adjacent bullet items, carries
alignment into headings and cells, and keeps line breaks. Missing images
still use text. Raw counts for links, images and breaks did not improve.
Quote and callout markup retains more labels. Expanded details put
more emphasis and tables into the exported article. I did not compare
browser screenshots or verify each external destination.

### Clipboard

Normal reader Copy includes Markdown, HTML and RTF. A word selected
within a styled run keeps its literal text. Ordinary Copy of raw HTML
uses reader text to exclude hidden source. Copy as Markdown includes
the source. Copy as HTML writes the article as text. The old app has
separate source and formatted commands in renderer/pane.ts. Its
formatted command uses visible text for the plain flavor.

The native converter in app/native/rich.inc has 103 lines. It accepts
the app's escaped article and disables external entities. The
[private pasteboard proof](proof/rich.m) checks all three flavors,
reads RTF with NSAttributedString and draws to a bitmap. I compared
that picture with one from textutil's HTML conversion. RTF kept the
colored code, bullets, link and callout. The HTML conversion lost the
bullet marks. RTF uses tab stops for table cells. Formulas use their
source. Partial Markdown selections can lose surrounding references.
I did not open Mail, Pages, Notes, Word or Google Docs, or listen to
VoiceOver.

| Example | Light | Dark |
| --- | --- | --- |
| Heading values | [Light](examples/static-a-light.jpg) | [Dark](examples/static-a-dark.jpg) |
| Code and fields | [Light](examples/static-d-light.jpg) | [Dark](examples/static-d-dark.jpg) |
| Nested controls | [Light](examples/static-nested-light.jpg) | [Dark](examples/static-nested-dark.jpg) |

### Final checks and cost

The code at e00369d passed all 144 selected release tests, with no
refusals. I ran the commands below once in mac-slot. Starting load
was 12.68, 13.10, 12.61. The separate links and config filter on the
earlier build passed 16 tests without refusals. Check passed. Lint
reported no warnings. Page still has advice to rename Theme.make.

```sh
app/alone check app
app/alone test -k page. -k markdown. -k app. -k links -k config --engine native --release --timeout 120
for p in page markdown app; do app/alone lint "$p"; done
for proof in pkg/page/local_imports.py app/proof/mdx_pages.py app/proof/mdx_output.py app/proof/hostile.py app/proof/html_export.py; do
    python3 -B "$proof" "$bin"
done
tools/proofs "$bin"
tools/proofs "$bin" ../../pkg/page/proof/clipboard start open_policy.py
```

All five headless scripts passed. An earlier run showed two faults.
Ordinary Copy exposed a hidden script as text, and syntax spans split
a command across HTML tags. I restored the visible text rule for raw
HTML and added an accessible name to short highlighted snippets.
One early test lacked a shaper and the compiler refused to run it.
I added the test shaper and checked the refusal count. I verified all
fence filenames on development rows 16, 17, 24, 32 and 48 after the
repair. I kept the original score and did not reopen the held set.

The window run started at load 13.28, 14.31, 13.25. The focus guard
skipped window, editor and actions. I ran those names once more with
tools/proofs after the guard cleared. All 26 defaults and all three
additional names passed. The clipboard driver used the test board.
The separate rich.m readback used the earlier converter with the same
native code. No test used the general pasteboard.

One run of the final mixed command at load 8.92, 11.38, 12.22
verified 50,000 steps on each of four seeds. The first recovery job
at load 14.47, 15.51, 18.48 hit its 430 second batch limit after
900 verified kills and 16,353 acknowledgements. I resumed at the
next seed offset at load 14.64, 14.60, 13.33. The final 100 verified
another 1,799 acknowledgements. Both instrumented recovery builds
included the filename repair.

```sh
python3 -B app/proof/editor_measure.py mixed 50000 96001 96013 96017 96043
python3 -B app/proof/editor_measure.py kills 1000 95123
python3 -B app/proof/editor_measure.py kills 100 96023
```

I compared d357040 and e00369d on this Mac. For reading I alternated
the release executables for 12 pairs, reversed the order each pair
and dropped the first two pairs. Starting load was 8.74, 10.72, 11.87.
The file was 4,500 repetitions of the paragraph below, 283,500 bytes.
Median parse, survey and layout time summed per render went from
6.547 to 6.453 ms. Median process time including PNG drawing and
writing went from 117.23 to 117.94 ms.

```sh
python3 -c 'from pathlib import Path; Path("build/perf.md").write_text("# Heading\n\nSome *plain* body **text** and a [link](#heading).\n\n"*4500)'
"$bin" --headless-render build/perf.md build/pair.png --width 760 --height 920 --theme light
pkg/markdown/mdx_compare typing
```

The typing probe alternates 200 pairs on 5 MB of prose after 20 warmups.
The first Markdown p95 was 9,792 ns at load 32.13, 15.13, 10.59.
The final build gave 12,000 ns at load 19.01, 15.09, 13.40. Five
repeats on the final probe after the paired renders ranged from
8,375 to 10,209 ns with a median p95 of 8,916 ns. This probe covers
replacement and incremental parsing. The parser source did not change.
These runs cannot establish zero overhead in the editor or reader.

## Reading inside a project

On December 29 I compared the joined base at 63643fa2 with the
reader at 681f9e26. Together the two development sets went from
29 complete pages to 52 out of 80 when opened inside their projects.
The frozen reader kept **28 of 50** new pages across ten other projects.
I ran those pages once. I counted 21 misses against the reader and
attributed one to a gated panel that needs the site. Its ID was the
only local reference I found. I didn't verify the service response.

| Development files | Base alone | Base in project | Final alone | Final in project |
| --- | ---: | ---: | ---: | ---: |
| Original 30 | 13 | 15 | 14 | 19 |
| Previous 50 | 14 | 14 | 26 | 33 |

[The project report](MDX-PROJECTS.md) gives the selection rule, rows,
test results and costs. On Linux, 5 MB MDX page edits took 9.57
microseconds at p95, down from 20.58. Median opening work went from
17.37 to 14.87 ms. Ordinary Markdown opening rose slightly. I also
held a file read until the reader drew the first screen.

### What the reader can show

The page goes to the reader before the worker reads imports. Local
Markdown and MDX can supply sections or snippets. The worker reads
a quoted `@include` on its own line and checks known snippet folders.
It resolves explicit parent paths for Markdown and components only
inside a recognized project. Git and Astro markers can establish that
boundary. A package manifest alone cannot. The file service refuses
symlinks below the root. A document gets four levels and 24 attempts,
up to 128 KiB per file and 512 KiB for input and preview text.

The reader can substitute quoted props and children into a single
plain markup return from a local JSX or TSX component. A simple demo
can show its named source as code. Calls, state, event handlers and
other logic leave a caption. Component source has a 32 KiB limit.
Complete literal property arrays, local JSON and simple exported
TypeScript types or interfaces can supply a table. No import goes
to the network and the reader runs no document code.

The reader also keeps backtick constants, metadata headings, named
code tabs, the type of a banner and labels on imported fences.
Pictures can come from the site's public and static folders. Some
Astro components, root-relative snippet imports, code captions and
generated API sections still lose content.

### Pictures and READMEs

The local picture folder is `~/.t3/projects/simple-md-blood/pictures/mdx-pages/`.
[REPORT.md](/Users/jonathanreed/.t3/projects/simple-md-blood/pictures/mdx-pages/REPORT.md)
covers the single-file comparison and all 22 list and 11 alignment
decisions against github.com. [projects/REPORT.md](/Users/jonathanreed/.t3/projects/simple-md-blood/pictures/mdx-pages/projects/REPORT.md)
links 20 more before and after pairs in light and dark. The pictures
stay outside this branch.

List kind, nesting, start number and item count agree on all 60 READMEs.
The joined version already had that list result. Six alignment counts
still differ, down from eight. Vue has an empty centered paragraph.
Rust, Helix, React Router and webpack center groups that Blood handles
as separate blocks. Blood ignores the center attribute on fzf's inline
kbd. Table alignment agrees in the compared cells. Right-aligned
pictures still take their own line.

## Portable rendering and the third project trial

The [previous 50 pages](mdx-projects.tsv) kept all authored content on
27 files at 63643fa2, 28 at 681f9e26 and **40 at fafc18bf**. The frozen
reader kept **31 of 50** on [ten more projects](mdx-next.tsv). Four
misses needed live examples. I counted the other 15 against the reader,
including remote pictures, incomplete property fields and lost captions.
[The report](MDX-PROJECTS.md#third-draw) lists the decisions by row.

On Linux the first and last letters of inline code used to sit apart
from the rest of the word. Windows ignored the two insets. Both readers
now reserve space outside the word, including on wrapped lines. They
draw note, warning and missing-picture icons with strokes. The
[Linux and Wine pictures](/Users/jonathanreed/.t3/projects/simple-md-blood/pictures/mdx-pages/portable/REPORT.md)
show the same heading, inline link and wrapped example before and after.
The Mac still uses its native symbols.

The reader now keeps bare Terminal captions, named language tabs,
version labels and literal Astro commands. It can show a field table
with Markdown inside its cells. Imported API descriptions come from
the comments beside matching local declarations. Rooted imports stay
under the site or checkout. A transformed code example can show its
original file, clearly labeled. The reader never runs the requested
transformation. An unavailable demo links to the site only when a
literal page address is available.

On 5 MB of MDX, median Linux opening work fell from 21.10 to 17.87 ms.
The page edit p95 fell from 23.62 to 10.37 microseconds. The separate
Markdown edit p95 rose from 23.30 to 23.51 microseconds. A blocked
import didn't delay the first frame in the headless Linux check.
