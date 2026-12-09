import path from "node:path";
import { configDefaults, configEntries, configSchema } from "../src/shared/config-schema";
import { encodeConfigValue, serializeConfig } from "../src/shared/config";
const rows = configEntries.map(([key, def]) => {
  const values = def.kind === "choice" ? def.options.join(", ") : def.kind === "number" ? `${def.min} to ${def.max}` : def.kind === "font" ? "Installed font family or CSS generic family" : def.kind === "text" ? "Relative folder beside the document, or public/subfolder in an Astro project" : "true, false";
  return `| \`${key}\` | \`${encodeConfigValue(def.default)}\` | ${values} |`;
});
const output = `# SimpleMD config

Generated from \`app/src/shared/config-schema.ts\`. Regenerate with \`cd app && bun scripts/generate-config-docs.ts\`.

Settings and the config file update each other live. If the system stops reporting file changes, SimpleMD checks for edits while it restores the watch. Open Settings from the application menu, the tray, the Read view Aa control or Command/Control-comma.

On macOS and Linux, the file is \`$XDG_CONFIG_HOME/simplemd/config\`, or \`~/.config/simplemd/config\` when XDG_CONFIG_HOME is unset. On Windows it is \`%APPDATA%\\SimpleMD\\config\`. Isolated development profiles use \`$SMD_USER_DATA/config\`.

Use one \`key = value\` per line. Lines beginning with \`#\` are comments. Inline comments are allowed outside double quotes. Quote font names containing spaces or \`#\`. Quoted strings use JSON escapes. Booleans are \`true\` or \`false\`, and numeric values are decimal numbers. The last valid occurrence of a repeated key wins.

Settings preserves comments, unknown lines, line endings and ordering. Changing a repeated key updates each occurrence. Unknown keys, malformed lines and invalid values appear in Settings with line numbers and are logged. Invalid values leave the default in effect, or the preceding valid occurrence of that key. Fix the file to clear the errors. True or false settings also take yes, no, on and off, and these words and the listed choices can be written in any case. File deletion reports an error and applies defaults until the file is recreated.

| Key | Default | Accepted values |
| --- | --- | --- |
${rows.join("\n")}

The default appearance follows the system and selects the configured light or dark theme. The document theme colors the page and the window around it. Focus and selection use the system accent. GitHub style fixes reading typography at 16px system UI, line height 1.5 and a maximum width of 980px. Settings disables the reading font, size, line height and width controls while GitHub style is active, since those values have no effect. Config values remain saved and apply again when you switch back. Zoom still enlarges GitHub pages. Writing and code typography remain independent. Writing starts with the reading face and size, so Live looks like Read. Source and Side by side use the code font at 0.85 of the writing size. Widths use characters of the selected font; code blocks scroll horizontally when needed. No fonts are bundled for these roles. KaTeX retains its math fonts.

image-folder defaults to assets beside the document. A relative folder stays inside the document root. In an Astro project, public/subfolder copies into the existing public folder and inserts /subfolder/name. Existing project images selected through Insert Image are linked in place.

Tabs appear across the top by default. Set tab-style = sidebar for a list of open documents on the leading edge. Drag its divider to resize, use Left and Right when the divider has focus, or double-click to reset to ${configDefaults.sidebarWidth} px. sidebar-width clamps to ${configSchema["sidebar-width"].min} through ${configSchema["sidebar-width"].max} px. View > Show/Hide Tab Sidebar uses Control-Command-S on macOS and Control-Alt-S elsewhere, where Control-Shift-S remains Save As. sidebar-collapsed saves the hidden state. These settings apply to every open window without reloading documents. The search button before horizontal tabs and the field below the sidebar window controls open Open Quickly. View controls sit at the trailing end of the top row in both layouts.

When the active document has other Markdown files beside it, SimpleMD lists them. With the tab sidebar they sit in a section under the open tabs, headed by the folder's name; select the heading to collapse it, which folder-files-collapsed remembers. With top tabs, a collapsed sidebar or zen mode, a folder button in the toolbar opens the same list. A click opens the file in place of the current tab, and Back returns. Unsaved text is saved or asked about first, as when you follow a link. Command/Control-click or a middle click opens a new tab, a pinned tab always keeps its file, and a file that is already open focuses its tab. View > Files in This Folder moves to the list, where the arrow keys move and Escape returns to the document. Next and Previous File in Folder use Command-Option-Shift-Down and Up on macOS and Control-Alt-Shift-Down and Up elsewhere. The command palette lists the files too. Only the folder itself is read: no subfolders and no hidden files, after the document is on screen. A very large folder shows 300 files around the current one. Untitled, draft and streamed documents show nothing. Set folder-files = false to turn it off.

Open Quickly uses Command/Control-Shift-O. Tab moves to the scope button, and Enter or Space switches between This repo and Everywhere; the choice lasts for the window session. open-quickly-scope sets the initial scope and defaults to repo. Enter opens a tab, even with open-in = window. Command/Control-Enter opens in the other pane. Existing files focus their tabs. Outline moves to Command/Control-Alt-Shift-O; Command/Control-P remains Print.

Open Quickly searches tabs and recents immediately, then queries Git on demand. Outside a repository it walks the active document's folder, up to six levels and 20,000 entries, skipping hidden directories, node_modules and symlinks. Everywhere also queries Spotlight on macOS or an existing plocate/locate database on Linux. Windows currently searches tabs, recents and the repository or folder only. Missing Linux search tools leave those same sources available. Nothing starts a crawler or writes an index. Closing the finder cancels searches and clears its file list. Search processes have a 10-second timeout and an 8 MB output cap; the picker shows at most 200 results. Machine results exclude Library, app bundles and cache directories.

View > Zen Mode uses Command-Shift-J on macOS and Control-Shift-J elsewhere. Zen lasts for the application session and resets on relaunch. Escape exits zen after closing any open popover or Find bar. A brief entry hint shows the exit shortcut. The retired zen-mode config key is ignored. The top edge reveals clickable controls without shifting the document. Pinned files and their order live in settings.json, not this config. Only existing pinned files reopen on launch. A document named at launch opens first. Pinned tabs join the tab strip beside it, and each loads when it is first shown. With no document named, the last pinned file is shown.

ui-motion = subtle enables brief chrome transitions after the first document paint. ui-motion = off or the system Reduce Motion preference makes changes instant. Document text, reading position and first paint never animate. Settings provides a Subtle chrome motion switch.

Files open in Read unless they have no extension, are named COMMIT_EDITMSG, use --wait or target a :line. Those open in Source. The mode setting chooses the view when you deliberately start editing. For a file opened in Read, the first autosave waits for 12 changed characters, a second edit burst after a pause of at least 1.5 seconds, or an explicit Save. A tiny edit stays marked Edited and closing the file asks whether to save it. This guard lasts across tab switches. After the first save, autosave works normally. Files opened directly for editing keep normal autosave.

On first run, existing settings.json preferences migrate to config if config does not exist. Explicit legacy sans/serif and narrow/normal/wide choices map to reading font and width. Existing config wins. After the next state save, settings.json contains only recent paths, pinned paths, window bounds and zoom. Zoom is persisted app state outside the config file and scales the configured font sizes. The earlier Simple-md profile migration still copies settings and recents, not caches. Launch at login changes system registration only in packaged builds, as before. The open-in setting is shared with the tabs milestone.

## Example

\`\`\`ini
${serializeConfig("# SimpleMD\n", configDefaults).trimEnd()}
\`\`\`
`;
const file = path.resolve(import.meta.dir, "../../docs/config.md");
const exampleFile = path.resolve(import.meta.dir, "../../docs/config.example");
const { paperSize: _paperSize, ...exampleDefaults } = configDefaults;
const example = serializeConfig("# SimpleMD\n", exampleDefaults);
if (process.argv.includes("--check")) {
  if (await Bun.file(exampleFile).text() !== example) throw new Error("Regenerate docs/config.example from the config schema.");
  if (await Bun.file(file).text() !== output) throw new Error("Regenerate docs/config.md from the config schema.");
} else { await Bun.write(file, output); await Bun.write(exampleFile, example); }
