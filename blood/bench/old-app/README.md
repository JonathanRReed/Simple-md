# SimpleMD Blood beside SimpleMD 0.5.0

2026-12-26, M4 Pro, macOS 27.4, both apps in turn, only while nobody used the Mac. Load 5 to 17.

| | Blood | 0.5.0 | |
| --- | ---: | ---: | --- |
| Launch to readable, 1.3 KB file | 175 ms (145 to 223) | 475 ms (383 to 686) | 20 pairs |
| Launch to readable, 5 MB file | 140 ms | 391 ms | 3 pairs |
| Launch to readable, 20 MB file | 143 ms | 407 ms | 3 pairs |
| Launch to first of ten files | 240 ms | 421 ms | 3 pairs |
| Memory, one file | 46 MiB | 203 MiB | 20 pairs |
| Memory, ten files | 75 MiB | 268 MiB | 3 each, Blood measured again after the tab fix (179 before) |
| Memory, 5 MB file | 65 MiB | 744 MiB | 3 pairs |
| Memory, 20 MB file | 104 MiB | 906 MiB | 3 pairs |
| Work per typed letter, p95 | at most 0.47 ms, 5 MB file | 1.2 to 1.5 ms, 100,000 characters | 600 letters, not the same file |
| App size | 3.7 MB | 274 MB | |

## December 27

Same method, load 8 to 13. The start used a build with timing marks (7d6239be and later work), the memory the app of 016e2bac.

| | Blood | 0.5.0 | |
| --- | ---: | ---: | --- |
| Launch to readable, small file | 159 ms (139 to 267) | 474 ms (402 to 836) | 10 pairs |
| Launch to readable, 5 MB file | 178 ms | 515 ms | 3 pairs |
| Memory, small file, 4 s after opening | 54 MiB, peak 169 while opening | 191 MiB | 2 and 10 runs |
| Memory, 5 MB file | 68 MiB, peak 183 | 698 MiB | 2 and 3 runs |
| Memory with `SIMPLEMD_BLOOD_DRAW=cpu` | 45 MiB small, 59 for 5 MB, no higher peak | | 2 runs each |
| App size | 6.0 MB | 274 MB | |

Blood's memory was read from the app without marks, at its own window driver, not in the paired runs.

Correction: "ten files" means opened, without switching through them. After every one of ten native tabs has been shown, Blood needs 168 to 178 MiB ([how](../../pkg/paint/NUMBERS.md#ten-native-tabs)). The old app has not been measured that way.

Medians. Memory is the footprint macOS charges, all processes together, 2 to 6 s after the first readable page.

How 0.5.0 ran, and what that means:
- A copy of the installed app: engine, app.asar and resources byte for byte the same. The program was renamed to `Electron`,
  given its own bundle id and signed again, so that its built-in test mode keeps it out of Jonathan's profile.
- The test mode switches off the updater, the login item, the system's recent list, and the command line server.
- It got a used profile: its first start of each kind isn't counted. That helps it.
- "Readable" is its own marker, which it sends up to two frames after the text is there. At 120 Hz that costs it up to 17 ms.
- Blood ran with timing marks built in and its window behind the others. It counts until the graphics chip has finished the page.
- The typing numbers are each app's own work for one letter without the wait for the screen. The old one leaves out its layout and paint.

Not compared: scrolling, warm open, battery, typing from key to light.

Nothing of Jonathan's changed: the installed app, its settings, the recent list, Quick Look and the default apps were
compared before and after every piece with `state.py`. The scripts expect a folder `old-app/compare` in the project.
