# Reading existing notes

On the 60 projects we kept aside, 178 more formulas matched the reference and 35 fewer code blocks appeared without color. The number of code blocks with a suspected string or comment error stayed at 13.

| Held projects | Before | After |
| --- | ---: | ---: |
| Formulas with matching symbols and structure | 2,683 | 2,861 |
| Formulas drawn with a difference | 203 | 53 |
| Formulas shown as source | 273 | 245 |
| Code blocks with no detected error | 3,818 | 3,853 |
| Code blocks with a suspected error | 13 | 13 |
| Code blocks without expected color | 48 | 13 |
| Mermaid drawings | 64 | 64 |
| Mermaid refusals | 15 | 15 |

I ran the held comparison once on each version and read only the totals. The [project list](projects.tsv) pins the GitHub commits and records the license matched in each root notice. No downloaded project code ran. I used KaTeX and Shiki only on the rented Linux machine.

## What the checks see

The collector reads Markdown and MDX from GitHub archive streams. It recognizes math fences, dollar delimiters and backslash delimiters. It skips inline code, deduplicates within each project and samples by content hash. Each project contributes up to 150 formulas, 150 labeled code blocks and 50 diagrams of up to 4,096 bytes each. KaTeX had to accept the formula and Shiki had to recognize the language. The sample favors math documentation, including Julia packages. It also includes course notes, READMEs and a Markdown math vault. A regular expression can misidentify a delimiter. The probe sends each excerpt straight to the renderer. It skips the app's Markdown extraction step.

I sorted projects by formula count and alternated which half got the first project in each pair. On the open half, 2,819 formulas matched, 170 differed and 181 fell back to source. Afterward the counts were 3,109, 30 and 31. The probe asks Blood to lay out each formula with STIX Two Math. It compares the exported MathML with KaTeX for normalized symbols in order and counts of fractions, roots, tables, rows and scripts. A difference can mean a valid alternate layout, such as a table for separate lines. A match can miss a misplaced glyph, wrong spacing or typeface. The [six Mac picture pairs](../../pictures/own-notes/) show the actual reader. [The script](pictures.py) names each source file.

The most common differences involved structure in 22 open projects and symbols in 15. Primes, Unicode scripts, styled fractions and missing MathML for style changes accounted for many of them. Backslash handling affected eight projects and math operators affected three. Two each used text styles, explicit spacing, the real number symbol or grouped fractions. Unsupported commands still show their source. I left the LaTeX logo in source in two projects because the layout package lacks the logo. Two different environment refusals remained, one involving math inside a text group. Some control words and accent forms appeared in only one project.

For code, the probe checks for whole blocks without expected color, keywords inside quoted strings or comments, and strings or comments that cover a reference keyword. It ignores single character roles such as Python's string prefix. It can miss an overrun without a keyword and can flag a valid interpolation. [Counts by fence label](languages.tsv) cover the open half. BibTeX was plain in 15 projects. Markdown list markers, links and tags accounted for seven other plain blocks. Two suspected keyword errors remained, one in Julia and one in JavaScript. The remaining plain blocks were reStructuredText and SPARQL, each from one project.

Of 103 open Mermaid diagrams, the two refusals were invalid examples in the same Docusaurus file. I left diagrams unchanged.

The formula counts look at the exported structure. They say nothing about where a glyph sits. After the held run, the review found that a prime drawn as a small superscript looked worse than before, because the font's own prime already sits high. The page now draws the font's prime and only the export writes a superscript. `f'^2` had fallen back to source in the counted version and is drawn again. The held run wasn't repeated for these two changes.

## Typing

I inserted six letters into the first paragraph before repeating card grids, tabs and tips. The probe counts bytes passed to a new component scan and blocks laid out after each edit, including settling the page. Each row is one run with the test shaper on Linux.

| Starting characters | Components | Bytes per key before | Bytes per key after | Layouts per key before | Layouts per key after |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 25,000 | 938 | 25,001 to 25,006 | 0 | 30 | 1 |
| 250,000 | 9,401 | 250,001 to 250,006 | 0 | 30 | 1 |
| 1,000,000 | 37,632 | 1,000,001 to 1,000,006 | 0 | 30 | 1 |

The page keeps the offset change for one plain paragraph and applies it when it reads later tags. It still reads that paragraph. Moving to a different paragraph before the tags, editing structure, deleting text or using imported components can trigger a full scan. The test compares layouts, source maps and tag pairs with a fresh parse. A second test types runs of letters, odd characters and deletions between random tags and compares every block with a page opened anew. It ran once on 1,000 random notes with 40 keys each and found no difference. The suite keeps 40 of those notes. Footnotes, tags spread over several lines and deletions still read the whole note again. The counts exclude parsing the edit, the native editor and display latency.

## Reproduction

Use Blood 0.0.23 and the locked packages. The baseline is c5830761 with the measurement scripts from this folder. The final source is 21ce6bb2. On a clean Linux machine, start in blood with SIMPLEMD_BLOOD_ROOT set to the toolchain directory's parent and MAC_SLOT_HELD=linux. Use the same excerpts for both binaries. The reference packages stay on Linux.

~~~sh
proof=pkg/page/proof/notes
python3 "$proof/collect.py" < "$proof/projects.tsv"
mkdir -p /tmp/ref
npm install --prefix /tmp/ref --ignore-scripts katex@0.19.5 shiki@3.23.0
cp "$proof/reference.mjs" /tmp/ref/
node /tmp/ref/reference.mjs
cmp "$proof/projects.tsv" /tmp/projects.tsv
curl -fsSL https://raw.githubusercontent.com/google/fonts/main/ofl/stixtwomath/STIXTwoMath-Regular.ttf -o /tmp/math.ttf
echo '562551b15b836e6e01d1b7350909baf3c8c8d83260c1190fbf4544333e6936de  /tmp/math.ttf' | sha256sum -c -
(cd pkg/diagram && ../../bloodw build probe.main -o /tmp/draw)
"$proof/build" keys && /tmp/keys
"$proof/build" probe
python3 "$proof/score.py" open
python3 "$proof/score.py" held
~~~

The rental was Linux x86_64. Load averages before the baseline and final held runs were 0.54, 0.37, 0.16 and 0.32, 0.38, 0.25. For typing they were 0.72, 0.35, 0.14 and 0.45, 0.37, 0.22. The page and code tests passed. The first page run lacked its geometry fixtures. I copied the three tracked examples into the isolated runner's examples directory and reran the suite. The code benchmark also passed its range and incremental edit checks on all 73 original samples. Tests cover rejection of a million bytes and 10,000 nested braces at the formula parser.

On the Mac I ran the following command headlessly from blood. The final run started at load averages 4.36, 4.24, 3.68 and ended at 5.06, 4.42, 3.76.

~~~sh
~/.t3/projects/simple-md-blood/heavy 600 pkg/page/proof/notes/mac
~~~

I measured one stripped release executable at each step in a single build directory. The baseline was 6,767,291 bytes. Adding code colors took it to 6,783,819, formulas to 6,783,803 and Live to 6,783,899. The successive differences were +16,528, -16 and +96 bytes. Those are linked file sizes. They include alignment and don't isolate the size of each function. Diagrams added nothing. I ran the unstripped executables for the pictures. I didn't build a signed bundle or open a window.
