# Markdown measurements on GitHub's Macs

Once the workflow is on `blood`, change just `blood/bench/rivals/RUN` on that branch and push it. Create the file the first time. A UTC timestamp on one line is enough. The Mac jobs skip mixed pushes, empty files and files over 128 bytes.

Four GitHub Macs run in parallel, because one can't finish every app in three hours. `group.py` gives two of them VS Code and Obsidian, the other two MarkEdit, Zettlr, MacDown 3000 and SimpleMD 0.5.0. SimpleMD Blood runs on all four, and each pair gets its own table. Each Mac rotates the start order and makes one warm-up and ten counted rounds. A view adds 33 launches for the first word, 33 for memory and 11 for typing on each Mac. The job saves the data after every launch. It stops starting apps after 170 minutes to leave time for the last launch and uploads within the three-hour job. Incomplete sets get no estimate.

Download `measurements` for each pair's `table.txt` and `results.json`. The JSON includes the commit, machine details, versions, checksums, start order, load and individual samples. For one day you can also get each Mac's raw file and its `pictures-1` to `pictures-4` artifact. Each PNG shows only the measured window, up to 800 pixels wide. The last capture for an app and note replaces the previous one even if the word never appeared.

## What opens

Each Mac builds SimpleMD Blood at the pushed commit. The job checks the publishers' SHA-256 values before unpacking downloads, including [the Mac checksum for SimpleMD 0.5.0](https://github.com/JonathanRReed/Simple-md/releases/download/v0.5.0/SHA256SUMS-mac-arm64). It mounts disk images read-only on the hosted Mac, copies the bundles with `ditto` and detaches the images. It skips images that ask for a licence and requires strict signature verification of every app and its nested code.

Each launch gets a fresh note and profile directory. If the text in `RUN` contains `kept`, each app keeps its profile from the warm-up round on, one per note, so later starts can use what the app stored. Typing leaves unsaved words that an app may open again, so it always starts with an empty profile. Runs on one Mac in use always do that. File caches stay warm between launches. Where the app provides a setting, the job turns off update checks and skips welcome pages. Timing starts just before the launch request. The job records the first uncovered window at least 200 by 100 points across, then the first picture where Vision can read "Sunflower" near the top of the note.

