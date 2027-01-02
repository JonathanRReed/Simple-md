# Settings and local links

Command+comma opens Settings. For tests set SIMPLEMD_BLOOD_HOME to a private absolute directory. An absolute `XDG_CONFIG_HOME` puts the config at `$XDG_CONFIG_HOME/simplemd-blood/config`. Otherwise Blood uses `~/.config/simplemd-blood/config`. The separate state file stores zoom, window position, sidebar width, pins and recent files with their last open times.

If the welcome screen offers to import SimpleMD settings, choose Import or Skip. Blood reads the old config and up to twelve recent paths from the old profile. It keeps any preferences and recents already in Blood. You still need to turn on Launch at Login and remote pictures yourself.

On a Mac, choose "Set Default for Markdown and MDX" on the welcome screen or in Settings. If you choose Hide, you can still change the default in Settings.

| Key | Values |
| --- | --- |
| image-folder | Relative folder for pasted and imported pictures. Defaults to `assets` beside the note. |
| remote-images | Defaults to false. Set to true to load HTTPS pictures automatically. Websites can then see when you open a note. |
| appearance | system, light, dark |
| theme-light, theme-dark | editorial, github, solarized or contrast with the matching -light or -dark suffix |
| change-marks | Show changes made by other programs. Defaults to true. Set to false to hide the marks. |
| change-mark-size | small, medium or large. The default is medium. |
| added-mark-color, removed-mark-color | Use `theme` to follow the current theme or a quoted color such as `"#4f9d69"`. |
| reading-style | editorial, github |
| reading-font-family, writing-font-family | Charter, system-ui, Georgia, Times New Roman, Helvetica or a quoted family name |
| code-font-family | ui-monospace, Menlo, Monaco, Courier New, Courier or a quoted family name |
| writing-font-size, code-font-size | 10 to 40 whole pixels. Defaults are 19 and 14. |
| writing-line-height, code-line-height | 1 to 2.5. Defaults are 1.68 and 1.55. |
| writing-content-width | 40 to 160 characters. The default is 58. |
| code-content-width | 40 to 200 characters. The default is 100. |
| outline-rail | true or false. The default is true. |
| outline-rail-levels | 1 to 6. The default is 3. |
| ui-motion | subtle or off. Reduce Motion turns off transitions in either case. |
| menu-bar-icon | Show in menu bar. Defaults to false. Click to hide or reveal the document. Right-click for commands. |
| auto-update | Defaults to true. Blood remembers this preference. This build has no update feed or installer. |
| launch-at-login | Change this to true while the app is running or choose Launch at Login from the menu bar. macOS can require approval in System Settings. The default is false. |
| reading-font-size | 10 to 40 whole pixels |
| reading-line-height | 1 to 2.5, rounded to hundredths |
| show-document-info | true or false. The default is false. |
| content-width | 40 to 160 characters |
| source-wrap, source-line-numbers, spellcheck | true or false, yes or no, on or off |
| mode | live, split, source |
| tab-style | top or sidebar |
| sidebar-width | 140 to 420 pixels, default 180 |
| sidebar-collapsed | true or false, default false |
| sidebar-return-to-top | The sidebar shortcut sets this to true if you started with tabs on top. Choosing Sidebar in Settings clears it. |
| paper-size | auto, a4, letter |
| open-in | tab or window |
| folder-files-collapsed | Defaults to false. Collapse or expand the folder beneath sidebar tabs. |
| folder-files, autosave | true or false, yes or no, on or off |
| open-quickly-scope | `repo` searches the project. `everywhere` adds open folders and Spotlight. The picker remembers changes for the window. |

Editorial starts with Charter at 19 px, a line height of 1.68 and a width of 58 characters. GitHub keeps its fixed typography. Switching back restores the saved choices. The command palette offers Charter and System plus widths of 48, 58 and 100 characters. The Text section in Settings has separate writing and code controls. Settings lists installed text families and keeps a quoted name if the family is missing. Quote other names in the config, for example `writing-font-family = "New York"`. Unknown unquoted names produce a warning.

Write uses the writing settings. Source and Split use the code family at 85 percent of the writing size and the writing line height.

Command+N and Command+T each create a new tab. Use New Window in File or the Dock for a separate window. In a split, click a filename to focus that side. Drag a saved tab into the pinned group to pin it, or back into the other tabs to unpin it.

Press F6 in a long note to focus the heading markers. Up and Down move between headings. Home and End select the first and last markers. Return or Space jumps to that heading. Escape returns to reading.

