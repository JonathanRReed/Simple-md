# Reading pages in their projects

## Selection rule

I used the original 30 pages and the previous 50 held pages for development.
For the next 50 I fixed [the repository order and filters](proof/select_pages.py)
before reading any of their pages. Use the first ten accessible, complete
default-branch trees with five distinct eligible files each. Reject every
project and blob in the previous MDX manifests. Take regular .mdx files
of 450 to 5,000 bytes in the documentation directories named in the
script, outside tests and fixtures. Sort on SHA-256 of the path.
Use a shallow checkout at the recorded commit for each project.

Before looking at results, freeze the reader. Render once in each theme
and export one full article per page. Check words in order, code,
filenames, panel labels, meaningful properties, imports and pictures.
Ignore comments, declarations, styling and generated list numbers.
A label does not replace a missing live demo. Count uncertain cases
as misses. Put a miss under code only if producing the content requires
runtime behavior. Count missing files, unsupported static forms and
mixed cases against the reader.

The first 40 names yielded nine projects. I extended the list after
React Navigation without changing any filters or looking at the pages.
The anonymous GitHub tree API ran out of requests, so I used shallow
Git object databases and checked file sizes without opening their text.

## Project boundaries

The reader publishes the document before the worker resolves imports.
The worker looks for the existing Git or Astro project marker. A package
file by itself grants no access to siblings. In a monorepo the nearest
package identifies the site inside the repository. Without a project
grant the reader stays under the directory of the open document.

For a local default import, the worker can read Markdown, MDX or JSON.
A relative JSX or TSX file supplies a component only when a tag uses it.
An extensionless local component name tries TSX and then JSX. Explicit
parent paths on Markdown and component imports must resolve under the
project root. A literal `?raw` import of a supported source file displays
text. Blood never loads a script module. Aliases map to fixed directory
names such as `@mdx/` for src/mdx. The reader checks
named includes and snippets in the document directory first, then
the project's includes, docs/includes, docs/_snippets or _snippets
as appropriate. An `@include` needs a quoted Markdown path on a line
of its own. The `@global/` form looks in includes, docs/includes and
docs/content/partials.

The existing file service walks directory descriptors. It refuses
links, special files, mount crossings and an oversized file. Each
document gets at most 24 file attempts, four nested levels and 128 KiB
per input file. The worker budgets 512 KiB across reads and preview
text. An interrupted or refused import keeps a label. A late result must
match the request, including the component tag, before it can supply
text after an edit.

A site picture may use a literal public or static path. The one
recognized Docusaurus form is `useBaseUrl('images/map.png')`. The
reader takes the quoted path and never calls the function. Its image
decoder refuses symlinks. The project trial granted no remote images.

## Component rule

The [component reader](templates.blood) accepts one exported function
or arrow with a single return of balanced markup. It substitutes quoted
properties and keeps the original Markdown at a single children slot.
The surrounding text is plain text. Unknown properties, calls, state,
event handlers and other logic keep the original caption. It does not
interpret the rest of JavaScript. It reads at most 32 KiB of source and
32 levels of markup.

For a named example the worker can also look under the site's examples
directory and the repository's apps/compositions/src/examples. An
eligible demonstration shows its file name and inert source under
Example. Files with state or calls still get just a label. A code
sample cannot stand in for a working demonstration in the score.

For a property table the reader accepts complete literal arrays or
JSON with the supported fields. It can read a matching named type
import when the file contains just one exported TypeScript type or
interface with primitive fields and simple arrays. The declaration
limit is 16 KiB and 128 fields. It leaves computed types and mixed
modules unresolved.

## What the reader shows

Each `<show when={...}>` keeps its text and shows the condition above it.
The reader folds multiline declarations, keeps imports in lists as text
and recognizes short code captions such as `eventTrigger()`. An unfinished
JSX attribute leaves the next heading, list or code block in place.

A picture at `/docs/img/a.png` can come from `docs/public/img/a.png`
or `docs/static/img/a.png`. An import that names one folder stays there.
Pictures in a snippet can use the site's `/images/`, `/img/` and `/assets/`
directories. A package marker alone grants no access to parent folders.
The Ubuntu package recommends the system WebP loader.

An unfamiliar tag can supply a text field, a title with a description
or link, or a list of literal entries. A spread, call or unknown field
keeps the label. A named component must match its export. A simple
template can insert one quoted property into a string.

Property tables can contain two levels of parameter groups. For a
Markdown import under `@components/`, the reader tries `src/components`
first. It tries `components` only if the first file is absent. An empty
file and a refused file both stop the search.

The reader shows text files and raw loader examples as code. It fills
`{{ .city }}` in a partial only when every placeholder has a quoted
value. The values enter the text after file lookup, so they cannot
request another file.

## Development comparison

I ran both sets as isolated files and again inside shallow checkouts at
the pinned revisions. The manifests give the repository, commit and
path of each page. A source URL takes the form
`https://github.com/OWNER/REPO/blob/COMMIT/PATH`. I checked every
Git blob ID and the source bytes after rendering.

| Build | [30 alone](mdx-static.tsv) | 30 in project | [50 alone](mdx-pages.tsv) | 50 in project |
| --- | ---: | ---: | ---: | ---: |
| Joined base 63643fa2 | 13 | 15 | 14 | 14 |
| Previous reader on the joined base a6af871a | 14 | 16 | 14 | 14 |
| Final reader 681f9e26 | 14 | 19 | 26 | 33 |

The previous reader's single-file counts are the December 29 results
on 477c2dc7. I repeated the project comparison after bringing its code
to the joined Linux build. The other rows are new measurements.

