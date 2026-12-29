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
