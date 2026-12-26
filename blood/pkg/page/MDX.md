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