* On the 30 pages, rows 0, 1, 16, 17, 18, 24, 32, 41, 48, 49, 56, 64
  and 72 passed every time. Row 26 gained a session requirement in the
  previous reader. The project supplied the screenshots on 42 and 58
  even at the base. The final reader found both mobile screenshots on
  2, seven imported files with 63 named examples on 40, and the beta
  notice on 57. I checked the 63 code blocks and their CSF titles and
  filenames in order.
* Live examples still cost 8, 9, 10, 25, 33 and 34. The reader shows
  source for some of those examples. I counted no credit for a partial
  set or for an inert playground on 73. A generated API or installation
  panel is missing on 50, 65 and 66. Row 74 lacks contributor lists and
  a remote portrait.
* On the 50 pages, rows 2, 4, 10, 16, 19, 20, 22, 24, 35, 36, 38, 39,
  41 and 42 passed before. Both final runs added 11, 13, 14, 31 through
  34, 40, 45 and 47 through 49. The first two Drizzle query pages
  contain commented SQL. I checked the eleven real fences on each
  after excluding the comment. A pair of literal link lists supplies
  the last section. The project also supplied the diagrams on 21 and
  23 and the five provider or adapter logos on 25 through 29.
* The misses on that set are 0, 1, 3, 5 through 9, 12, 15, 17, 18, 30,
  37, 43, 44 and 46. The install label on 12 names the package without
  reproducing the site's instructions. The global include on 37 has no
  matching file in the checkout. The others need demos, generated lists,
  property definitions or project-specific substitutions.

## New pages

**28 of 50 pages kept the full content.** I froze the reader at 681f9e26
before the first render of [the new set](mdx-projects.tsv). I ran each
file once with the HTML exporter and once in each theme at 760 by 1,120
points with two pixels per point. All 100 pictures had the expected
dimensions. I checked both themes on contact sheets, compared the full
articles with the source, and checked the flagged imports and attributes.
I made no further changes to the reader.

I put **21 misses on our side**. That includes cases where some material
needs a build or an external dependency but a local reader could still
recover more. **One needs the site at runtime** by my judgment. Row 12
ends with a gated panel. Its opaque ID occurs only there in the checkout.
I couldn't verify what the service would supply.

| Project | Complete rows | What went missing |
| --- | --- | --- |
| PostHog | 0, 1, 4 | Rows 2 and 3 use onboarding code from another repository and pass local snippets or settings to it. Row 1 includes the entire second step from a sibling file. |
| Apollo Client | 8, 9 | Rows 5 through 7 refer to generated API descriptions by symbol. They have source declarations in the checkout. Row 8 keeps the field names, types and descriptions in order but loses the table layout. |
| Trigger.dev | 10, 11, 14 | Row 12 needs the gated panel. Row 13 refers to three existing Markdown snippets with root-relative imports. |
| React Hook Form | 15, 16, 18 | Rows 17 and 19 lose version labels. Row 19 also loses tab names and the sandbox. |
| Express | 22, 23 | Rows 20, 21 and 24 lose literal install commands inside Astro components. Row 23 has a stray import line but keeps the warning and all the examples. |
| Polar | 27, 28 | Rows 25, 26 and 29 lose the bare Terminal caption on a Bash fence. |
| tldraw | 30 through 34 | I found the examples and release text in both themes. |
| ESLint | None | Rows 35 through 39 depend on Astro examples. For instance, the cards on 38 retain their titles and lose the teaser and byline. |
| OpenStatus | 40 through 44 | The missing and unavailable messages on 41 are text in the author's error table. |
| OpenAI Agents JS | 46, 48, 49 | Rows 45 and 47 refer to raw TypeScript files above the page directory. One also calls a replacement function. The Chinese text around both links on 46 was present despite the word check flag. |

These are content scores. Row 8 shows why they can't stand in for a
visual comparison. I also didn't check every external link destination.

## Repeating the checks

I used a four-core AMD EPYC Linux rental, Ubuntu 24.04 and the pinned
Blood 0.0.23 release compiler. Both versions linked with the real Linux
services. I ran the following commands from blood with a disposable
profile. The project driver accepts a directory of checkouts arranged
by owner and repository. Add `--fetch` for a fresh directory. It reads
only committed public page data. I installed no project dependencies
and ran no commands from those checkouts.

```sh
app/alone build app.main --release -o "$bin"
python3 -B pkg/page/proof/project_pages.py /tmp/docs "$bin" build/complete
python3 -B pkg/page/proof/project_pages.py /tmp/docs "$bin" build/isolated --isolated
python3 -B pkg/page/proof/project_pages.py /tmp/newprojects "$bin" build/new-score --new
app/alone check app
app/alone test -k page. -k markdown. -k app.HTML -k app.MDX -k 'app.portable HTML' --engine native --release --timeout 120
for script in pkg/page/local_imports.py pkg/page/proof/{data,project_components,project_files,containers}.py app/proof/{mdx_static_urls,picture_roots,hostile}.py
do
    python3 -B "$script" "$bin"
done
python3 -B pkg/page/proof/import_first.py
python3 -B pkg/page/proof/readmes.py "$bin"
pkg/page/proof/edit
pkg/markdown/mdx_compare typing
```

Some large development repositories used sparse checkout of the
documentation and related assets. The first full DocSearch checkout
failed to write its index. I used a separate shallow checkout of the
same commit with the five pages and their two pictures. I also added
the Linux SVG decoder after a development run and repeated the comparison.
All ten new projects had full shallow checkouts. The selector rejected
665 previously used blobs by ID. The 130 pages in this round have
distinct SHA-256 hashes.

