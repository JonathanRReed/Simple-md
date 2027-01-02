# How we compare Markdown apps on a Mac

We compare SimpleMD 0.6.0 with five other apps on an Apple silicon Mac. Each opens the same two Markdown notes, one with 1,450 bytes and one with 5,000,000 bytes.

| App | What's on screen when we count the first word |
| --- | --- |
| SimpleMD 0.6.0 | We test the reading view and, separately, Source at line one. |
| VS Code 1.151.1 | We test the usual source editor and the Markdown preview, which needs a setting. We turn off the welcome page, AI, telemetry and updates. |
| Obsidian 1.16.2 | A saved workspace opens the note in reading view inside a vault. |
| MarkEdit 1.38.0 | macOS opens the file in the source editor as it would on a double click. |
| Zettlr 4.11.1 | The formatted editor opens with the introduction and update check off. |
| MacDown 3000.0.9 | Source and preview open side by side. Either pane can show the heading first. |
| SimpleMD 0.5.0 | We list our earlier app separately in reading view. |

[Zed isn't in it, because its terms treat performance figures as confidential.](https://zed.dev/terms) We leave out [MarkText 0.24.0](https://github.com/marktext/marktext/releases/tag/v0.24.0) because its Mac build is unsigned.

We exclude Typora, iA Writer, Ulysses and Bear as paid apps. Editorio and Clearly Markdown require a Mac App Store account. Notepad comes with Windows.

## Opening

The [recorder](measure.m) starts before launch. The clock starts when we ask the app to open the note. As soon as we find its window, the recorder switches to it.

Apple's Vision reads the pictures afterward. It finds "Sunflower by the water" above "A flower grows" in the last picture, then looks for the heading in earlier pictures. The heading alone counts in that spot, even while the rest of the note loads. A copy in the file path doesn't count.

We give a [range of possible opening times](pictures.inc) for each start.

* The earliest is the time of the preceding picture without the heading, or the last check without a window, whichever came later. If the first picture already shows the heading, we use that last check, or zero if the window was there on our first look.
* The latest is the display time of the first picture with the heading. If macOS dates that picture before the recorder switched windows, we use its arrival time.

We keep both times and the gap in milliseconds for each start. The [report](report.py) gives the median and range of each time, plus the median and largest gap from the last check without a window to the first picture.

We compare our latest times with the other app's earliest, before rounding. To win, our median must be at least 20% and 50 ms lower, and our slowest round must beat their fastest. If their median beats ours by both amounts, we lose even if the ranges overlap. Other complete comparisons are ties.

A win or tie needs every whole round of the set on both sides, at least five. A loss can count from three shared rounds. We need a win on every Mac and, against VS Code, in both its views. A loss on any Mac or against either view counts. We only say our reading view opens notes faster if it wins on both notes.

## Memory

On a separate start, we add up the physical memory macOS charges to the app, its helpers and all the processes they started. Starting three seconds after we see the window, we sample about twice a second.

We take the first reading after the same processes together average under 5% of one CPU core for at least two seconds. A picture taken just after the reading must show the heading. If it doesn't, we wait for another quiet interval.

If the app is still busy 30 seconds after the window appears, we keep the reading and mark it "not settled". If the heading is still missing, there's no result. We also keep the first reading, three seconds after the window appears. The same rules for winning apply, with limits of 20% and 20 MiB. A claim about memory also needs both notes.

## Size

Download size is the number of bytes in the official disk image for Apple silicon, or the ZIP for VS Code. Our signed disk image needs a separate count. The ZIP built on GitHub doesn't qualify. Installed size adds up the bytes in regular files inside the app, skipping symbolic links. For either size, a win takes at least 10% fewer bytes.

## How we keep it fair

We run app copies one at a time. Each view keeps a data folder per note from warm-up onward, so it can reuse what it saved. Before each start we write the same [note](lib.py) and leave the Mac's file cache alone.

Opening and memory come first, against VS Code, Zettlr, Obsidian and MarkEdit in one set and MacDown 3000 in another. Next, both versions of SimpleMD open a separate 5,000,000-byte diary headed "Today" in reading view.

Each set has one warm-up and then the counted rounds. We planned ten for each. A time set beforehand could end a set early, and then only its whole rounds count, the same number for every app. VS Code, Obsidian, Zettlr, MarkEdit and the diary have ten. MacDown 3000 has seven. After warm-up we [save the order](local.py) for each note and measurement. Each view that passed takes each position equally often, as far as the number of rounds allows. With seven views, for example, each goes first once or twice. The log shows the actual counts if a view drops out.

For the diary we draw the order for each pair of rounds and reverse it in the second, so each app leads five times. SimpleMD 0.5.0 was still busy after 30 seconds in every round, so for the diary we give both versions' memory three seconds after the window appeared. We chose that after seeing the results, and it makes the gap smaller.

Before starting or resuming, we wait for 15 minutes without input and a one-minute load average under 12 on the 14-core Mac. We record the load at each launch. For close calls we check rounds with a median load under 6 separately. If the answer changes, we repeat the measurement.

Only complete rounds count. If someone uses the Mac or the run stops, the partial round stays in the raw data and everyone starts that round over.

If our recorder or process list fails before we get a value, we try that start up to twice more. The report lists each failed attempt and its cause. We keep any value already measured. Three tool failures or one app failure end just that measurement for that view and note. If we detect a dialog or access to a private file, we stop further starts of that app and keep completed measurements.

### Checking the measurements

Before the run we [check the recorder](check_recorder.py) on a GitHub Mac. A test window draws the heading after 50, 200 and 1,000 ms, three times each after warm-up. If the window's own clock shows it drew more than two refreshes late, we log the attempt and try up to twice more.

If the heading is in the first picture, we allow at most 100 ms since the last check without a window. Otherwise we allow two refreshes plus 5 ms. For memory we allow 5 MiB either way when the app or a helper holds an extra 200 MiB and when the app frees half.

For a [check by eye](eye.py), a second recorder filmed the whole screen with a clock during 24 starts, three each for seven views and a test window. An independent reader went through the pictures twice without knowing the tool's times. The reader marked the last picture without the heading and the first with it. We allowed up to 34 ms between that interval and the tool's.

## What we got on January 1, 2027

The [report](results/report.txt) and every start are in [results](results). By the rules above, SimpleMD lost to none of the five apps in opening, memory or size. Opening the small note was too close to call with MacDown 3000. Memory with the 5,000,000-byte note has no result for VS Code's preview and MacDown 3000, because our tool couldn't read the list of their helper programs in three tries.

### The app we measured and the app you download

We measured the signed Mac app from commit [`e202de0e`](https://github.com/JonathanRReed/Simple-md/commit/e202de0e5077a87e6340addb8fe02a9be837608c). The Windows and Linux files you download are built from commit [`1c2a1f3f`](https://github.com/JonathanRReed/Simple-md/commit/1c2a1f3f269006c899a4797bab914bbadc456266). The Mac file comes from [`a3b24fa9`](https://github.com/JonathanRReed/Simple-md/commit/a3b24fa92030394d4e3a89d519e29a5454af72a3), which adds one repair that only concerns the Mac app. Every Mac result for SimpleMD on this page comes from the file we measured, except the right column below.

Four things changed in the Mac app in between. Command+Up and Command+Down now move the cursor, where they only scrolled before. After you close a dialog or a window you can go on typing without a click. When you open a note from Finder and SimpleMD brings back several notes from last time, they all show at once, where macOS used to hold windows back for about five seconds. The app also got its final name and version number, SimpleMD 0.6.0.

On January 2 we started the two files in turns, 12 times each with each note, on the same Mac. We decided beforehand that the two middle values may differ by 2 percent or by the spread of the middle half of the first file's starts, whichever is more.

| Middle value | File we measured | File you download |
| --- | ---: | ---: |
| Opening the small note | 413 ms | 396 ms |
| Opening the 5,000,000-byte note | 438 ms | 416 ms |
| Memory 3 s after the window, small note | 53.7 MB | 53.6 MB |
| Memory once settled, small note | 53.5 MB | 53.4 MB |
| Memory 3 s after the window, 5,000,000-byte note | 80.7 MB | 80.3 MB |
| Memory once settled, 5,000,000-byte note | 80.5 MB | 79.9 MB |

One MB here is 1,000,000 bytes. The raw files count in MiB, which is 1,048,576 bytes. One memory start of the first file has no value, because our tool couldn't read the list of programs.

All six pairs were within the rule, so the published numbers stay those of the file we measured. Both files opened more slowly here than in the published run and we don't know why, so compare these times only with each other. The installed size went from 5,812,306 to 5,812,518 bytes and the download from 2,458,381 to 2,461,030 bytes.

We had made the same comparison twice before, with versions that were never published. Earlier on January 2 all six pairs were within the rule too. On January 1 the newer version opened the small note in 373 ms and the measured file took 388 ms, which was outside the rule. We don't know why, and we didn't use that result anywhere. Every start of all three comparisons is in [download.json](results/download.json).

## Typing

We don't compare typing speed. The test can mistake another change on the line for a new letter, and the gap between pictures can hide small differences in typing delay.

## How to run it again

### On GitHub's Macs

On the `blood` branch, change just one of these files in this folder and push it. A new timestamp is enough. The file must be 1 to 128 bytes.

* `RUN` compares apps on two pairs of virtual Macs. Include `kept` to reuse data folders instead of starting fresh. This job also tries typing and a 100,000-byte MDX note. Only typing gets retries here. Download `measurements` for the tables and raw data.
* `APART` checks which files the apps open and change. Download `apart` and `windows` within a day.
* `REHEARSAL` checks the known answers and tries a short run with stand-ins for the diary.
* `EYE` saves the screen recordings in `movies`. Read those before opening `tool` for the recorded times.

### On one Mac

The full run needs files outside this repository. Unpack the `apart` copies with [apart.unseal](apart.py) and the private key matching [apart.pub](apart.pub). You'll also need the [diary generator and isolated SimpleMD 0.5.0 copy](diary.py), the compiled [idle check](quiet.m) and the local queue for window checks.

Use the same scripts as the home folder check. Close the apps and leave the Mac plugged in and unlocked with permission to record the screen. From this folder, set `DIR` to a short absolute path for an empty folder and `APP` to the path of the signed SimpleMD app.

```sh
python3 -B local.py prepare "$DIR" --apart apart
LOAD=12 ./night.sh "$DIR" "$APP" "$(cd ../.. && pwd)"
python3 -B report.py "$DIR"
```

If [night.sh](night.sh) asks for another call, repeat the middle command without restarting the Mac. Once it prints `NIGHT DONE`, the last command checks the saved rounds and prints the tables.
