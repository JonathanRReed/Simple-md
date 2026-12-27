# Problems met in Blood 0.0.23

Local notes. Nothing here has been reported. Each entry: what happens, the smallest example, what we do instead.

## Desktop multiline editing

In 0.0.23, mount a pane and put `v.editor("source", "Markdown", book, pane)`
inside `v.scroll`. Focus the field and send `.Commit { text: "x" }` to
`Scene.input_with`. The automatic field edit path accepts only `.SingleLine`.
The same guard in `pkg/ui/slab/field.blood` skips the caret, selection and
IME rectangle. The application must call `Scene.edit_document` itself.
One field has one style. See `spikes/editor/main.blood` for the adapter and
`surface.blood` for an alternative with styled runs.

## macOS text replacement and limits

Call `insertText:@"é" replacementRange:NSMakeRange(0, 1)` with the caret
at the end of "abc". The host sends only the committed text. The application
cannot tell that the input method wanted to replace "a". Both this method
and `setMarkedText:selectedRange:replacementRange:` discard the range in
`pkg/ui/mac/shell_mac.m`. The substring method returns only marked text.
A client that needs reconversion must supply its own document range bridge.

A single commit of 1,024 ASCII bytes exceeds the 1,023 byte payload in
`ui_ime.h`. The host also has 16 outstanding commit slots. There is no
overflow event to tell the editor about a lost suffix or commit. These
limits come from source inspection. Route long input through a lossless
bridge and test the boundaries before using this path for user documents.
## Reader gaps in 0.0.23

These are package limits. The page spike did not find a compiler or Metal crash.

* `md.to_html_with("# A", md.Options.gfm())` gives `<h1>A</h1>`. GitHub needs a slug and collision handling. Supply that per document.
* In the same call, `"X[^1]\n\n[^1]: a note"` leaves both markers in paragraphs. `"> [!NOTE]\n> X"` keeps the marker inside an ordinary quote. `r"$x$"` stays literal. The spike recognizes one sample form of each outside the parser. A complete reader needs extensions before inline parsing, including a definition index and delimiter handling.
* `"<kbd>X</kbd>"` becomes escaped text with safe defaults. Passing arbitrary raw HTML through would also relax URL checks. The native app needs a sanitizer, allowed element layout and resource policy.
* `mermaid.parse("classDiagram\nclass A")` has no class diagram implementation. Keep source visible for unsupported types. `syntax.lang_from_name("go")` chooses plain text. See the inventories in `spikes/page/RESULT.md`.
## Desktop secondary clicks and the two-window wait

Attach `v.on_input` to a label and right-click it in a standard Mac window.
No `Down` reaches the handler. This is a documented limit. In
`pkg/ui/mac/shell_mac.m`, the right-button branch calls `[NSApp sendEvent:e]`
without enqueuing `EV_DOWN`. The menu spike uses an app-local event monitor
and looks up the presented node rectangle in Blood.

Declare two `sh.window` entries with no timers and one `sh.fd`. Even with
`r.set_idle_wait_ms(60000)`, `compute_wait_ms` in `pkg/ui/app/runner.blood`
caps the wait at `ACTIVE_WAIT_MS` (16 ms). This is deliberate. An FD wake
avoids a menu polling timer but cannot remove the runner's own periodic wake.

## macOS menu lookup

After opening a standard window, `[NSApp.mainMenu itemWithTitle:@"Edit"]`
returned nil here. The top items created by `build_native_menus` all had
the title `NSMenuItem`. Their submenus had the intended titles. In the
spike, copying `item.submenu.title` to each top item's `title` let the
driver find Edit and preserved the original responder actions.

## Borrowing a `Shared` out of a `Vec` inside a nested closure

`check` accepts this, but `test` and `build` refuse it with "BIR ownership rule
LinearAtExit: linear value left unconsumed at function exit".

```blood
struct Page { cells: Vec<u64> }

fn lend(pages: Shared<Vec<Shared<Page>>>, i: u64, f: |[u64]| -> ()) {
    Shared.with(pages) { all =>
        Shared.with(all[i]) { page => f(page.cells) }
    }
}
```

It only happens when the inner closure calls a closure parameter. Taking a view
of the list first works: `let list: [Shared<Page>] = all.view_linear()`, then
`Shared.with(list[i])`. `pkg/text/nodes.blood` does that.

## `std.simd` helpers that aren't intrinsics are not inlined

In a release build with `--opt 3`, `m.select_u8(1, 0)` and `v.in_range(0x80, 0xBF)`
on 16 lanes stay function calls that pass vectors through memory. Counting line
breaks and characters in 5 MB took 1.4 ms with them and 0.24 ms without. Use
`std.simd.u8x16.select`, `splat` and the operators, which are intrinsics.
`pkg/text/scan.blood` does that.

## A linear value can't be borrowed into a `fork`

```blood
linear struct Snapshot { rev: u64 }

fn both(s: Snapshot) needs { std.tasks.Tasks } {
    scope { let a = fork { s.rev }; let _ = std.tasks.Task.join_ok(move a) }
}
```

`check` refuses this with `worker_violation`, although the scope ends before
`s` does, and moving a `share()` of it in is refused too. The way through is a
`std.sync.Channel`, which may be borrowed: put one share per job in, close it
and let every worker take jobs out until it is empty.
`pkg/markdown/parallel.blood` does that, and gets work stealing with it.

## A small workspace beside a large one

`blood test` loads the whole workspace even to run one test. A smaller
`workspace.blood` in a package folder doesn't help when the package has a
`.Path` dependency beside it: a member must be inside the folder of the
workspace, and a symbolic link to it is refused ("a package path is a real
directory inside the checkout"). `pkg/markdown/alone` mirrors the two packages
into a folder of their own with `rsync` and runs the compiler there.

## Seeded tests don't show what was compared

In `test "x" (seed: u64) { assert f(seed) == "" }` a failure under `--release
--engine native` names the seed and the line, not the two sides, when one of
them is a call. Return a text that says what is wrong and print it with
`std.sys.Stdio.eprintln` before the `assert`.

## Private associated functions in other files of a package

Files of one package share their `priv` functions, except for
`priv fn Type.name(...)`: `x.name()` from another file gives `dot_call: no method`,
and `Type.name(x)` gives `trait_impl`.
Write `priv fn name(t: Type, ...)` instead.

## Checking a dependency's tests in the app mirror

With Blood 0.0.23, `app/alone check session` rejected 15 test definitions
at caa6ea0. The first refusal was the provider in
`pkg/session/actions_tests.blood` line 4. The diagnostic says the package
cannot provide store.Native without FFI. The session dependency on store
already declares allow_ffi. Running `./alone check session` and
`./alone lint session` from pkg/session succeeded on the same source.
Use the session mirror for its tests and the app mirror for the app.
The difference between the two workspace layouts remains unexplained.

## Tuple field defaults

The release build rejects a tuple default such as
`struct Range { ends: (u64,u64) = (0,0) }` when constructing `Range {}`.
The compiler reports `field_default`. Pass `ends:(0,0)` to the constructor instead.