| Check | Starting load | Result |
| --- | --- | --- |
| Joined base in projects and alone | 1.64, 1.17, 0.71 and 2.02, 1.27, 0.75 | 80 files per pass |
| Previous reader in projects with SVG enabled | 0.91, 0.49, 0.29 | 80 files |
| Final development in projects and alone | 1.87, 1.28, 0.97 and 1.89, 1.30, 0.98 | 80 files per pass |
| New project pages | 1.23, 1.13, 0.92 | 50 files on one pass |
| Selected release tests | 1.16, 1.12, 0.91 | 280 passed, none refused |
| README comparison | 2.14, 1.37, 1.01 | 60 list structures matched. Six alignment counts differed. |
| Eight headless scripts | 2.20, 1.41, 1.02 | All passed. No connection reached the local listener. |
| First frame with a blocked import | 1.93, 1.38, 1.02 | The reader showed Harbor before I released the worker, then drew the imported text. |

The first tests exposed missing labels, a comment swallowing the next
fence, lost component text after edits and incorrect image sizes.
The initial build also caught borrowed strings and a moved vector.
I corrected these before the final checks. A broader intermediate test
filter passed 409 tests and picked up 27 additional ui.app cases that
could not link on Linux. A separate run on 63643fa2 reproduced the
missing window symbols for the first case. I did not qualify those
27 tests. Page lint reported five existing warnings in math, layout and
performance tests. App and Markdown lint had no warnings.

## Timing

I alternated 63643fa2 and 681f9e26 on CPU 2 at starting load 1.27,
1.13, 0.91. The [edit probe](proof/edit.in) uses the test shaper and
waits for the page to settle after the parser returns. It measures an
insertion and deletion inside a word. The parser probe measures text
replacement and parsing separately. I dropped four warmup pairs and
kept 20, reversing the order each time. Each probe drops 20 edits
and measures 200. The numbers below are medians of the p95 times.

| Work in microseconds | Base | Final |
| --- | ---: | ---: |
| Markdown parse and replace, 5 MB | 9.05 | 8.99 |
| MDX parse and replace, 5 MB | 9.22 | 9.16 |
| Markdown page edit, 5 MB | 20.82 | 20.75 |
| MDX page edit, 5 MB | 20.58 | 9.57 |
| MDX page edit, 64 steps | 188.31 | 186.98 |

The 5 MB input repeats a 998-byte paragraph followed by two newlines
5,000 times. I used the same prose to open the reader, with
`--headless-render` at 760 by 920 in light mode. I dropped six warmup
pairs and kept 60 per extension. Page work sums parse, survey and layout
in each render. Process time includes drawing and writing the PNG.

| Median milliseconds | Base | Final |
| --- | ---: | ---: |
| Markdown page work | 14.303 | 14.310 |
| MDX page work | 17.374 | 14.873 |
| Markdown process | 81.575 | 81.848 |
| MDX process | 85.015 | 82.653 |

MDX page work fell in all 60 pairs. Ordinary Markdown opening rose
slightly. These results don't prove zero overhead. Early measurements
showed slower MDX edits, so I kept the neighboring layouts for edits
inside plain words and reused the surrounding frames when measuring
a paragraph. The timing doesn't cover Mac input, display latency or
every possible edit. I opened no Mac windows and did no Mac builds.

## Third draw

The 50 project pages above are development cases now. Before opening
any new pages, I kept the same full-content rule and the same sampling
filters. The selector's `--next` list takes the first ten eligible new
repositories with five distinct paths each, also skipping repeated
commits from renamed repositories. It rejects the previous blob IDs.
I count a missing diagram, code caption, explanation, version, imported
example or live panel as a loss. A label alone cannot pass.

### What changed on the previous 50

I ran 63643fa2 once on the [previous 50 pages](mdx-projects.tsv).
It kept **27 of 50**, compared with 28 at 681f9e26 and **40 at
fafc18bf**. Row 23 explains the one-page difference between the first
two builds. It had the words of the warning but lost the warning type
on the joined base. At 681f9e26 it showed Warning. This round also
removed the stray import above its list.

The 12 additional passes were 5, 6, 7, 13, 17, 19, 20, 21, 25, 26,
29 and 45. The first three now show descriptions from all 23 referenced
symbols. I checked the class, static and instance descriptions and
their examples. On row 8 the two-column table now keeps the field names
and types beside their descriptions. I had already counted the words
on that page. Row 13 has the nested CLI options. Row 19 keeps the two
language tabs and both CodeSandbox links. The site component in the
checkout supplies a link there. Rows 20 and 21 show the literal npm
command and a caution. Rows 25, 26 and 29 now say Terminal. I compared
the imported Cloudflare source on 45 with the file in the repository.

Ten still fall short.

| Rows | What I couldn't account for |
| --- | --- |
| 2, 3 | PostHog imports installation steps from another project and modifies them in code. |
| 12 | The page contains only an ID for the gated panel. |
| 24 | Both commands, the version, GitHub and npm are present. The Astro component also builds a changelog link. I did not count the page without that link. |
| 35 through 39 | The ESLint examples retain more literal text. Default button text, profile and donation pictures, computed card covers and the hero's ad still depend on the site or other files. |
| 47 | Both original TypeScript files match. One example asks the site to remove a line. Blood labels the original and leaves the line in place. |

### One pass on ten other projects

The reader at fafc18bf kept **31 of 50** on [the new set](mdx-next.tsv).
The [selection script](proof/select_pages.py) excluded 715 distinct
previous blobs. I committed the order and rule at 53948e21 and the
50 paths at 4bb4b852. Only after freezing the reader did I inspect
the new pages. Each file had one light render, one dark render and
one article export. All 100 images had the expected dimensions. I reviewed
contact sheets in both themes, checked the articles against the files
and made no code changes after this pass.

