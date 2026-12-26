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
through the input once per line after locating line endings. Word lookahead
skips only the next gap. It never backtracks through a nested expression.
The 16-byte state tracks a fence, an embedded language, tag and literal modes,
a bounded comment depth and one suspended interpolation. It stores simple
heredoc names of up to four ASCII letters, digits or underscores. It caps fence
width and expression depth at 255 and nested comment depth at 65,535.

This is lexical coloring. It approximates type names, call arguments, nested
templates and component expressions. It does not parse full TextMate grammars,
resolve symbols or recognize every dialect. The source view gets headings,
links, inline code, frontmatter and fenced languages. It leaves most other
Markdown prose in the foreground color.

## Reproduce

From this directory, run the following commands.

```sh
../../bloodw check
../../bloodw lint
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 240 -- "$PWD/bench/run.sh"
```

The queue builds the native program with Blood 0.0.23 in release mode at
optimization level 3. Only the comparison script uses Node. It resolves
Shiki from the read-only old app, uses Oniguruma and its SimpleMD CSS
variable theme, and disables tokenization timeouts just as the renderer does.
The comparison counts Unicode code points, skips whitespace and compares
the resolved palette entry. It ignores bold, italic and other font styles.

All 73 [samples](samples) are original. Many implement the same station report
in different languages. Each is 40 to 150 lines. [Results](RESULT.md)
describe this corpus only. For example, Shiki leaves JSON5 numeric values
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

The committed measurements used scanner and benchmark commit `6d2b0f7`.
The biggest remaining differences were Prisma field references, OCaml
patterns and operators, PowerShell variables and cmdlets, Make expansions
and Erlang calls. On the shared samples the two Blood scanners were close
in aggregate. The existing scanner was faster on several files, including
Python and JSON.
