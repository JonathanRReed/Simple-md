# Menu spike paused after behavior checks

Branch `t3/blood-risk-c-menu-bar-and-right-click`, tested source `f93f31c`.
The native bar and context menus work in two standard windows without
changes to Blood, swizzling or private API. Blood timers and redraws pause
during synchronous menu tracking. The AppKit tracking timer still fires.
The bridge is 255 lines of Objective-C including the test driver beginning
at line 119, plus 15 header lines.

## Evidence

From this directory, these commands passed using Blood 0.0.23.

```sh
L="$HOME/.t3/projects/simple-md-blood/repo/blood/tools/light"
../../bloodw check
../../bloodw lint
clang -fsyntax-only -std=c23 -fobjc-arc -Wall -Wextra -Werror native/menus.m
"$L" ../../bloodw test menus_tests.blood
"$L" ../../bloodw build menus.main --dev -o build/probe
"$L" build/probe --headless-render build/light.png
"$L" perl -e 'alarm 7; exec @ARGV' build/probe --test
```

Selected output from the light runs follows.

```text
ok: check
ok: 0 lint findings
ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0
passed geometry at 1x
passed geometry at 2x
willFinish delegate=UiAppDelegate openURLs=0
Edit passed
status=1 openURLs=0 fileTypes=1 tabAPI=1 autoTabs=0 share=1 print=1 spellLength=7 dark=NSAppearanceNameDarkAqua services=1 sparkle=0
tracking Copy Heading Link at w1 50.0 86.0 animation=1
tracking Copy Link at w2 50.0 130.0 animation=0
tracking Insert Heading at w1 300.0 130.0 animation=1
tracking Insert Row Below at w2 50.0 130.0 animation=0
menus passed
```

The first live attempt failed Edit lookup. Blood created top items called
`NSMenuItem`. Copying the submenu titles onto those items fixed it.
The driver performed Select All, Copy, Cut, Paste and Undo, then routed
their actual host keys through a Blood field with a memory clipboard.
Cmd+L went to window two. The real menu tree [before](menu-initial.txt)
and [after](menu-changed.txt) shows the lock title, disabled Save, recent
file and checkmark. The driver checked the unlocked first window too.

Local NSEvents and a menu delegate exercised secondary clicks and a
Control-left click on the live Retina display. The same point in window
two hit a link, then a table after a synthetic wheel event. The 1x and
2x headless tests checked presented rectangles, clipping and window
isolation. [Window image](pictures/window.png) came from headless Metal.

## Resume

No queued measurements yet. The original job was still waiting when
cancelled at the lead's request. Discard the light-run timings. Run once
from the repository root after resuming.

```sh
cd blood/spikes/menus
mkdir -p build
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 150 -- ./run.sh >build/measured.log 2>&1
cat build/measured.log
diff -u menu-initial.txt build/initial.txt
diff -u menu-changed.txt build/changed.txt
```

Check the exit status and both success markers. Add load, host, idle CPU,
turns, delays and tracking counts to [RESULT.md](RESULT.md). Separate the
three bar actions from the two animated and two unanimated cancellations.
The delegate invokes the action before the nested loop unwinds, so its
delay includes dismissal. The riskiest unknown is the delay after a real
pointer selection. Check that by hand, plus two-finger input, Control-up,
edge placement, an actual 1x display and system pasteboard integration.
Finder cold launch and the other API probes still need packaged tests.
Remove generated build output, update this status and commit locally.