| Project | Complete rows | Decision |
| --- | --- | --- |
| Langfuse | 2, 3, 4 | The header and video on 0 and the asset gallery on 1 need more than captions. All four pictures on 4 loaded. |
| Jotai | 7, 9 | Rows 5, 6 and 8 link to StackBlitz demos. The live results are absent. |
| Drei | 10 through 14 | The badge words and examples remain. This check does not establish that each badge works as a link. |
| React Spring | 18 | Row 15 has code without the live animation. Rows 16, 17 and 19 lack example grids and configuration tables. |
| Redux Toolkit | 20, 21, 22, 24 | The error-code table on 23 comes from the combined documentation site. |
| Bun | 25 through 29 | The checker mistook a TOML section on the next line for a filename. All eight bunfig.toml labels are present. |
| Formbricks | 30, 31, 33, 34 | The quota picture on 32 did not load. |
| React Email | 37, 39 | The imported support section on 35 and 36 lacks six remote icons per page. Row 38 drops the package directory caption. |
| Inngest | 40, 44 | The resource grid on 41 and the types on 42 and 43 are incomplete. The filename on 44 appears with quotes. |
| Firecrawl | 45, 46, 48 | I accepted equivalent language names in a different case. Row 47 drops Flask and 49 drops cURL. |

I attributed four misses to live behavior alone, the three StackBlitz
examples and the React Spring animation. I counted the other 15 against
the reader, including mixed cases and unavailable assets. This is a
content review. It doesn't establish parity with a running documentation
site or test the destination of every link.

### Reader rules in this round

A site-root import refers to the documentation folder or the authorized
checkout, never the filesystem root. Relative Markdown, TypeScript and
raw source imports may climb within that checkout. An Astro site inside
a Git repository can share examples with the rest of that repository.
The same bounded file service handles every request. Only a literal
binding supplies raw code. For a replacement applied to a known source,
the reader shows the original file with a label and never performs the
replacement.

An Astro component with a simple props declaration, plain markup and a
slot can supply text around the existing Markdown. Other components keep
literal captions, command text and available properties. A reference to
a TypeScript API symbol can supply the adjacent documentation comment.
The reader checks a short list of local source paths, caches the text for
each owner during that load and renders comments as Markdown. It never
imports the module into a runtime. This is a limited declaration reader.
It doesn't resolve general TypeScript, re-exports or arbitrary aliases.

An unavailable interactive example can link to an explicit HTTPS address
in frontmatter or an exact filename mapping in the pages or pageUrls
object in docs.json. The reader does not infer a route from a homepage.
A fence can also carry a literal sandbox link. Following it takes a click.

### Final checks on fafc18bf

I built the Linux release and cross-built the Windows executable on
Ubuntu 24.04. All 50 changed source, test and manifest hashes matched
the local checkout in both builds. No Mac app or window ran. These
checks used a single four-core rental. I removed it at 08:23 Central
and verified that the service no longer listed it.

| Check | Starting load | Result |
| --- | --- | --- |
| 63643fa2 on the previous 50 | 2.80, 1.41, 0.55 | 27 complete |
| Final development pass | 1.29, 1.00, 0.78 | 40 complete |
| New projects | 2.09, 1.18, 0.84 | 31 complete |
| Selected native release tests | 1.18, 0.96, 0.76 | 292 passed with zero refusals |
| Local file and export proofs | 2.85, 1.37, 0.91 | Passed |
| Hostile rendering and the extra file fixtures | 2.94, 1.41, 0.92 | The listener received no connection. The 10,000-import file took 68 ms to export. |
| First screen with file access held | 0.93, 1.42, 1.01 | A complete frame arrived before the worker could finish the read. |

The [file fixtures](proof/import_inputs.py) include a named pipe with
no writer, mixed case, missing files, circular imports, a large file,
a literal code example and six renders during atomic replacement.
The original page bytes stayed intact. Each replacement showed one
complete revision. This does not cover every in-place write or prove
that no other filesystem access is possible. I checked known behavior
with disposable data, without conducting an adversarial attack.

An intermediate run failed the original disclosure test because my
list-prefix fix dropped terminal newlines. I restored the newlines and
reran it. The first Windows wrapping change produced empty rows for
columns narrower than one letter. Keeping the insets with the letter
fixed that case. Linux and Wine tests check caret and hit
positions, linked color runs, Unicode and widths of 1 through 30 points.
The final Linux and Wine pictures matched their respective corrected
frames byte for byte. I did not test a physical Windows installation.
The five existing page lint warnings remain. Markdown and app lint
reported no warnings.

I repeated the CPU 2 comparison above at load 1.33, 0.95, 0.75.
The same probes used 20 edit pairs and 60 opening pairs after warmup.

| Work | 63643fa2 | fafc18bf |
| --- | ---: | ---: |
| Markdown replacement and parse p95, 5 MB | 10.30 µs | 10.16 µs |
| MDX replacement and parse p95, 5 MB | 10.36 µs | 10.34 µs |
| Markdown page edit p95, 5 MB | 23.30 µs | 23.51 µs |
| MDX page edit p95, 5 MB | 23.62 µs | 10.37 µs |
| MDX page edit p95, 64 steps | 213.03 µs | 203.97 µs |
| Markdown page opening, 5 MB | 17.02 ms | 16.97 ms |
| MDX page opening, 5 MB | 21.10 ms | 17.87 ms |
| Markdown through PNG write | 95.65 ms | 96.15 ms |
| MDX through PNG write | 102.75 ms | 98.01 ms |

MDX improved on both measures. The ordinary Markdown edit and full
render numbers rose slightly. I can't claim zero overhead.

Run these additional checks from blood in the project queue. Use
separate output directories for each version. Use the committed paths
to reproduce the selection. The original command to draw a new set
was `python3 -B pkg/page/proof/select_pages.py --next`.

