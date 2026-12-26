# Settings and local links

Command+comma opens one AppKit window. The app writes preferences to
`~/.config/simplemd-blood/config`. Set SIMPLEMD_BLOOD_HOME to an absolute
disposable directory for tests. The app never imports the Electron profile.
Zoom, the last window, pins and reading positions live in state.

| Key | Choices |
|---|---|
| appearance | system, light, dark |
| theme-light and theme-dark | editorial, github, solarized or contrast with the matching -light or -dark suffix |
| reading-style | editorial, github |
| reading-font-size | whole pixels from 10 to 40 |
| source-wrap, source-line-numbers, spellcheck | true or false, yes or no, on or off |
| mode | live, split, source |
| paper-size | auto, a4, letter |

The default editor remains Source. Reading size stays stored when GitHub
uses its fixed 16 px. Existing Blood files also accept theme, palette,
github_style, reading_size, wrap and line_numbers. Fresh files retain the
three legacy fields palette, reading_size and line_numbers for older
builds. Use the hyphenated names to edit. The last valid duplicate wins.
The app rereads the file before a patch and saves with atomic replacement.
A concurrent replacement during that last write can still race it.
Blood refuses linked configs and files at or above 1,000,000 bytes.
It does not implement migration, fractional text sizes, key suggestions,
color swatches, section memory or file reveal.

The following 0.5.0 controls are absent. Reading font, line height and
width, outline rail and depth, image folder, writing and code typography,
Open Quickly scope, tab or window preference, sidebar controls, folder
list, UI motion, autosave toggle, Vim, remote images, auto-update and
login launch. Autosave still follows the existing journal and close policy.
The old editor enables @replit/codemirror-vim only by setting. Its 26
checks cover modal input in three modes, motions, operators, registers,
macros, search and Ex commands. No Vim interpreter was added.

Check Local Links uses the current buffer and a worker. The picker filters
by target. Return goes to the source line in an editor or the location
in Read. File checks stay below a directly opened document's directory
and reject symlinks, parent traversal and mount crossings. The checker
does not fetch addresses. Limits are 256 KiB of input, 200 targets,
8192 bytes per address and 16 Markdown fragment files. The worker checks
a 1.5 second budget between targets. The picker stops waiting after
2.5 seconds. The limits use bytes, so some Unicode inputs stop earlier.
There is no Astro route resolver. The checker can report incomplete
results for unsupported media and uses ordinary Markdown for link
inventory. Author IDs and generated anchors can collide.

The checks are app/config_tests.blood, app/links_tests.blood,
app/proof/settings.py and app/proof/links. Run the window checks separately
through tools/when-free with the release executable. Native settings.inc
has 84 lines and links.inc has 45. app.m has 746 and picker.inc has 103.