| App | What the first word shows |
| --- | --- |
| SimpleMD Blood | The reading view of a local note. |
| SimpleMD 0.5.0 | The reading view of the same note in Electron. |
| MarkEdit 1.38.0 | The Markdown source. Launch Services sends the sandboxed editor the file URL as it would on a double click. The time includes that handoff. |
| Obsidian 1.16.2 | The reading view inside a vault with a saved workspace. |
| VS Code 1.151.1 | The Markdown preview inside the workbench. Telemetry, AI and the startup editor are off. |
| SimpleMD Blood, Source | The same copy opens the note at line one in Source. |
| VS Code, source | The same copy opens its usual editor with the preview association removed. |
| Zettlr 4.11.1 | The formatted editor. The profile names the current version to skip onboarding and turns off update checks. |
| Zed 1.33.0 | Not downloaded or measured. [Its terms](https://zed.dev/terms) treat performance figures as confidential. |
| MacDown 3000.0.9 | Source beside the preview. The hosted Mac holds the settings a first launch would write, so Help stays closed. The updater is off. |
| MarkText 0.24.0 | Excluded. The [publisher](https://github.com/marktext/marktext/releases/tag/v0.24.0) says the Mac build is unsigned. |

The three notes contain 1,450 bytes of Markdown, 5,000,000 bytes of Markdown and 100,000 bytes of MDX. Obsidian and VS Code get the MDX text under a `.md` name. The bytes match across apps. The first word can appear while the rest of the note is still loading.

The size columns count archive bytes and bytes in regular files inside each bundle. SimpleMD Blood uses a ZIP of that job's build. For Typora we list only the size the publisher reports for its [1.14.18 Mac download](https://downloads.typora.io/mac/Typora-1.14.18.dmg).

## Pictures and memory

The job asks for 60 pictures a second of one window. It records arrival times and keeps compressed grayscale copies up to 1,440 by 960 pixels. Identical consecutive pictures share storage and keep their own times. The limits are 1,600 pictures and 128 MiB of compressed data per run.

The warm-up allows 25 seconds after the window appears. The first counted round uses the warm-up word time to set the capture length. Later rounds use the longest counted word time so far for that app and note. Each capture lasts 1.6 times that time plus 2.5 seconds, with a minimum of 5 and a maximum of 25 seconds.

After capture, Vision checks the last picture, then halves the search interval until it finds the first picture with the word. This assumes the word stays visible. A separate picture verifies that the note stayed open. The word step measures the gap since the preceding picture, or since the window appeared for the first picture. If the Mac can't capture pictures, the job times when the app exposes the word through accessibility. This can happen before or after it appears. Both Macs must use the same method for the table.

Memory runs never use accessibility. The job waits for the window and for that round's first word time to pass, then waits three more seconds. It adds up the physical footprint in MiB of the app, its children and helpers macOS assigns to it. It samples their CPU time every half second for ten seconds. Short-lived helpers can exit between samples. If pictures are available, the job checks for the word after the CPU measurement.

## Typing

A separate launch opens the 5 MB note for each round. Both SimpleMD versions switch to Source. MarkEdit, Obsidian and VS Code open the source editor directly. Once the heading is visible, the job uses Find and checks that the selected line reads "Meadow". Its last letter ends at byte 2,500,000. Vision locates that line before typing begins.

The job posts 60 lowercase x keys to the app, one at a time. Each timer starts at key down and ends when the first picture arrives with a change on that line or its continuation. The job ignores a blinking caret and waits for 80 ms of quiet between letters. It checks the finished text at the same byte offset. Other changes in the same strip can affect the timing.

The table gives the median and 95th percentile of the 600 counted key times on each Mac beside the same figures for the gaps between pictures. Brackets give the range of the ten individual round estimates. If the Mac can't post keys, the location or text check fails, or the 95th percentile of picture gaps exceeds 50 ms, the timing stays blank with a reason. The raw samples stay in the JSON. A round that ends without a timing, for example because a notification took the focus, is tried up to twice more. The JSON keeps the failed tries.

## Reading the table

The job never clicks or answers a question. A sign-in, licence or other prompt excludes the app. Each Mac reports its own median and range for completed runs. Ratios divide the app's value by SimpleMD Blood's value on the same Mac. The table says "agree" only when the two ranges are separate on each Mac and point the same way on both. Sizes use one observation per Mac. Missing measurements and zero denominators have no ratio. Picture gaps describe the Mac's sampling rate and have no app ratio.

## Warm-up

One warm-up didn't remove all the delay in the first counted round. We compared that round with the median of rounds two through ten on each Mac.

In the first run, SimpleMD Blood took longer in round one to show both the window and the first word on the small and 5 MB notes. For the small note, the window took 677 ms against a median of 485 ms on one Mac and 664 ms against 378 ms on the other. On MDX both times were shorter in round one.

VS Code took longer to show its window in round one on all three notes on both Macs. Its first word took longer on the 5 MB and MDX notes. The Macs differed on the small note. Neither Mac could unpack MarkEdit or Obsidian in that run. We keep all ten counted rounds.

In the second run, MarkEdit had one uncovered window on each note on both Macs. Each recorded over 1,100 pictures per note, but the word never registered. The JSON kept only the counts. We couldn't tell whether the note opened. Obsidian failed signature verification after extraction, before launch.

## Local checks

From this folder, run `python3 -B check.py`, `python3 -B check_rounds.py` and `python3 -B check_paths.py` with PyYAML available. On a Mac, `../../tools/light ./check-native` draws the stand-in text in memory and checks picture times, the search, thumbnails and typing changes without opening a window. Run `python3 -B check_local.py` to test interruption and cleanup on generated data.

## Scrolling on a 120 Hz Mac

The recorder watches a moving pattern for five seconds. If it misses 12 of the 600 refreshes, the run has no scrolling results. The hosted jobs skip scrolling.

The Mac opens the 5 MB note in the same view as the opening test. It waits five seconds after the estimated opening time, checks the heading, then sends 600 downward wheel events to that process at 120 per second. Each moves 40 points. The target is the window center, or the center of the left pane in MacDown.

Each frame records elapsed milliseconds, movement and whether the area looks empty. The recorder samples every other pixel in the middle half of the window height across a third of its width. A change of 35 brightness levels in at least 0.2% of samples counts as movement. Fewer than 0.1% of neighboring samples that far apart counts as empty. A refresh without a new frame repeats the previous picture. The results give the share of still and empty refreshes and the longest run of still refreshes in milliseconds. A very sparse page can look empty by this rule.

## Check the home folder first

Change only `blood/bench/rivals/APART` on `blood`. One hosted Mac creates sample files in the usual app folders and opens the small note once per view. The `windows` artifact holds the final pictures. In `apart/apart.json`, each entry lists the files that changed in the home folder and the paths seen open during that launch. The app copies in it are encrypted for the holder of the key to `apart.pub`, since not every app may be passed on. `apart.unseal(folder, key)` unpacks them. Both artifacts expire after one day.

MarkEdit, Obsidian and MacDown 3000 bring their own Finder preview, which macOS registers on the first start. If the text in `APART` contains `previews`, the job runs `extensions.py` instead. It installs SimpleMD 0.5.0, starts the three apps, takes their previews out again and compares the registered previews and the default app for Markdown files with the state before, also after the copies are deleted. `local.py run` starts such an app only with `--previews`, and takes its preview out at the end of each run. `--only` names the apps of a run.

The file trace covers the whole Mac. Other processes can open files during the same interval. The job checks that it saw a known file open at both ends of each launch. It also checks the app and its helpers for files still open at the end. The job also puts the changed files back the way the local runner does and looks again ten seconds later. A small note can't prove that every other operation will stay inside the test folder.

## One Mac

Use the unpacked `apart` artifact from the same scripts. Choose a short, empty folder for the measurements so the apps can create their sockets. Preparation downloads the VS Code ZIP directly. The run command copies the shipping SimpleMD Blood you supply and checks signatures again. Apps distributed as disk images come from the hosted Mac as tar files. An app may add files of its own. Its recent list, its settings file and the shared recent list are copied to `--copies` at the start of each run, put back after every launch and compared by hash. If that fails, the run ends. An app that changes anything else already on this Mac, or opens a file from the documents or a real profile, is left out.

```sh
python3 -B local.py state before.json
python3 -B local.py prepare DIR --apart apart
python3 -B local.py run DIR --minutes 180 --app "/path/to/SimpleMD Blood.app" --copies COPIES
python3 -B local.py clean DIR
python3 -B local.py state before.json
```

The Mac needs power, an unlocked display, permission to capture windows and permission to post events. The idle check at `~/.t3/projects/simple-md-blood/compare-3/quiet` must report 15 minutes without input. Input stops the run. Repeat the run command on the same boot to resume at the interrupted launch. Each view has one warm-up round and ten counted rounds on the two Markdown notes. Only complete sets enter the summary in `DIR/local.json`. The typing test skips a nonempty clipboard. The runner doesn't start while one of the apps is already open.

Run the state command once to save a baseline and again to list differences. The runner also saves its own before and after inventories. It records only metadata for protected profiles, without opening them. Cleanup unregisters the test copies. It removes a file only when it is new and still matches the after inventory. macOS protects sandbox containers, so MarkEdit's stays and is listed. It leaves the results and app copies in DIR.

## A night on a Mac in use

`night.sh DIR APP CHECKED` runs two sets of openings and memory, the film diary, the window checks of one version, then scrolling. It waits for 15 quiet minutes, stops at the first key, click or movement, and goes on where it was when called again. Typing stays out of this run.

`local.py prepare` runs `~/.t3/projects/simplemd-film/app/notes/today/five-mb` to write `DIR/diary.md`. It checks the heading and the 5,000,000 bytes and records the SHA-256. It copies the film's isolated 0.5.0 from `~/.t3/projects/simple-md-blood/compare-3/copy/SimpleMD.app` to `DIR/compare/SimpleMD Compare.app`. The renamed Electron program uses `DIR/compare/profile/h/data`. Between starts its profile stays in `DIR/compare/kept-diary`. Updates, login items and system recents are off for this copy.

The diary set draws the order of the two reading views for each round from a saved seed. Both apps must finish a warm-up and ten rounds. Vision looks for "Today". Run `python3 -B report.py DIR/diary.json` for the film table. The scorecard still uses "Sunflower".

Run `python3 -B check_diary.py` for the windowless checks. On a disposable hosted Mac, `./rehearse --diary` runs the diary alone with two stand-ins and a generated note. A push that changes only `REHEARSAL` tries the whole night with short calls, ten rounds of the stand-ins and one round of the other apps.