```sh
app/alone test -k page. -k markdown. -k app.HTML -k app.MDX -k app.portable --engine native --release --timeout 120
python3 -B pkg/page/proof/project_pages.py /tmp/projects "$bin" build/development --new
python3 -B pkg/page/proof/project_pages.py /tmp/newprojects "$bin" build/third --next
for proof in project_sources astro_pages import_inputs import_first
do
    python3 -B "pkg/page/proof/$proof.py" "$bin"
done
cc -std=gnu17 -O2 -Wall -Werror app/proof/code_edges.c $(pkg-config --libs --cflags pangocairo pangoft2 gdk-pixbuf-2.0 icu-i18n) -lm -o build/edges
build/edges
x86_64-w64-mingw32-g++ -std=c++17 -O2 -Wall -Werror -static app/proof/code_edges.c -o build/edges.exe -ldwrite -lgdi32 -lole32 -luuid
xvfb-run -a wine build/edges.exe
```

## A larger draw

On 45 held projects, **2,016 of 3,607 pages passed**, up from 1,885
on 3a0312d3. That's 131 more pages, or 3.6 percentage points.
On the open half the gain was 337 pages, or 9.3 points. The largest
changes on new projects were fewer missing captions and pictures.
Five exports still took over a second across both halves. The checker
still found possible text loss. No export crashed.

On [the last 50 pages](mdx-next.tsv), 63643fa2 kept **29 of 50**.
The third reader kept 31. I used the same full-content rule as the hand
review above. The old export lost all four pictures on row 4 and the
defaults for width, height, alignment and the link on row 37. Other
changes, including the support section on rows 35 and 36, still left
those pages incomplete. I exported each old page once and rendered
both themes. I compared visible article text and picture counts against
3a0312d3, which has the same reader as fafc18bf.

I ran the old driver with a disposable profile before I noticed the
Linux project lookup also needed an explicit edit folder. The comparison
and all the new measurements set it. On a separate fixture with that
folder set, 63643fa2 still missed a site-root image under public and
3a0312d3 loaded it. The old pass and the new one therefore differ in
their environment as well as their code.

### What the automatic check measures

The [source reader](proof/content.py) scans Markdown and literal JSX
independently of Blood. It follows bounded local Markdown includes,
ignores comments and module declarations, and looks for each item
after the preceding match in the article. It skips closed source
disclosures. It compares words without case, including link labels
and common literal properties. It checks nonblank fenced lines with
outer whitespace stripped. A picture needs an embedded PNG in order,
with matching alt words where present. Alt text alone fails. It flags
diagnostics, exposed tags or braces, missing files, unavailable labels
and a few known live or generated panels.

I used the old hand decisions to improve the checker. It agreed on
**172 of 180** after calibration. I paired the first 80 with 681f9e26
and the other 100 with the reader at fafc18bf. This measures agreement
on familiar cases. It doesn't establish the error rate on a new site.

| Hand review | Checker passed | Checker flagged |
| --- | ---: | ---: |
| Complete | 120 | 3 |
| Incomplete | 5 | 52 |

The checker missed a changelog link and four ESLint examples that
needed site content. It flagged an installation panel and two literal
type or argument names in angle brackets. It can also confuse a highlight
range with a filename, miss a dynamic caption, or match repeated text
in the wrong paragraph. It doesn't check picture pixels, layout, link
destinations or live behavior. A pass means the checker found no loss.

### How I chose the pages

I pinned [90 projects](proof/many.tsv) with 90 distinct commits. None
of the 40 projects in the hand review appears here. The selector counts
distinct MDX blobs in documentation directories, requires at least 12,
sorts by descending count then repository name and alternates projects
between the two halves. Within a project it takes up to 96 distinct
UTF-8 pages of 450 to 16,000 bytes in SHA-256 order of the path.
It drops duplicate blobs across projects. That left 7,231 pages.
The manifest SHA-256 was
`eed994534ae07790fd7ef9c3bb3f88654c8985f35ef60013279a88b14672f7e8`.

I used one Linux rental. The new draw used depth-one Git checkouts
with documentation text and matching picture filenames. A docs-only
checkout can omit a site's shared assets, source modules and project
markers. A missing picture or import still counts against the export.
I installed the compiler and Linux build and proof dependencies.
I installed no dependencies from the sampled projects, ran none of
their programs and fetched no remote pictures through the reader.
I removed the rental at 09:06 Central on December 29 and verified
that the service listed no machines for this worktree.

### What changed on the open half

I used the first pass to inspect checker mistakes, including highlight
options mistaken for names. I added checks for icon text and includes,
then froze the scoring code at b6816449 before changing the reader.
I ran all 3,624 open pages after every change. The table gives pages
with no content flags and the subset that also finished within one
second. Some intermediate runs shared the machine with a build.

| Reader change | Content clear | Also within one second |
| --- | ---: | ---: |
| Base 3a0312d3 | 2,301 | 2,300 |
| Literal icon names inside links | 2,376 | 2,375 |
| Project images, img and assets folders | 2,421 | 2,417 |
| Heading identifiers and frontMatter references | 2,487 | 2,483 |
| Fence captions and tab filenames | 2,581 | 2,580 |
| Extensionless site partials | 2,587 | 2,586 |
| Version and platform badges | 2,598 | 2,597 |
| Package manager commands | 2,609 | 2,606 |
| Attribution links | 2,624 | 2,613 |
| Alert names in imported text | 2,630 | 2,627 |
| API release metadata | 2,629 | 2,622 |
| Documentation cards and example titles | 2,631 | 2,629 |
| Separate Badge and Badges | 2,638 | 2,635 |
| Screenshot descriptions, b211a704 | 2,638 | 2,637 |
| Reserve space for captions, ccabd4d5 | 2,638 | 2,637 |

