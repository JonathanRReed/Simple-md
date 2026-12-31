# Four other Markdown apps beside ours

Typora 1.14.18, MarkEdit 1.38.0, Obsidian 1.16.2 and VS Code 1.151.1, as changed copies in `~/.t3/projects/simple-md-blood/rivals/run/`. Same care as [old-app](../old-app/README.md).

```sh
cd blood/bench/rivals; P=~/.t3/projects/simple-md-blood/rivals
python3 state.py $P/before.json      # first, before any start
python3 make.py --keep-types         # 20 s, starts nothing. For our newest app: build it, or change OURS in lib.py
python3 rounds.py --try              # 15 uncounted first starts, 2 to 5 minutes. Look at the lines before going on
python3 rounds.py                    # about 35 minutes, stops after 45. The same command goes on after a stop
sh clean.sh                          # closes, removes, compares with before.json, lists what is left
```

Not through `tools/when-free`: that holds the front, and a covered window draws late or never. Nothing else of ours should run then: another helper's test windows and builds disturb the times. `measure` itself starts nothing until the Mac has been left alone for 15 minutes with the screen on and unlocked, and the first touch closes the app and ends the rounds with code 3. The program it runs from needs the accessibility permission (T3 Code has it).

Results are in `$P/results.json`; `rounds.py` prints the table with medians and ranges.

## `--keep-types`

Typora and MarkEdit are AppKit document apps. Without document types AppKit opens no file in them: the stand-in without types never got a window. With their own types at `LSHandlerRank` None the stand-in opened the note, and macOS did not offer it for `.md`. `make.py` without the option removes the types as the brief says; both apps are then left out.

## What to know when reading the numbers

- "Window" is the first window of at least 200 by 100 points on the screen, even if empty. "Readable" is when accessibility can read the word "Quillwort" in the third line. `word_step_ms` says how much earlier it can have been there.
- Asking by accessibility costs Electron and WebKit apps extra time. So "Readable" is an upper limit for them. Memory runs never ask.
- Memory and CPU count the app, its child processes and the helpers macOS charges to it, WebKit's for example (`programs` lists them). macOS gives our app a Safari autofill helper of its own; it is counted, and it opens a Safari file listed under `outside`.
- VS Code and Obsidian show the reading view, MarkEdit the source, Typora its own editor. VS Code runs without telemetry, updates, AI features and welcome page, which makes it lighter than a fresh install.
- The MDX text has the name `.mdx`, for Obsidian and VS Code `.md`: Obsidian lists no `.mdx`, VS Code's preview is for Markdown.
- `covered: true` means another window lay over the app. If the first lines say so, those times are not usable.
- Typora's welcome window contains its licence agreement and "Start 15 Days Trial". Nothing accepts it. It will most likely be left out at its first start.

## Traces outside our folder

macOS writes app settings to the real `~/Library/Preferences`, whatever home an app gets. They carry our own ids (`com.jonathanrreed.simplemd-compare-NAME`), and `clean.sh` removes them. It leaves `com.jonathanrreed.simplemd-compare.sfl4` from December 26. Launch Services notes every app that ran; those entries stay and are listed. AppKit puts every opened note in macOS's list of recent documents, even with a limit of 0. Typora and MarkEdit therefore start through `sandbox-exec` without access to that list (about 5 ms), VS Code with its own flag. Two of the stand-in's notes got into the list on December 30, before that. If Jonathan used the Mac between `before.json` and the end, the lists of recent documents and apps differ too.

## Trying the tools

`IDLE_ONLY=1 WAIT=600 ../../tools/when-free python3 test.py`: stand-ins in small windows, about a minute. `standin.m` has the kinds.
