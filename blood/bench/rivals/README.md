# Markdown measurements on two Macs

Once the workflow is on `blood`, change just `blood/bench/rivals/RUN` on that branch and push it. Create the file the first time. A UTC timestamp on one line is enough. The Mac jobs skip mixed pushes, empty files and files over 128 bytes.

Allow about an hour if all four apps open the notes. The Macs run in parallel. Each has 132 memory runs with 18 seconds of waiting apiece, or about 40 minutes before launch times, the separate reading runs and the build. Each job stops after 150 minutes.

Download the `measurements` artifact for `table.txt` and `results.json`. The JSON includes the source commit, machine details, versions, archive checksums, note checksums, start order, load and individual samples. Each Mac's input to the table stays available for one day.

## What runs

Each Mac builds SimpleMD Blood at the pushed commit. It checks the publishers' SHA-256 values before unpacking MarkEdit 1.38.0, Obsidian 1.16.2 and VS Code 1.151.1. It verifies the app signatures and runs the original executables. The size columns count archive bytes and the total bytes in regular files inside each bundle. For SimpleMD Blood the archive is a ZIP of that job's build. For Typora we list only the size the publisher reports for its [1.14.18 Mac download](https://downloads.typora.io/mac/Typora-1.14.18.dmg).

Every launch gets a new home and profile. SimpleMD Blood opens a local note. MarkEdit opens the source. Obsidian opens a vault and restores its workspace in reading view. VS Code starts its workbench and Markdown preview extension with updates, telemetry, AI and welcome pages off. Obsidian and VS Code get the MDX text under a `.md` name. The note bytes match across apps.

## What counts

Each Mac rotates the start order and runs a warm-up and ten rounds for each note and measurement. The notes contain 1,450 bytes of Markdown, 5,000,000 bytes of Markdown and 100,000 bytes of MDX.

Window time starts at process launch and ends at the first visible window at least 200 by 100 points across. For reading time, Vision looks for the first word, "Sunflower", in pictures of that app's window. The timer uses the capture time. The pictures stay in memory. If screen capture is unavailable, the whole job uses accessibility for reading. Both Macs must use the same method. The sampling interval appears as `word_step_ms`.

Memory runs never ask for accessibility. They wait eight seconds after recognizing the word or, without pictures, after the later of window appearance and the longest reading time observed so far for that app and note. The measurement adds up the physical footprint in MiB of the app, its children and helpers macOS assigns to it. Over the next ten seconds it samples their processor time every half second. Short-lived helpers can exit between samples.

The tool clicks nothing. A detected question, sign-in or licence prompt excludes the app. If a note never opens or the word stays unreadable, the table gives the reason for that note. Each Mac reports its median and range separately. The last rows subtract SimpleMD Blood's numbers on each Mac and show a difference only when both have the same sign.

## Local checks

From this folder, run `python3 -B check.py`, `python3 -B check_rounds.py` and `python3 -B check_paths.py` with PyYAML available. On a Mac, `../../tools/light ./check-native` checks the stand-in text without a window. The app launches and downloads require a GitHub-hosted Mac.