One change lost version numbers because the reader treated Badges
as Badge. The compatibility test failed again, and the separate name
check restored those numbers. The final pass gained 338 pages and lost
one against the base. In that case the checker wanted the number 10
from a highlight range after the caption "Serial execution (TypeScript)".
The reader kept the caption and dropped the highlighting instruction.
I left the score as measured.

On the open half, 70 Prefect pages had a GitHub icon inside a link. The
reader now shows the literal name as link text. It doesn't reproduce
the site's icon artwork. A different set of 34 Waypoint pages refers to
generated command partials. The checkout's command partials were empty.

The checker counts every flag once per page per row. A missing word
can cause a later match to fall out of order, so these counts overlap.

| Flag | Open base | Open final | Held base | Held final |
| --- | ---: | ---: | ---: | ---: |
| Unavailable label or missing file | 865 | 722 | 1,215 | 1,192 |
| Picture | 258 | 209 | 291 | 218 |
| Prose word | 179 | 106 | 182 | 151 |
| Literal component property | 168 | 41 | 113 | 87 |
| Fence caption | 166 | 44 | 204 | 126 |
| Braces | 164 | 78 | 174 | 174 |
| Fenced code line | 146 | 80 | 130 | 105 |
| Inline code word | 145 | 75 | 120 | 97 |
| Link text | 144 | 85 | 132 | 107 |
| Raw tag | 55 | 55 | 38 | 38 |
| Live or restricted panel | 47 | 47 | 192 | 192 |
| Unresolved Markdown import in the checker | 30 | 30 | 38 | 38 |
| Over one second | 3 | 3 | 7 | 2 |
| Diagnostic | 2 | 2 | 18 | 18 |
| Front matter | 0 | 0 | 2 | 2 |

### One pass per reader on the held half

I froze the reader at ccabd4d5 and compared it with 3a0312d3.
I looked only at totals for the 45 held projects. I didn't inspect
any of their pages or use the results to change the reader.
The checker found no content problems on 1,888 pages before and 2,018
after. The one-second requirement reduced those counts by three and
two respectively. The longest held exports took 2,323 ms and 1,115 ms.
The counts don't tell me which individual pages improved or got worse.

I used three concurrent workers. Each timer covers process launch
through completion of the HTML export. It excludes scoring. The driver
verified the Git blob identity before each export and compared the source
bytes afterward. There were no timeouts, nonzero exits or checker errors.

Three open pages took longer than one second to export on both builds.
They contain 6, 5 and 46 Markdown pictures. I also opened those three
at 760 by 920 in light mode and timed each process through the PNG write.
The first screen was much faster than the full HTML export.

| Open project | Base HTML | Final HTML | Base first screen | Final first screen |
| --- | ---: | ---: | ---: | ---: |
| The Guild | 1,343 ms | 1,350 ms | 82 ms | 81 ms |
| GraphQL | 1,687 ms | 1,639 ms | 82 ms | 81 ms |
| Nextra | 3,192 ms | 3,285 ms | 395 ms | 398 ms |

### Final checks and timing

On Ubuntu 24.04 with Blood 0.0.23, 304 selected native tests passed
without refusals. The four checker tests and eleven file, component
and export proofs passed. Each reader fix had a failing test or file
fixture first. Two proof scripts initially lacked a build directory
and Pillow respectively. I supplied both on Linux and reran them.
I rebuilt the final binary and compared it byte for byte before the
held pass. No build, test or window ran on the Mac.

I used CPU 2 and the same 5 MB inputs and step probe as above.
I alternated order, dropping four edit pairs and six opening pairs
before keeping 20 and 60 respectively. The edit rows give the median
of p95 times. Opening sums parse, survey and layout. Process time
includes drawing and writing the first screen. Starting load was
1.20, 1.75, 2.02.

| Work | 3a0312d3 | ccabd4d5 |
| --- | ---: | ---: |
| Markdown page edit, 5 MB | 23.94 µs | 23.84 µs |
| MDX page edit, 5 MB | 11.02 µs | 10.94 µs |
| MDX page edit, 64 steps | 219.16 µs | 217.33 µs |
| Markdown page opening | 15.53 ms | 15.58 ms |
| MDX page opening | 16.12 ms | 16.06 ms |
| Markdown through PNG write | 92.77 ms | 92.85 ms |
| MDX through PNG write | 93.35 ms | 93.34 ms |

The first timing run and three attempts to reduce component edit cost
still showed a slower edit on the step page or the long prose. The
final reader sets aside room for up to 128 captions when it finds the
first one. Every open page kept the same flags after that change.
The final MDX medians were slightly lower. Ordinary Markdown opening
rose slightly. These small differences don't establish zero overhead
or measure the Mac keyboard and display.

### Repeating the larger draw

Build each release in its own checkout as above. Run these commands
from blood with Python 3.12, lxml, Git and a fresh scratch directory.
The selector only needs the pins. The two output directories for the
held projects contain totals only. For the earlier hand comparison,
give the agreement script the shallow project root, the 681f9e26
exports for the first 80, and a directory with the later n and h
exports for the other 100.

```sh
proof=pkg/page/proof
python3 -B "$proof/content_test.py"
python3 -B "$proof/many_projects.py" "$scratch/docs" "$proof/many.tsv"
python3 -B "$proof/many.py" "$scratch/docs" open "$base" "$scratch/open-base"
python3 -B "$proof/many.py" "$scratch/docs" open "$final" "$scratch/open-final"
python3 -B "$proof/many.py" "$scratch/docs" held "$base" "$scratch/held-base"
python3 -B "$proof/many.py" "$scratch/docs" held "$final" "$scratch/held-final"
python3 -B "$proof/agreement.py" "$projects" "$second" "$third"
```

## Where the missing content lives

