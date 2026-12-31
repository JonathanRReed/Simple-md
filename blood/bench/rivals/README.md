# Markdown measurements on two Macs

Once the workflow is on `blood`, change just `blood/bench/rivals/RUN` on that branch and push it. Create the file the first time. A UTC timestamp on one line is enough. The Mac jobs skip mixed pushes, empty files and files over 128 bytes.

The Macs run in parallel. With all four apps, each Mac spends 88 minutes on 132 picture runs of 22 seconds each and 132 memory runs with 18 seconds of waiting each. Allow time for the build, launches and text recognition too. After 170 minutes, the Mac finishes the current launch and uploads its results before the 180-minute job limit.

Download the `measurements` artifact for `table.txt` and `results.json`. The JSON includes the source commit, machine details, versions, archive checksums, note checksums, start order, load and individual samples. Each Mac's input to the table stays available for one day. If the Macs use different reading methods, the JSON explains why there's no table.

## What runs

Each Mac checks that 7zz lists DMG, HFS and APFS support before it builds SimpleMD Blood at the pushed commit. It checks the publishers' SHA-256 values before unpacking MarkEdit 1.38.0, Obsidian 1.16.2 and VS Code 1.151.1. It verifies the app signatures and runs the original executables. The size columns count archive bytes and the total bytes in regular files inside each bundle. For SimpleMD Blood the archive is a ZIP of that job's build. For Typora we list only the size the publisher reports for its [1.14.18 Mac download](https://downloads.typora.io/mac/Typora-1.14.18.dmg).

Every launch gets a new home and profile. The Mac keeps its file caches between launches. SimpleMD Blood opens a local note. MarkEdit opens the source. Obsidian opens a vault and restores its workspace in reading view. VS Code starts its workbench with Markdown preview selected and updates, telemetry, AI and welcome pages off. Obsidian and VS Code get the MDX text under a `.md` name. The note bytes match across apps.

## What counts

Each Mac rotates the start order and runs a warm-up and ten rounds for each note and measurement. The notes contain 1,450 bytes of Markdown, 5,000,000 bytes of Markdown and 100,000 bytes of MDX.

Window time starts just before process launch and ends at the first uncovered window at least 200 by 100 points across. For the next 22 seconds the job asks for up to 60 pictures a second of that window. It records when each picture arrives and keeps compressed grayscale copies in memory. Each picture fits within 1,440 by 960 pixels. The job skips the app if a run would store more than 1,600 pictures or 128 MiB of compressed data.

Once capture stops, Vision checks the last picture for "Sunflower" and halves the search interval until it finds the first picture with that word. This assumes the word stays visible. A separate picture checks that the note stayed open. The first word alone can't tell us when the whole preview finishes.

The table shows the gap between that first readable picture and the one before it as `Word step ms`. If the first picture already shows the word, the gap starts when the window appeared. We aim for gaps under 50 ms, though the Mac may send fewer pictures when the window hasn't changed. The table gives the median and range of the actual gaps. Each run has its own `word_step_ms` in the JSON.

If screen capture is unavailable, the job checks when the app exposes the word through accessibility. That can happen before or after the text appears. The step then measures the time since the previous check started. Both Macs must use the same method.

Memory runs never ask for accessibility. The job waits for the window to appear and for the longest first word time so far for that app and note to pass. It then waits eight more seconds. The measurement adds up the physical footprint in MiB of the app, its children and helpers macOS assigns to it. Over the next ten seconds it samples their processor time every half second. Short-lived helpers can exit between samples. If pictures are available, the job checks for the word after it finishes measuring CPU time.

The tool clicks nothing. The job skips an app if its download or verification fails, a measurement times out or the app asks a question. That includes sign-in and licence prompts. If a note never opens or the word stays unreadable, the table gives the reason for that note. Each Mac reports its own median and range for each complete set of rounds. The last rows subtract SimpleMD Blood's numbers on each Mac and show a difference only when both have the same sign.

## Warm-up

One warm-up didn't remove all the delay in the first counted round. We compared that round with the median of rounds two through ten on each Mac.

In the first run, SimpleMD Blood took longer in round one to show both the window and the first word on the small and 5 MB notes. For the small note, the window took 677 ms against a median of 485 ms on one Mac and 664 ms against 378 ms on the other. On MDX both times were shorter in round one.

VS Code took longer to show its window in round one on all three notes on both Macs. Its first word took longer on the 5 MB and MDX notes. The Macs differed on the small note. Neither Mac could unpack MarkEdit or Obsidian in that run. We keep all ten counted rounds.

The original reader sometimes went seconds between pictures. Its longest recorded wait between the window and the word was 21,084 ms, so we chose 22 seconds of pictures for every app.

## Local checks

From this folder, run `python3 -B check.py`, `python3 -B check_rounds.py` and `python3 -B check_paths.py` with PyYAML available. On a Mac, `../../tools/light ./check-native` draws the stand-in text in memory and checks the picture times and search without opening a window. The app launches and downloads require a GitHub-hosted Mac.
