# Problems met in Blood

We last checked Blood 0.0.30 and the public issues on 2027-01-01.
We build with that release. The source checks use the
[v0.0.30 tag](https://github.com/anomalyco/blood/tree/v0.0.30/pkg).

**Nothing here has been sent.** Once the app is finished, run the open examples
on the newest Blood, check the public reports again and decide what to send.
Blood's README welcomes bug reports and ideas as
[issues](https://github.com/anomalyco/blood/issues) and says it takes no outside
pull requests. A fix of ours can only go in as information on an issue.

## Totals

| | Count |
| --- | ---: |
| Problems met | 18 |
| Open | 11 |
| Fixed by Blood since 0.0.23 | 5 |
| Not a problem after all | 2 |
| New, no public report found | 4 |
| Reports and comments ready to send | 3 |
| Sent | 0 |

## The list

"Ran" means we ran the example. "Read" means we checked the source only.
All linked issues in the open table were still open when we checked.

### Open

| # | Problem | Kind | 0.0.30 | Public report | What we can give |
| --- | --- | --- | --- | --- | --- |
| 1 | [`Shared.with` on a `Vec` element inside another `Shared.with`](#1-shared-out-of-a-vec): `check` accepts, `build` refuses | compiler bug | ran | none found | **new report, ready** |
| 2 | [Two open windows wake every 16 ms](#2-two-windows-wake-every-16-ms) | ui bug | read | [#3632](https://github.com/anomalyco/blood/issues/3632) | **comment, ready**: keep our Mac patch and share the idle counts |
| 3 | [macOS text replacement range is thrown away](#3-replacement-range) | ui bug | read | [#2937](https://github.com/anomalyco/blood/issues/2937) | **comment, ready**: how our fix is built |
| 4 | [Menu bar items are all titled `NSMenuItem`](#4-menu-titles) | ui bug | read | none found | the app uses submenu titles. No separate UI patch needed |
| 5 | [`priv fn Type.name` from a sibling file says "no method"](#5-private-associated-functions) | unclear message | ran | [#8910](https://github.com/anomalyco/blood/issues/8910), [#9182](https://github.com/anomalyco/blood/issues/9182) | small comment: the sibling file case |
| 6 | [Tuple as a field default](#6-tuple-defaults) | missing feature | ran | [#5643](https://github.com/anomalyco/blood/issues/5643) | nothing, that report has a full patch |
| 7 | [A small workspace beside a large one](#7-small-workspace) | missing feature | ran | [#8590](https://github.com/anomalyco/blood/issues/8590) | comment: our use case |
| 9 | [Markdown: footnotes, callouts, math](#9-markdown-gaps) | missing feature | ran and read | none found | examples for the Markdown reader |
| 10 | [No Go in `syntax`](#10-no-go) | missing feature | ran | none found | an idea |
| 11 | [A linear value can't be borrowed into a `fork`](#11-linear-value-in-a-fork) | by design | ran | [#971](https://github.com/anomalyco/blood/issues/971) | nothing, the message now explains it |
| 12 | [`check` differs between two workspace layouts](#12-check-in-the-app-mirror) | unclear message | ran | [#2623](https://github.com/anomalyco/blood/issues/2623) | the same case on 0.0.30 |

### Fixed by Blood since 0.0.23

| # | Problem | How we know |
| --- | --- | --- |
| 8 | [Typing and selection in a multiline editor](#8-text-field-with-several-lines) | read in 0.0.30. A scene now handles typing and selection in `v.editor`. [#9219](https://github.com/anomalyco/blood/issues/9219) remains open. |
| 13 | `std.simd` helpers `in_range` and `select_u8` were not inlined | ran: 64 MB took about 3,500 us against 2,400 us for the plain version in 0.0.23, about equal in 0.0.25 |
| 14 | Right clicks never reached the window | read: `shell_mac.m` in 0.0.30 routes them |
| 15 | Mermaid class diagrams missing | read: `class.blood` is in 0.0.30 |
| 16 | Text commits over 1,023 bytes or more than 16 waiting were cut | read and ran the 0.0.30 queue in `pkg/ui/ui_ime.h`. All 17 commits of 1,024 bytes came back in order, byte for byte. [#2858](https://github.com/anomalyco/blood/issues/2858) is closed. |

### Not a problem after all

| # | What we thought | What is true |
| --- | --- | --- |
| 17 | Seeded tests don't show both sides of a failed `assert` | They do, in 0.0.23 and 0.0.25. Our note was wrong. |
| 18 | `md` can't write heading ids | It can, with `heading_ids: true`. `Options.gfm()` and `Options.commonmark()` turn it off. |

## Adding a problem

1. Make the smallest example that shows it. Run it on our version and on the
   newest release, kept in a temporary folder. Never change the pinned version
   or `~/.blood` for this.
2. Search the public issues, open and closed, by symptom and by error name.
3. Add a row and a section: what happens, example, exact message, what we do
   instead. Say whether it was run or only read. Correct the totals and date.
4. Leave out names, local paths and personal documents.
5. A possible security hole doesn't go in this file or in a public issue.
   Tell the lead. Blood takes those privately.

Our own changes to Blood's UI package are in [pkg/ui/PATCHES.md](pkg/ui/PATCHES.md).

## Details

### 1. `Shared` out of a `Vec`

`check` accepts this. `test` and `build` refuse it with "BIR ownership rule
LinearAtExit". Draft A gives the test. For `build closure.main`, replace the test
heading with `pub fn main() {` and the assertion with `let _ = c.len()`.
The inner closure calls a closure parameter. We take a view of the list first,
`let list: [Shared<Page>] = all.view_linear()`, then `Shared.with(list[i])`.
`pkg/text/nodes.blood` does that. Open reports #2475, #2476, #5305 and #8820 mention
the same rule for other expressions.

### 2. Two windows wake every 16 ms

`compute_wait_ms` in `pkg/ui/app/runner.blood` caps the wait at `ACTIVE_WAIT_MS`
as soon as two windows are open, even with `r.set_idle_wait_ms(60000)`. Our Mac
runner checks every inbox before it sleeps, so it can lift the cap. Keep that
change in `pkg/ui` and test 7c. Numbers are in `spikes/host/RESULT.md`.

### 3. Replacement range

`insertText:replacementRange:` and `setMarkedText:selectedRange:replacementRange:`
in `pkg/ui/mac/shell_mac.m` drop the range. Picking é from the accent menu adds
it after the e. The document editor uses our own text client, `MacClient`.

### 4. Menu titles

After opening a standard window, `[NSApp.mainMenu itemWithTitle:@"Edit"]` gives
nil. `build_native_menus` makes the top items with `[[NSMenuItem alloc] init]`
and titles only their submenus, so each top item is called `NSMenuItem`.
Our copy still builds them this way.
`sm_menu` and `sm_menu_again` in `app/native/app.m` look up
`item.submenu.title` instead. Keep that lookup.

### 5. Private associated functions

Files of one package share their `priv` functions, except `priv fn Type.name`.

```blood
// privs.blood
namespace privs
struct Row { n: u64 }
priv fn Row.twice(r: Row) -> u64 { r.n * 2 }

// other.blood
namespace privs
fn use_it(r: Row) -> u64 { r.twice() }
```

`` [check] rejected dot_call: no method `.twice` on `privs.Row` ``. We write
`priv fn twice(r: Row)` instead.

### 6. Tuple defaults

`struct Range { ends: (u64,u64) = (0,0) }` is refused with `field_default`. We
pass `ends: (0,0)` where the value is made.

### 7. Small workspace

`blood test` loads the whole workspace even for one test. In a smaller
`workspace.blood`, try `Workspace { members: [".", "../dep"] }` with a
`.Path` dependency on `../dep`. `blood pkg lock` says the member "is not
inside the checkout". Link `dep` to `../dep` and use `dep` in both files.
The next refusal says "a package path is a real directory inside the checkout".
Our `alone` scripts copy the packages they need into a folder of their own and
run the compiler there.

### 8. Text field with several lines

In 0.0.30, `is_scene_multiline` in `pkg/ui/slab/field.blood` accepts a
`.MultiLine` editor with a `.Scene` input owner. With `v.editor` over a
`SharedDocument`, the scene handles typing, caret movement, selection and
input method events. The app applies the resulting `EditorChange` to the document.
The simpler `v.field` still takes one line. #9219 asks for wrapping there
or a way to tell which character someone clicked in drawn text.

### 9. Markdown gaps

We ran `md.to_html` on three strings. It kept `a[^1]` and `$x$` as written
inside paragraphs. It turned `> [!NOTE]` into a block quote with the literal
text `[!NOTE]`. We found no footnote, callout or math handling in the source.
The `unsafe_html` option lets raw HTML through or escapes it. We use our own
reader in `pkg/markdown`.

### 10. No Go

`syntax.lang_from_name("go")` returns `.Plain`. We recognize `go` and `golang`
in `pkg/code/names.blood`.

### 11. Linear value in a `fork`

```blood
linear struct Snapshot { rev: u64 }

fn both(s: Snapshot) needs { std.tasks.Tasks } {
    scope { let a = fork { s.rev }; let _ = std.tasks.Task.join_ok(move a) }
}
```

`check` reports `worker_violation` and explains why. "Declaring this type
`linear` prevents sharing it even when all its fields are `Shareable`."
For this example, copy `s.rev` before the fork. We can also borrow a
`std.sync.Channel`. Put one share per job in, close it and let the workers
empty it. `pkg/markdown/parallel.blood` does that.

### 12. `check` in the app mirror

In 0.0.30, `app/alone check session` refuses 137 definitions, starting at
`pkg/session/actions_tests.blood` line 4. The message is
`` cannot provide `store.Native`: package does not declare capability `.Ffi` ``.
`pkg/session/alone check session` accepts the same source.

We reduced this to the three packages in #2623. The middle package can provide
the first one's C service in a test. Add a third package that depends on the
middle one and the test fails to check, even if the third never calls it.
The message points at the test. In our app, `session` already allows FFI on
`store`. Adding `allow_ffi: true` to the app's dependency on `session` in a
temporary copy cleared all 137 errors. We still check each package separately.

## Drafts

These use Blood's own report form. None has been sent.

### Draft A: new issue for number 1

Title: `[compiler] Lending an element of a Vec<Shared<T>> inside another Shared.with passes check, then fails lowering with LinearAtExit`

~~~~markdown
**Version**
`blood 0.0.30 (#76630ce8, store vintage #0a10e4f8)`. Also seen on 0.0.23 and 0.0.25.

**Platform**
macOS 27.4 arm64, Apple clang 21.0.0

`blood check` accepts this function. `blood test` refuses it.

**Minimal reproduction**
`package.blood` is `Package { name: "closure" }`. `closure.blood`:

```blood
namespace closure

struct Page { cells: Vec<u64> }

fn lend(pages: Shared<Vec<Shared<Page>>>, i: u64, f: |[u64]| -> ()) {
    Shared.with(pages) { all =>
        Shared.with(all[i]) { page => f(page.cells) }
    }
}

test "a borrowed page reaches the caller" {
    let list = Vec.new_linear<Shared<Page>>()
    list.push_linear(Shared.new(Page { cells: [1,2] }))
    let pages = Shared.new(move list)
    lend(pages, 0) { c => assert c.len() == 2 }
    Shared.release_with(move pages) { move v => Vec.drain_with(move v) { move p => Shared.release(move p) } }
}
```

**Command**
```sh
blood check .
blood test --release --engine native -k closure. .
```

**Expected vs actual**
- Expected: it builds, because `all[i]` is only borrowed. If it can't be, `check` should say so.
- Actual: `check` prints `ok: check`. `test` prints:

```
refused closure.a borrowed page reaches the caller: [lower] unsupported ownership: BIR ownership rule LinearAtExit: linear value left unconsumed at function exit (closure:closure.lend) at closure.blood:7:9 (expr 3)
 --> closure.blood:7:9
  |
7 |         Shared.with(all[i]) { page => f(page.cells) }
```

**Workaround**
Index a view of the list. This passes on 0.0.30:

```blood
let list: [Shared<Page>] = all.view_linear()
Shared.with(list[i]) { page => f(page.cells) }
```

Possibly related: #2475 and #2476 report the same rule for elements of a `Vec` of linear values.

**Kind**
- Rejected code that should be accepted, or a misleading diagnostic

(Written by an AI agent.)
~~~~

### Draft B: comment on #3632

~~~~markdown
We tried your suggestion in a text editor on 0.0.23. We lifted the limit on macOS only and kept that change when we moved to 0.0.30. The upstream `runner.blood` still caps the wait.

```blood
let shared_queue = std.os.target_os() == OS_MACOS && !r.headless
if !shared_queue && r.live.len() > 1u64 && cap > ui.app.ACTIVE_WAIT_MS {
    cap = ui.app.ACTIVE_WAIT_MS
}
```

On 0.0.23 with 2 idle windows on macOS arm64, `Runner` went from 60 loop returns in about 1 second to 0. With 1 window it was 0 before and after. That is one short sample each. Events sent to the second window still arrived.

We kept the limit for headless shells, and for other systems because we haven't tested them.

(Written by an AI agent.)
~~~~

### Draft C: comment on #2937

~~~~markdown
We hit this too, in a text editor on 0.0.23. `shell_mac.m` in 0.0.30 still has `(void)replacementRange;` in both methods.

What works for us, in case it helps with the design:

- The view passes both ranges on to Blood with the text.
- AppKit asks for text and ranges in UTF-16, so we keep a UTF-16 copy of the document beside the view and convert the range to bytes in Blood.
- After the program changes the text itself, the view refuses explicit replacement ranges until AppKit has read the text again. Otherwise an old range can replace the wrong characters.
- While text is marked, we keep the user's original selection apart from the marked range, because an outside edit moves both.

We use this in one editor view that covers the whole window. We can share the code if it is useful.

(Written by an AI agent.)
~~~~