**2,059 of 3,607 held pages passed (57.08%)**, up 43 from 2,016.
Excluding the 10 pages where the only evidence pointed to files left
out of the sparse checkout gives **2,059 of 3,597 (57.24%)**.
I ran the held half once and looked only at totals. No held page
crashed or took over one second. The longest took 938 ms.

| Held flag | Previous | Current |
| --- | ---: | ---: |
| Unavailable label or missing file | 1,192 | 1,219 |
| Picture | 218 | 190 |
| Braces | 174 | 100 |
| Link text | 107 | 108 |
| Raw tag | 38 | 38 |
| Live panel | 192 | 192 |
| Over one second | 2 | 0 |

Unavailable labels rose by 27 even though more pages passed. The
reader now explicitly labels offline video and embedded content.
Totals alone can't say how much of that increase came from those
labels. The previous run didn't classify checkout omissions, so I
can't give an adjusted before-and-after comparison on held projects.

On the 3,624 open pages, **2,805 passed**, up from 2,637.
The reader gained 167 passes on content alone. One more page already
had all the content and now finished within one second. No previously
clear page picked up a content flag in the final comparison.

I started at 520e03df, merged the import review at 7ab31220 and used
the resulting 9e828a5b as the development base. Both starting builds
scored 2,637 on the open set. The old binary matched the previous
SHA-256. The manifest matched too. I kept the [scorer](proof/content.py)
and [original driver](proof/many.py) unchanged. The [new driver](proof/many_reasons.py)
uses the same scorer and timing boundary, then classifies the flags.
I froze the reader at 2d2d6e8b before scoring the held half.

### Open pages by cause

The [component counts](proof/many-components.tsv) give the number of
pages and projects for each component and reason at the start. A page
can contain several components. In this table each column counts a
page only once, with a separate row for mixed causes.

| Evidence | Label or file before | After | Picture before | After |
| --- | ---: | ---: | ---: | ---: |
| Local file or literal content | 319 | 129 | 47 | 16 |
| Tracked path absent from the sparse checkout | 20 | 29 | 43 | 43 |
| Generated panel or live interaction | 159 | 187 | 0 | 0 |
| Remote address | 5 | 5 | 75 | 75 |
| Several causes on one page | 120 | 97 | 7 | 7 |
| Could not establish the cause | 99 | 117 | 37 | 37 |
| Total | 722 | 564 | 209 | 178 |

These are estimates. A literal title or an existing source file shows
that some content is local. It doesn't establish what the whole
component would display. Runtime classifications use recognizable
controls and generated tables. Remote images have a separate count.
I left ambiguous names, unmatched picture order and unrecognized
expressions unclassified. A label that changes wording can also change
the category the driver assigns.

For the adjusted score I excluded a page only when every flag was a
missing picture or an unavailable label, every item matched a regular
file in the pinned Git tree absent from the checkout, and the item was
an image or a Markdown reference. I used path metadata only. I didn't
fetch non-document blobs to prove that a fuller checkout would fix it.
On the open set this excluded 36 pages on each build. The adjusted
scores were 2,637 and 2,805 out of 3,588.

Among the 1,219 held pages with an unavailable label, the classifier
found 113 local, 57 omitted, 142 generated, 13 remote, 237 mixed and
657 unresolved cases. Among the 190 picture flags it found 37 local,
28 omitted, 81 remote, 4 mixed and 40 unresolved. The ten exclusions
above use the stricter whole-page rule.

### What the fixes recovered

I started with local paths shared across projects. Missing Markdown
imports affected 27 pages in three projects. The reader can now find
a site's snippets under content or src, read Markdown aliases and
distinguish an empty file from a missing one. All 34 Waypoint pages
with missing command includes pointed at empty files. The label now
says so. Those gains don't represent 34 newly recovered explanations.

The reader also found 31 more pages' pictures. It recognizes literal
site aliases, asset folders in the page's own section and paired
light and dark sources. The same local image service still decides
whether it can read the file. As a separate diagnostic, I replayed
the 209 picture misses with and without Ubuntu's `webp-pixbuf-loader` on an
intermediate build. Six lost their picture flag with the loader, and
none gained one. I left the loader out of all scored runs.

I then worked through smaller groups. Literal model tables appeared
on 32 pages in one project. The reader kept their columns, including
input types and prices. It also kept nested property descriptions,
command choices, platform settings and the titles and links on guide
cards. A long imported fence used to close after 64 lines. The remaining
lines could appear as JSX in the article. The exporter now keeps one
code block until the end of the example.

| Open flag | Before | After |
| --- | ---: | ---: |
| Fenced code | 80 | 53 |
| Prose | 106 | 87 |
| Link text | 85 | 68 |
| Inline code | 75 | 52 |
| Raw tag | 55 | 35 |
| Braces | 78 | 27 |
| Live panel | 47 | 47 |

The remaining tag flags include 8 preview declarations in metadata,
7 translator comments and 5 component names used as titles. Some
braces belong to type signatures, equations and CSS. I kept the
author's text and left the flags in the score.

Of the original 722 unavailable labels, 181 pages lost that flag
and 23 others picked it up. The largest remaining groups include
42 pages with an icon stylesheet component and 32 with interactive
examples. A stylesheet supplies no prose. The checker still counts
the reader's fallback. Static model tables also often share a page
with a remote logo, so getting the table right alone may not improve
the page score.

I read the exported labels on all 47 open pages with a live-panel
flag. All had a readable label after the changes. The 19 iframe pages
identified YouTube videos, 10 video pages kept a file name, caption
or video ID, 11 preview pages named the example, 4 showed source only
and 3 labeled a demo. Two of the demos also had static imported text.
One demo had no identifying detail beyond "Interactive example".
A video ID helps tell embeds apart but says little about the subject.
None got credit for playing or running.

