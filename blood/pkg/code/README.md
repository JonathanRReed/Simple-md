# Code colors

One scanner uses tables for language names, keywords, delimiters and colors.
Blood's syntax package stores stacks for individual languages, including 30 shell frames.
Sharing a bounded state keeps a line checkpoint small and lets fences and tags use the same scanner.

## Calling the scanner

Build `code.rules()` once. Pass a language name, extension or path to
`rules.language(name)`. Names ignore ASCII case. An unknown name selects plain text.

`code.scan(rules, lang, bytes, mut tokens)` appends half-open byte ranges and returns
the final state. Clear the vector before reusing it. Reserve one slot per byte
for the worst case. The scanner accepts invalid UTF-8. Line endings have a space
token, including one token for a CRLF pair.

For an editor, begin with `code.start()`. Pass each physical line, including its
terminator, to `code.line(rules, lang, mut state, bytes, base, mut tokens)`.
Use zero for line-relative offsets. Cache the outgoing state. After an edit,
start with the preceding line's state. Include the preceding line if a CRLF
pair may have changed. Reuse the remaining tokens once an unchanged suffix
starts at a line boundary in both versions and the incoming states agree.
The built program in [bench/proof.blood](bench/proof.blood) shows how to align
the suffix after insertions and deletions.

`code.light().color(token.role)` and `code.dark().color(token.role)` return
24-bit RGB from SimpleMD's Editorial themes. Both use the renderer's mapping
of Shiki variables to foreground, keyword, string, number, comment, name,
parameter and link colors. A caller can supply another `code.Theme`.

## Scope

The scanner uses a fixed dictionary with exact byte comparisons. It advances
through the input once per line after locating line endings. It bounds regular
expression probes at 4,096 bytes and uses counters for nesting.
The 24-byte state tracks a fence, an embedded language, tag and literal modes,
a bounded comment depth and one suspended interpolation. It stores simple
heredoc names of up to eight ASCII letters, digits or underscores. It caps fence
width and expression depth at 255 and nested comment depth at 65,535.

This is lexical coloring. It approximates type names, call arguments, nested
templates and component expressions. It does not parse full TextMate grammars,
resolve symbols or recognize every dialect. The source view gets headings,
links, inline code, frontmatter and fenced languages. It leaves most other
Markdown prose in the foreground color.

## Real files

[The source list](sources.tsv) records 984 files in 201 project groups. The split
was fixed by project before inspecting the source. The working set has 658 files
in 134 groups. The held-out set has 326 in 67 groups. Each language occurs in both.
One working file named Dockerfile.erb turned out to be a template and was removed.
The comparison rejects shared project IDs and duplicate file hashes. Project IDs
group packages or repositories, so this check cannot rule out all shared upstream
code, such as modified fixtures.

The corpus includes implementation files, tests, examples and configuration.
The selection favors small UTF-8 files. It includes fewer than ten files for
Git commit messages (6), Git rebase plans (4), logs (8) and regular expressions (5).
A single file can dominate those percentages. The 73 original examples remain
a separate regression set.

The files stay under `~/.t3/projects/simple-md-blood/oracle/code/{work,held}`.
Each path ends in its ID from the list. In source paths, `$PROJECT` is
`~/.t3/projects/simple-md-blood` and `repo:` is the worktree root.
Hashes cover the UTF-8 bytes after normalizing line endings to LF. Some upstream
URLs name branches. The hashes identify the exact copies used.

## Reproduce

The [measurements](RESULT.md) used commit `b508a17`. Run these commands
from this directory with the local corpus present.
The queue job scores both sets. During development, use only
`../../tools/light node bench/corpus.mjs work` after building the program.
The held-out comparison writes totals per language only.

```sh
../../bloodw check
../../bloodw lint
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 240 -- "$PWD/bench/run.sh"
```

The queue builds the native program with Blood 0.0.29 in release mode at
optimization level 3. Only the comparison script uses Node. It resolves
Shiki from the read-only old app, uses Oniguruma and its SimpleMD CSS
variable theme, and disables tokenization timeouts just as the renderer does.
The comparison counts Unicode code points, skips whitespace and compares
the resolved palette entry. It ignores bold, italic and other font styles.

All 73 [samples](samples) are original. Many implement the same station report
in different languages. Each is 40 to 150 lines. [Results](RESULT.md)
show the three sets separately. Shiki leaves some JSON5 numeric values
in the foreground. The scanner keeps the number color, as it does for JSON.
A color match does not prove agreement on token boundaries or semantics.

The program checks 13,700 inputs per language, half arbitrary bytes and half
mutated samples or sample slices. Each gets a random edit. It compares all
tokens and final states after full, line-by-line and incremental scanning.
It also checks that a second scan of each sample makes no heap allocations.

Times exclude loading, grammar setup, rendering and file access. Code and
Blood syntax use the median of 11 batches of 200 scans on one thread.
Blood syntax receives presplit lines. Code finds line endings itself.
Shiki uses the median of 11 warm single scans. The edit measurement inserts
an x near the middle of a line in a 5,000-line repeated sample. It times
recoloring until state convergence for 1,000 edits around line 2,500.
It excludes text storage and drawing. Raw timings go to `build/times`.
Run `python3 bench/report.py --debug` after the job to list frequent differences.

## Limits of the comparison

The scanner recognizes ordinary JavaScript regular expressions, TSX type
arguments, documentation tags, Objective-C message sends and Perl POD.
It can still confuse a comparison with a generic argument list, or an
expression with a declaration. A checkpoint cannot retain an arbitrary
stack of nested templates or an unbounded heredoc name. It can track
more than the former four-byte limit, including Perl's `ENTRY` marker.

Shiki sometimes applies a surrounding call's color to commas, parentheses
and arguments. Some Go assembly comments have the foreground color in Shiki.
Those choices depend on the grammar and theme. The agreement scores count
every color difference as a miss. A larger checkpoint alone would not
resolve these differences.
