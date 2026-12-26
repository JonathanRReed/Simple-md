# What comes next for the diagrams

State of 2026-12-26, seen by the lead on the sheets of `0a47412`. Most important first.

1. **A line may never run through a box or a label.** In flowchart 17 the way back from "Show error message" crosses "Order confirmed" like a strikethrough. Back edges need their own lane from the right side of the box, or the free side. `judge.py` must count every edge against every box and label that isn't its own; today it doesn't look.
2. **No kinks.** Nearly straight edges wobble by a few points (flowchart 17, state 265 and 266, where two edges enter one box). Align the ends, or draw one clean curve. Notes hang on a straight horizontal line.
3. Two states that lead to each other: two short curves side by side as in Pele, not a wide loop around the outside.
4. 45 overlapping label pairs in the held-out set, none in work or real files. Find a work case that shows it before changing anything.
5. Weak on unseen files: state 7 of 12, Gantt 6, flowchart 8, Git and mind map 9. Those held-out files count as used from now on.
6. State titles needn't be bold; text wraps at the measured width, so "The state with a note" stays on one line.
7. In the app (`pictures/diagrams-light.png`): a faint vertical seam runs through a diamond where its two triangles meet, so draw it as one shape; the dashed life line of a sequence runs over the activation bar and belongs behind it; the bar is a cold gray on the warm page and should take its color from the theme.
8. The 21 other types.