Control+F6 focuses the tab bar. Use Left, Right, Home or End to move and Return or Space to activate a tab. Escape cancels. Command+Shift+F6 switches back to the last active tab in the window.

Write is the default editor (`mode = live` or `write`). The mode preference applies when editing begins. Autosave starts on. Turning it off stops new idle saves. It leaves the recovery journal running. Explicit saves and writes already underway can still finish. Closing a changed file asks whether to save, discard or cancel. A conflict or write failure keeps the file open.

Command+Shift+I toggles Document Info. Select text or move the pointer to the lower right to see the counts. Command+Option+= and Command+Option+- change the reading size.

Command+Shift+P opens the command palette. Start typing to search commands, files and headings. Return chooses the first match. Escape closes the palette.

Ordinary opens use tabs by default. Command+Shift+B toggles Files in This Folder. In Read, drag the left edge of the sidebar to resize it. Select Outline to browse headings. Files shows up to 300 Markdown files around the current file and refreshes when the folder changes. Command+Option+[ and Command+Option+] step through the folder. An editor or pinned tab stays open. Drop a folder to choose a file in it.

Command+Shift+O opens Open Quickly. Return opens a tab or focuses an existing one. In Read, Command+Return puts the result beside the current file. Tab moves focus to the scope button. Return switches between Project and Everywhere for this window.

Project searches the nearest marked project or document folder. When Git and a local index are available, the results include tracked files and untracked files outside the ignore rules. The fallback visits up to 20,000 entries, goes six levels deep and skips hidden entries, links, app bundles and node_modules. Everywhere also checks projects in other tabs and asks Spotlight for Markdown files under your home folder.

## Pictures

Load pictures allows HTTPS requests for the current note until its tab closes. The setting enables them for all notes. Print and export can use pictures already loaded in the tab. Closing the tab or turning off the setting clears the downloaded data.

Pasting a PNG or inserting an outside picture creates a file in the image folder beside the note. A picture already in the note folder or its Git or Astro project keeps its place. For Astro, set the folder to `public` or a folder beneath it for root-relative links.

## Editing config

The app accepts the old Blood keys theme, palette, github_style, reading_size, wrap and line_numbers. New files include palette, reading_size and line_numbers for older builds. Use the hyphenated names for edits. The app rereads before patching. It keeps unknown keys, unsupported values and comments. A final concurrent replacement can still race the atomic write.

A config symlink must resolve to an existing regular file with one link and fewer than 1,000,000 bytes. Blood replaces the target, watches it and checks the link again every two seconds. A broken link, invalid UTF-8, FIFO or oversized file produces a warning. Blood does not import the Electron profile.

## Check Local Links

The worker uses the current buffer. Filter results by target and press Return to jump. Only a directly opened file supplies a base. A .git entry, package.json or a supported site config can extend the base to the project. The walk stops at home and volume boundaries. Without a marker, links stay inside the document folder. No document or site code runs.

Astro paths try Markdown and MDX collections, pages and index files. Public images use the public directory. Dynamic routes remain incomplete. Symlinks and mount crossings are refused. The limits are 262,144 UTF-16 units of source, 200 targets, 8,192 UTF-16 units per address and 16 fragment files. The worker checks a 1.5 second budget between targets. The picker stops waiting after 2.5 seconds. Unicode can reach the byte limits earlier. HTML and Markdown anchors can still collide.

## Checks and limits

Run config and links with app/alone test -k. Run window proofs with tools/proofs APP preferences.py project-links settings.py links nearby picker typography in the Mac queue. The frame proof checks the palette, sidebar, accessibility labels and Document Info.

The config accepts fractional sizes and widths and rounds them for layout. Launch with `--background` to keep the app hidden until a document opens. This build has no updater. It leaves remote pictures off by default.

## Vim

Turn on Vim Mode while editing. The bottom of the window shows the mode. Press `i` to type and Escape to return to Normal. Select characters with `v`, lines with `V` or a rectangle with Control+V or Control+Q. Press `o` to swap ends and `gv` to restore the last selection before another edit.

To record a macro, press `qa`, enter the commands, then press `q` in Normal mode. Use `@a` to play it and `@@` to repeat it. Recordings stop at 1,024 keys. They stay with the document.

For example, `:%s/shore/pier/g` replaces every match in the document. `:g/blue/s/sea/bay/g` limits replacements to lines that contain `blue`. The prompt accepts a subset of Vim commands. It cannot run a shell command.
