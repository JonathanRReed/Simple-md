# SimpleMD Blood: rules for everyone who works here

A second SimpleMD, written in Blood, native, for macOS on Apple Silicon first. The Electron app in `../app` stays the main version.

## Limits
- Change only files under `blood/`. `../app` is read-only reference. No web view, JavaScript or Electron.
- Never touch `~/Downloads/Simple-md`, `/Applications/SimpleMD.app`, `~/.config/simplemd`, `~/Library/Application Support/SimpleMD`, `~/.blood`, `~/.t3/projects/bloodshot-lab` or any of Jonathan's documents. Test on copies or generated files.
- Commit locally only. No push, pull request, release, signing or notarizing. Post nothing to the Blood project.
- Names: app "SimpleMD Blood", bundle id `com.jonathanrreed.simplemd-blood`, settings `~/.config/simplemd-blood`, CLI `simplemd-blood`.
- No screen capture and nothing that triggers a macOS permission prompt. Make pictures with `--headless-render`. If a real window is unavoidable, open it for a few seconds and close it.

## Tools
- Compiler: `blood/bloodw`, never a bare `blood`. It pins 0.0.23 and keeps caches in the project folder. Blood's source: `~/.t3/projects/simple-md-blood/blood-src` (read `skills/blood`, `docs/guide`, `pkg/NAME/README.md`). Don't edit it.
- `bloodw test` needs a name (`bloodw test -k 'store.'`) and puts itself in the Mac's queue with 4 GB and 600 s, one test run at a time over all helpers. The compiler loads the whole workspace even to list tests: 1,547 tests took 14 GB. Never call the compiler's `test` directly or through `light`.
- `check` runs directly. A small build or program (1-2 processes, under 2 GB, about a minute) runs with `blood/tools/light CMD`: low priority, one at a time for the whole project, stopped above 2.5 GB or 150 s. Use it to get a program working before it goes to the queue.
- Everything bigger, and every measurement you will quote, goes through the Mac's queue: `~/.local/bin/mac-slot run --project Simple-md-Blood --gb N --limit SECONDS -- CMD`, with limits close to what it really needs. We get one place at a time, so aim for one job under 5 minutes. Never go around the queue or change its order.
- The queue can take many minutes, so submit it as a background job, go on with other work, and put everything you need into one script per turn. Inside it, run independent parts at the same time, at most two compilers at once.
- A script that measures something should finish in about a minute unless a longer run is needed for a reliable number. Never skip a check to save time.
- Disk is tight. Delete your own build output when done. No second toolchain and no Electron download. If you need the old app's renderer, there is one shared copy: `~/.t3/projects/simple-md-blood/old-app` (made from `app/`, installed with `bun install --frozen-lockfile --ignore-scripts`). Never install into `app/`.

## Code
- Nothing in a document ever runs, and no word is ever lost or changed. Saves keep every byte.
- Keep the core (parsing, documents, saving, settings, commands) free of Mac code. Mac code goes in `native/`, thin, with its line count stated.
- Plain names, short functions, tests beside the code as `NAME_tests.blood`.
- Report numbers with the command, file, machine load and number of runs. Say plainly what failed or was not tried.
- Disk is tight. `bloodw` drops old build stores before every command. In scripts build in ONE fixed folder, not a new temporary one each time: each costs 156 MB. Never `blood cache prune`: it also deletes packages in use (`bloodw pkg fetch` brings them back).
- Run every proof that opens a window (`window`, `editor`, `actions`, `picker`, `writer.py`, `open_policy.py`, `start`) through `tools/when-free CMD`, one proof per call. For several use `tools/proofs APP [NAME...]`, which asks again before each one. Started while T3 Code is in front, the test app comes forward and takes the keyboard. `Drive stopped: active 1` means exactly that, not a fault in the app. It also happens when another program quits at that moment; run the proof again.
- Never open an app bundle that contains the Finder preview: macOS registers it at once, and it competes with the installed SimpleMD. `app/build-app` leaves it out, `--unsigned` adds it for `proof/preview`. Check with `pluginkit -m -v -p com.apple.quicklook.preview`.
- No disk images, no `hdiutil` or `diskutil`, no forced eject. On 2026-12-26 a FAT image hung macOS's disk service until a restart. Ask the lead first.
- A Blood bug or gap goes in `BLOOD-PROBLEMS.md` with the smallest example. Follow "Adding a problem" there and correct the totals. Never post to the Blood project.
