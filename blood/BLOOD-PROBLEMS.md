# Problems met in Blood

A running list of what we run into in the Blood language and its packages, so
the finds can help the Blood project too. We build with Blood 0.0.30 since 2027-01-01, with 0.0.29 on the day before, and with 0.0.23 before that.
Last compared with Blood 0.0.25 and the public issues on 2026-12-27.

**Nothing here has been sent.** Jonathan decided on 2026-12-27 to wait until the
app is finished. Then we run every open entry again on the newest Blood, search
the reports again, and choose with Jonathan what to send.
Blood's README welcomes bug reports and ideas as
[issues](https://github.com/anomalyco/blood/issues) and says it takes no outside
pull requests. A fix of ours can only go in as information on an issue.

## Totals

| | Count |
| --- | ---: |
| Problems met | 18 |
| Open | 12 |
| Fixed by Blood since 0.0.23 | 4 |
| Not a problem after all | 2 |
| New, no public report found | 4 |
| Reports and comments ready to send | 3 |
| Sent | 0 |

## The list

"Ran" means our example was run on that version. "Read" means we only read the
source. "Not tried" means neither.

### Open

| # | Problem | Kind | 0.0.25 | Public report | What we can give |
| --- | --- | --- | --- | --- | --- |
| 1 | [`Shared.with` on a `Vec` element inside another `Shared.with`](#1-shared-out-of-a-vec): `check` accepts, `build` refuses | compiler bug | ran | none found | **new report, ready** |
| 2 | [Two open windows wake every 16 ms](#2-two-windows-wake-every-16-ms) | ui bug | read | [#3632](https://github.com/anomalyco/blood/issues/3632) | **comment, ready**: their untested fix works for us |
| 3 | [macOS text replacement range is thrown away](#3-replacement-range) | ui bug | read | [#2937](https://github.com/anomalyco/blood/issues/2937) | **comment, ready**: how our fix is built |
| 4 | [Menu bar items are all titled `NSMenuItem`](#4-menu-titles) | ui bug | read | none found | new report, needs a small runnable example |
| 5 | [`priv fn Type.name` from a sibling file says "no method"](#5-private-associated-functions) | unclear message | ran | [#8910](https://github.com/anomalyco/blood/issues/8910), [#9182](https://github.com/anomalyco/blood/issues/9182) | small comment: the sibling file case |
| 6 | [Tuple as a field default](#6-tuple-defaults) | missing feature | ran | [#5643](https://github.com/anomalyco/blood/issues/5643) | nothing, that report has a full patch |
| 7 | [A small workspace beside a large one](#7-small-workspace) | missing feature | not tried | [#8590](https://github.com/anomalyco/blood/issues/8590) | comment: our use case |
| 8 | [No text field with several lines](#8-text-field-with-several-lines) | missing feature | read | [#9219](https://github.com/anomalyco/blood/issues/9219) | comment: our use case |
| 9 | [Markdown: footnotes, callouts, math](#9-markdown-gaps) | missing feature | read | none found | an idea, once ours is finished |
| 10 | [No Go in `syntax`](#10-no-go) | missing feature | read | none found | an idea |
| 11 | [A linear value can't be borrowed into a `fork`](#11-linear-value-in-a-fork) | by design | ran | not searched further | nothing, the message now explains it |
| 12 | [`check` differs between two workspace layouts](#12-check-in-the-app-mirror) | unexplained | not tried | not searched | needs a small example first |

### Fixed by Blood since 0.0.23

| # | Problem | How we know |
| --- | --- | --- |
| 13 | `std.simd` helpers `in_range` and `select_u8` were not inlined | ran: 64 MB took about 3,500 us against 2,400 us for the plain version in 0.0.23, about equal in 0.0.25 |
| 14 | Right clicks never reached the window | read: `shell_mac.m` in 0.0.25 routes them |
| 15 | Mermaid class diagrams missing | read: `class.blood` is in 0.0.25 |
| 16 | Text commits over 1,023 bytes or more than 16 waiting were cut | read: the buffer and queue grow in the source after 0.0.25, not yet in a release |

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
4. Leave out anything about Jonathan, this Mac's folders or their documents.
5. A possible security hole doesn't go in this file or in a public issue.
   Tell the lead. Blood takes those privately.

Our own changes to Blood's UI package are in [pkg/ui/PATCHES.md](pkg/ui/PATCHES.md).

## Details

### 1. `Shared` out of a `Vec`

`check` accepts this. `test` and `build` refuse it with "BIR ownership rule
LinearAtExit". The full example is in the draft below. It only happens when the
inner closure calls a closure parameter. Taking a view of the list first works:
`let list: [Shared<Page>] = all.view_linear()`, then `Shared.with(list[i])`.
`pkg/text/nodes.blood` does that. Reports with the same rule name but another
expression: #2475, #2476, #5305, #8820.

### 2. Two windows wake every 16 ms

`compute_wait_ms` in `pkg/ui/app/runner.blood` caps the wait at `ACTIVE_WAIT_MS`
as soon as two windows are open, even with `r.set_idle_wait_ms(60000)`. We lift
the cap on macOS. Numbers are in `spikes/host/RESULT.md`.

### 3. Replacement range

`insertText:replacementRange:` and `setMarkedText:selectedRange:replacementRange:`
in `pkg/ui/mac/shell_mac.m` drop the range. Picking é from the accent menu adds
it after the e. The document editor uses our own text client, `MacClient`.

### 4. Menu titles

After opening a standard window, `[NSApp.mainMenu itemWithTitle:@"Edit"]` gives
nil. `build_native_menus` makes the top items with `[[NSMenuItem alloc] init]`
and titles only their submenus, so each top item is called `NSMenuItem`. Copying
`item.submenu.title` to `item.title` solves it.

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

`[check] rejected dot_call: no method .twice on privs.Row`. We write
`priv fn twice(r: Row)` instead.

### 6. Tuple defaults

`struct Range { ends: (u64,u64) = (0,0) }` is refused with `field_default`. We
pass `ends: (0,0)` where the value is made.

### 7. Small workspace

`blood test` loads the whole workspace even for one test. A smaller
`workspace.blood` in a package folder doesn't help when the package has a `.Path`
dependency beside it: a member must be inside the workspace folder, and a
symbolic link is refused ("a package path is a real directory inside the
checkout"). Our `alone` scripts copy the packages they need into a folder of
their own and run the compiler there.

### 8. Text field with several lines

`v.editor` inside `v.scroll` takes focus, but `pkg/ui/slab/field.blood` handles
typing, the caret, selection and the input method rectangle for `.SingleLine`
only. The app has to call `Scene.edit_document` itself. One field has one style.

### 9. Markdown gaps

`md` leaves `[^1]` footnotes, `> [!NOTE]` callouts and `$x$` as plain text. Raw
HTML is escaped or passed through whole, with nothing in between. Our reader is
in `pkg/markdown`.

### 10. No Go

`syntax.lang_from_name("go")` gives plain text.

### 11. Linear value in a `fork`

```blood
linear struct Snapshot { rev: u64 }

fn both(s: Snapshot) needs { std.tasks.Tasks } {
    scope { let a = fork { s.rev }; let _ = std.tasks.Task.join_ok(move a) }
}
```

Refused with `worker_violation`, although the scope ends before `s` does. A
`std.sync.Channel` may be borrowed: put one share per job in, close it, and let
the workers empty it. `pkg/markdown/parallel.blood` does that.

### 12. `check` in the app mirror

In 0.0.23, `app/alone check session` refused 15 tests at caa6ea0, the first at
`pkg/session/actions_tests.blood` line 4: the package cannot provide store.Native
without FFI, although it declares `allow_ffi`. `./alone check session` from
`pkg/session` accepts the same source. We check each package from its own folder.

## Drafts

These use Blood's own report form. None has been sent.

### Draft A: new issue for number 1

Title: `[compiler] Lending an element of a Vec<Shared<T>> inside another Shared.with passes check, then fails lowering with LinearAtExit`

~~~~markdown
**Version**
`blood 0.0.25 (store vintage #e480e909)`. The same on 0.0.23.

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
blood test --release --engine native .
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
Index a view of the list. This passes on 0.0.25:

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
Your possible fix works for us. We run a text editor on `pkg/ui` from 0.0.23 with the limit lifted on macOS only. `runner.blood` in 0.0.25 still has it.

```blood
let shared_queue = std.os.target_os() == OS_MACOS && !r.headless
if !shared_queue && r.live.len() > 1u64 && cap > ui.app.ACTIVE_WAIT_MS {
    cap = ui.app.ACTIVE_WAIT_MS
}
```

With 2 idle windows on macOS arm64, `Runner` went from 60 loop returns in about 1 second to 0. With 1 window it was 0 before and after. That is one short sample each. Events sent to the second window still arrived.

We kept the limit for headless shells, and for other systems because we haven't tested them.

(Written by an AI agent.)
~~~~

### Draft C: comment on #2937

~~~~markdown
We hit this too, in a text editor on 0.0.23. `shell_mac.m` in 0.0.25 still has `(void)replacementRange;` in both methods.

What works for us, in case it helps with the design:

- The view passes both ranges on to Blood with the text.
- AppKit asks for text and ranges in UTF-16, so we keep a UTF-16 copy of the document beside the view and convert the range to bytes in Blood.
- After the program changes the text itself, the view refuses explicit replacement ranges until AppKit has read the text again. Otherwise an old range can replace the wrong characters.
- While text is marked, we keep the user's original selection apart from the marked range, because an outside edit moves both.

This is for one editor view that covers the whole window, not for `v.field`. We can share the code if it is useful.

(Written by an AI agent.)
~~~~
