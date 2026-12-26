# Paused December 25, 2026

Branch `t3/blood-risk-b-one-real-page-drawn`. The last renderer and picture commit is `6e76684`. The visual report is `04719cb`. The lead paused this spike while the measurement job was still waiting. I canceled only this worktree's waiter, PID 440. No benchmark ran.

## What works

* The pinned compiler passed `../../bloodw check` and `../../bloodw lint`. The shared light runner built `page.main --release` and ran both themes on the Mac. Both runs registered all four fonts, reported two diagram scenes and two external link rectangles, and wrote 1520 by 4800 PNGs. No click or selection test ran.
* The old renderer ran from the shared copy with cached Chromium. The driver checks for two Shiki fences and two rendered diagrams. I inspected the paired [light](pictures/light.png) and [dark](pictures/dark.png) pictures and corrected layout issues. Chromium is left, Blood right. [RESULT.md](RESULT.md) records visual limits, estimates and inventories. [Blood gaps](../../BLOOD-PROBLEMS.md) has minimal examples.
* A light-runner smoke test of the legacy fixture collector passed the existing 20 non-DOM tests. That confirms input collection only. The GFM HTML command also ran on a tiny example with a heading, alert, footnote, math and HTML.

## Still unproven

No queued timings, memory, binary size, scroll frame results, GitHub corpus counts or fidelity counts exist yet. Discard the light runner's timings. The complete shell pipeline and browser comparator have not run together. The 41 GitHub references are distinct from the extra tests, whose expected HTML comes from the old renderer. The sample uses limited extensions and a fixed viewport. It cannot establish arbitrary document fidelity.

## Resume

Run in this worktree. The old app, Bun, Chromium shell, Playwright and compiler caches already exist. Read the current queue rules on branch `blood` first.

```sh
git show blood:blood/AGENTS.md
cd blood/spikes/page
mkdir -p .work
../../bloodw check && ../../bloodw lint
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 240 -- bash run.sh >.work/queue 2>&1
tail -50 .work/queue
cat .work/timings
tail -30 .work/corpus.log
git status --short
```

Submit the queue command in the background through the shell tool. The script rebuilds the native binary and reference, measures five fresh processes per input and viewport, and writes `comparison.json` and both pairs. Inspect errors before quoting any number. For each variant summarize median parse, layout and draw time, peak resident bytes, load and program size. Report the 24 scroll frames per first-screen run separately. Count zero and nonzero `total` by group, aggregate `counts`, and check `other` for heading-ID-only differences. Keep a compact receipt, complete RESULT.md, inspect regenerated pictures and keep each under 2 MB. Remove the disposable .work output, update this status and commit locally. The original final brief requests at most 20 lines and both absolute picture paths.