### Why galleries took seconds

I timed Linux image decoding and scaling, PNG encoding and Base64
conversion separately on the merged base. In a single instrumented
export, PNG encoding took 1,116 of 1,331 ms on The Guild, 1,414 of
1,622 ms on GraphQL and 2,024 of 3,144 ms on Nextra. Base64 took
5 to 6 ms on each. The Linux HTML exporter now uses PNG compression
level 1. It retries at the original compression if the export doesn't
fit. It still decodes and rasterizes every distinct image.

The [gallery comparison](proof/gallery_pages.py) ran on CPU 2, with
two warmup pairs and six measured pairs, alternating order. These
medians include process launch and the wait for the file. Dimensions,
alt text and decoded RGBA bytes matched in order on all 57 pictures.

| Project | Base | Final | Base HTML | Final HTML |
| --- | ---: | ---: | ---: | ---: |
| The Guild | 1,368 ms | 567 ms | 11.98 MB | 13.33 MB |
| GraphQL | 1,668 ms | 567 ms | 11.74 MB | 13.21 MB |
| Nextra | 3,170 ms | 2,019 ms | 13.79 MB | 17.38 MB |

The tradeoff was 11% to 26% larger files. A [separate test](proof/gallery.py)
repeated one image 486 times. The faster encoding exceeded the 128 MiB
limit. The retry kept every picture within the original limit. The
46-picture Nextra gallery still exceeded one second.

### Qualification on the merged base

I compared 9e828a5b and 2d2d6e8b on the same CPU using the edit and
opening probes above. The starting load was 2.10, 2.32, 2.13.

| Work | Base | Final |
| --- | ---: | ---: |
| Markdown page edit, 5 MB | 23.54 µs | 23.48 µs |
| MDX page edit, 5 MB | 10.90 µs | 10.82 µs |
| MDX page edit, 64 steps | 217.36 µs | 207.08 µs |
| Markdown page opening | 15.48 ms | 15.46 ms |
| MDX page opening | 15.98 ms | 15.74 ms |
| Markdown through PNG write | 91.87 ms | 92.07 ms |
| MDX through PNG write | 92.60 ms | 92.31 ms |

The step edit was faster in all 20 pairs. The Markdown process median
rose 0.20 ms. This doesn't establish a speed change on a Mac.

I ran the open set after each fix. During development I found a page
where the words "export your handler" and a later apostrophe made the
reader group prose with code. I narrowed the declaration rule and
verified that the example stayed in its fence. A separate fixture
caught a local component name that the reader had split into words.
The fallback now preserves the exact import name.

| Open pass | Passed | Unavailable or missing |
| --- | ---: | ---: |
| After the import review | 2,637 | 722 |
| Snippet and partial roots | 2,680 | 671 |
| Image roots and literal aliases | 2,706 | 654 |
| Linux PNG encoding | 2,707 | 654 |
| Model and parameter tables | 2,707 | 622 |
| Cards and guide links | 2,735 | 594 |
| Markdown module aliases | 2,735 | 587 |
| Long imported fences | 2,737 | 587 |
| Plain names for inactive controls | 2,737 | 611 |
| Heading before a list or quote | 2,756 | 611 |
| Metadata and table code | 2,765 | 611 |
| Static demo labels | 2,765 | 611 |
| Literal options and commands | 2,785 | 591 |
| Partial substitutions | 2,785 | 587 |
| Video names and IDs | 2,785 | 587 |
| First multiline grouping | 2,785 | 589 |
| Narrower grouping | 2,786 | 589 |
| Standalone code properties | 2,790 | 589 |
| Light and dark image sources | 2,795 | 576 |
| Nested property descriptions | 2,800 | 569 |
| Accessible icon names | 2,805 | 564 |
| Exact local import names | 2,805 | 564 |

All 331 selected native tests passed. I also checked static inputs,
project boundaries, image limits, the checker and its exclusions, and
the first frame with an import blocked. The local listener received
no request. I verified a byte-identical rebuild. Git history transfer
failed on this rental, so I copied the source directly and verified
672 tracked source, test and data files in the app and page folders
against Git. No build, test or window ran on the Mac.
I removed the one Linux rental at 09:53 Central on December 29 and
verified that the service listed no remaining machine for this worktree.

Use the same manifests as the previous draw and a fresh output
directory per run. Run the gallery comparison on the open projects.
The held command writes aggregate counts only.

```sh
proof=pkg/page/proof
python3 -B "$proof/many_reasons_test.py"
python3 -B "$proof/many_reasons.py" "$scratch/docs" open "$base" "$scratch/base"
python3 -B "$proof/many_reasons.py" "$scratch/docs" open "$final" "$scratch/final"
python3 -B "$proof/site_parts.py" "$final"
python3 -B "$proof/gallery.py" "$final" --full-budget
taskset -c 2 python3 -B "$proof/gallery_pages.py" "$scratch/docs" "$base" "$final"
python3 -B "$proof/many_reasons.py" "$scratch/docs" held "$final" "$scratch/held"
```

## Words that vanish

`proof/lost_words.py` looks for words, addresses and numbers of a source
page that appear neither on the page nor behind a label or an error
notice. It reads the source itself, so it doesn't share the mistakes of
our parser. Run it over both halves for every version that ships:

```sh
python3 -B "$proof/lost_words.py" "$final" "$open_docs" "$held_docs" "$scratch/lost.tsv" --limits "$proof/lost_words.limits"
```

It fails when a kind is lost on more pages than in `lost_words.limits`.
The limits may go down, never up. On January 1, 2027 it was wrong in one
of 60 alarms and missed one of 60 quiet pages. Text that only stands in
a folded source counts as there. Plain Markdown isn't in the limits,
because unknown tags there vanish on GitHub as well.
