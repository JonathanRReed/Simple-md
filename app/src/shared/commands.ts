import type { Command } from "./types.js";

export interface CommandDefinition { id: string; label: string; accelerator?: string; mac?: string; macLabel?: string; macOnly?: boolean; table?: boolean }
// Native menus and palette hints share these labels and accelerators.
export const commandDefinitions: readonly CommandDefinition[] = [
  {id: "preferences", label: "Settings…", accelerator: "Control+,", mac: "Command+,"},
  {id: "new", label: "New", accelerator: "CommandOrControl+N"},
  {id: "open-quickly", label: "Open Quickly…", accelerator: "CommandOrControl+Shift+O"},
  {id: "save", label: "Save", accelerator: "CommandOrControl+S"},
  {id: "save-as", label: "Save As…", accelerator: "CommandOrControl+Shift+S"},
  {id: "toggle-review-lock", label: "Lock for Review"},
  {id: "check-local-links", label: "Check Local Links"},
  {id: "export-pdf", label: "Export as PDF…"},
  {id: "export-html", label: "Export as HTML…"},
  {id: "print", label: "Print…", accelerator: "CommandOrControl+P"},
  {id: "close-tab", label: "Close Tab", accelerator: "CommandOrControl+W"},
  {id: "move-tab-window", label: "Move Tab to New Window"},
  {id: "undo", label: "Undo", accelerator: "CommandOrControl+Z"},
  {id: "redo", label: "Redo", accelerator: "CommandOrControl+Shift+Z"},
  {id: "find", label: "Find…", accelerator: "CommandOrControl+F"},
  {id: "find-next", label: "Find Next", accelerator: "CommandOrControl+G"},
  {id: "find-previous", label: "Find Previous", accelerator: "CommandOrControl+Shift+G"},
  {id: "use-selection-find", label: "Use Selection for Find", accelerator: "Command+Alt+E", macOnly: true},
  {id: "format-bold", label: "Bold", accelerator: "CommandOrControl+B"},
  {id: "format-italic", label: "Italic", accelerator: "CommandOrControl+I"},
  {id: "format-strike", label: "Strikethrough", accelerator: "CommandOrControl+Shift+X"},
  {id: "format-code", label: "Code"},
  {id: "format-link", label: "Link", accelerator: "CommandOrControl+K"},
  {id: "toggle-zen", label: "Zen Mode", accelerator: "CommandOrControl+Shift+J"},
  {id: "close-pinned-tab", label: "Close Pinned Tab"},
  {id: "split-panes", label: "Left and Right Panes", accelerator: "CommandOrControl+\\"},
  {id: "stack-panes", label: "Top and Bottom Panes", accelerator: "CommandOrControl+Shift+\\"},
  {id: "focus-pane", label: "Focus Other Pane", accelerator: "CommandOrControl+Alt+Right"},
  {id: "next-tab", label: "Next Tab", accelerator: "CommandOrControl+Shift+]"},
  {id: "previous-tab", label: "Previous Tab", accelerator: "CommandOrControl+Shift+["},
  {id: "last-active-tab", label: "Switch to Last Active Tab", accelerator: "CommandOrControl+Shift+F6"},
  {id: "mark-seen", label: "Mark Seen", accelerator: "CommandOrControl+Shift+M"},
  {id: "next-change", label: "Next Change", accelerator: "CommandOrControl+Alt+Down"},
  {id: "previous-change", label: "Previous Change", accelerator: "CommandOrControl+Alt+Up"},
  {id: "follow-tail", label: "Follow Tail"},
  {id: "open-tasks", label: "Tasks"},
  {id: "toggle-edit", label: "Read / Edit", accelerator: "CommandOrControl+E"},
  {id: "mode-read", label: "Read", accelerator: "CommandOrControl+Alt+0"},
  {id: "zoom-in", label: "Zoom In", accelerator: "CommandOrControl+="},
  {id: "zoom-out", label: "Zoom Out", accelerator: "CommandOrControl+-"},
  {id: "zoom-reset", label: "Actual Size", accelerator: "CommandOrControl+0"},
  {id: "outline", label: "Outline", accelerator: "CommandOrControl+Alt+Shift+O"},
  {id: "palette", label: "Command Palette…", accelerator: "CommandOrControl+Shift+P"},
  {id: "toggle-pin-tab", label: "Pin Tab"},
  {id: "toggle-tab-sidebar", label: "Show Tab Sidebar", accelerator: "Control+Alt+S", mac: "Control+Command+S"},
  {id: "reveal", label: "Show in File Manager", macLabel: "Reveal in Finder"},
  {id: "nav-back", label: "Back", accelerator: "Alt+Left", mac: "Command+["},
  {id: "nav-forward", label: "Forward", accelerator: "Alt+Right", mac: "Command+]"},
  {id: "folder-files", label: "Files in This Folder"},
  {id: "next-folder-file", label: "Next File in Folder", accelerator: "CommandOrControl+Alt+Shift+Down"},
  {id: "previous-folder-file", label: "Previous File in Folder", accelerator: "CommandOrControl+Alt+Shift+Up"},
  {id: "mode-live", label: "Live Preview", accelerator: "CommandOrControl+Alt+1"},
  {id: "mode-split", label: "Side by side", accelerator: "CommandOrControl+Alt+2"},
  {id: "mode-source", label: "Source", accelerator: "CommandOrControl+Alt+3"},
  {id: "toggle-head-changes", label: "Show Changes Since Last Commit"},
  {id: "open", label: "Open…", accelerator: "CommandOrControl+O"},
  {id: "new-tab", label: "New Tab", accelerator: "CommandOrControl+T"},
  {id: "share", label: "Share", macOnly: true},
  {id: "clear-recents", label: "Clear Menu"},
  {id: "spelling", label: "Spelling and Grammar"},
  {id: "vim", label: "Vim Mode"},
  {id: "source-wrap", label: "Wrap Source Lines"},
  {id: "source-line-numbers", label: "Source Line Numbers"},
  {id: "github-style", label: "GitHub Style"},
  {id: "autosave", label: "Autosave"},
  {id: "appearance-system", label: "System"},
  {id: "appearance-light", label: "Light"},
  {id: "appearance-dark", label: "Dark"},
  {id: "check-updates", label: "Check for Updates…"},
  {id: "install-update", label: "Restart to Install Update…"},
  {id: "install-cli", label: "Install Command Line Tool", macOnly: true},
  {id: "quit", label: "Quit", accelerator: "Control+Q", mac: "Command+Q"},
  {id: "cut", label: "Cut", accelerator: "CommandOrControl+X"},
  {id: "copy", label: "Copy", accelerator: "CommandOrControl+C"},
  {id: "paste", label: "Paste", accelerator: "CommandOrControl+V"},
  {id: "selectAll", label: "Select All", accelerator: "CommandOrControl+A"},
  {id: "about", label: "About SimpleMD", macOnly: true},
  {id: "hide", label: "Hide SimpleMD", macOnly: true, accelerator: "Command+H"},
  {id: "hideOthers", label: "Hide Others", macOnly: true, accelerator: "Command+Alt+H"},
  {id: "unhide", label: "Show All", macOnly: true},
  {id: "togglefullscreen", label: "Full Screen", accelerator: "F11", mac: "Control+Command+F"},
  {id: "toggleDevTools", label: "Developer Tools", accelerator: "Control+Shift+I", mac: "Alt+Command+I"},
  {id: "minimize", label: "Minimize", accelerator: "Command+M", macOnly: true},
  {id: "zoom", label: "Zoom Window", macOnly: true},
  {id: "front", label: "Bring All to Front", macOnly: true},
  {id: "copy-path", label: "Copy Path"},
  {id: "copy-relative-path", label: "Copy Relative Path"},
  {id: "duplicate-file", label: "Duplicate…"},
  {id: "rename-move", label: "Rename or Move…"},
  {id: "reopen-closed-tab", label: "Reopen Closed Tab", accelerator: "CommandOrControl+Shift+T"},
  {id: "default-markdown-app", label: "Make SimpleMD the Default Markdown App"},
  {id: "find-replace", label: "Find and Replace…", accelerator: "Control+H", mac: "Command+Alt+F"},
  {id: "go-to-line", label: "Go to Line…", accelerator: "Control+Alt+G", mac: "Control+G"},
  {id: "block-heading-1", label: "Heading 1", accelerator: "CommandOrControl+Shift+1", mac: "Control+Command+1"},
  {id: "block-heading-2", label: "Heading 2", accelerator: "CommandOrControl+Shift+2", mac: "Control+Command+2"},
  {id: "block-heading-3", label: "Heading 3", accelerator: "CommandOrControl+Shift+3", mac: "Control+Command+3"},
  {id: "block-heading-4", label: "Heading 4", accelerator: "CommandOrControl+Shift+4", mac: "Control+Command+4"},
  {id: "block-heading-5", label: "Heading 5", accelerator: "CommandOrControl+Shift+5", mac: "Control+Command+5"},
  {id: "block-heading-6", label: "Heading 6", accelerator: "CommandOrControl+Shift+6", mac: "Control+Command+6"},
  {id: "block-body", label: "Body", accelerator: "CommandOrControl+Shift+0", mac: "Control+Command+0"},
  {id: "block-bullet-list", label: "Bulleted List"},
  {id: "block-number-list", label: "Numbered List"},
  {id: "block-task-list", label: "Task List"},
  {id: "block-quote", label: "Block Quote"},
  {id: "block-code-block", label: "Code Block"},
  {id: "block-rule", label: "Horizontal Rule"},
  {id: "block-footnote", label: "Insert Footnote"},
  {id: "toggle-task", label: "Toggle Task", accelerator: "CommandOrControl+L"},
  {id: "table-row-above", label: "Add Row Above", table: true},
  {id: "table-row-below", label: "Add Row Below", table: true},
  {id: "table-column-left", label: "Add Column Left", table: true},
  {id: "table-column-right", label: "Add Column Right", table: true},
  {id: "table-delete-row", label: "Delete Row", table: true},
  {id: "table-delete-column", label: "Delete Column", table: true},
  {id: "table-row-up", label: "Move Row Up", table: true},
  {id: "table-row-down", label: "Move Row Down", table: true},
  {id: "table-align-left", label: "Align Left", table: true},
  {id: "table-align-center", label: "Align Center", table: true},
  {id: "table-align-right", label: "Align Right", table: true},
  {id: "table-align-none", label: "No Alignment", table: true},
  {id: "table-format", label: "Format Table", table: true},
  {id: "table-insert-table", label: "Insert Table"},
  {id: "insert-image", label: "Insert Image…"},
  {id: "copy-markdown", label: "Copy as Markdown"},
  {id: "copy-html", label: "Copy as HTML"},
  {id: "copy-formatted", label: "Copy Formatted"},
  {id: "paste-markdown", label: "Paste as Markdown"},
  {id: "fold", label: "Fold"},
  {id: "unfold", label: "Unfold"},
  {id: "fold-all", label: "Fold All Sections"},
  {id: "unfold-all", label: "Unfold All"},
];
export function commandDefinition(id: string): CommandDefinition | undefined { return commandDefinitions.find(command => command.id === id); }
export function commandAccelerator(command: CommandDefinition, mac: boolean): string | undefined { return mac ? command.mac ?? command.accelerator : command.accelerator; }
export function shortcutHint(accelerator: string | undefined, mac: boolean): string {
  if (!accelerator) return "";
  const resolved = accelerator.replace(/CommandOrControl/g, mac ? "Command" : "Ctrl").replace(/Control/g, "Ctrl");
  if (!mac) return resolved;
  return resolved.replace(/Command\+/g, "⌘").replace(/Cmd\+/g, "⌘").replace(/Ctrl\+/g, "⌃").replace(/Alt\+/g, "⌥").replace(/Shift\+/g, "⇧").replace(/Right$/, "→").replace(/Left$/, "←").replace(/Up$/, "↑").replace(/Down$/, "↓");
}
export interface MenuCommand { id: string; enabled: boolean; label?: string }

export function writingCommand(id: string): boolean {
  return /^(?:format-|block-|table-)/.test(id) || ["toggle-task", "insert-image", "paste-markdown", "fold", "unfold", "fold-all", "unfold-all"].includes(id);
}

export function reviewMutation(id: string): boolean {
  return writingCommand(id) && !/^(?:un)?fold(?:-all)?$/.test(id) ||
    ["save", "save-as", "find-replace", "undo", "redo", "rename-move"].includes(id);
}
export function paletteCommand(id: string): boolean {
  return !["cut", "copy", "paste", "selectAll", "about", "hide", "hideOthers", "unhide", "minimize", "zoom", "front", "togglefullscreen", "toggleDevTools"].includes(id);
}


export function settingsMenuCommand(command: Command): "close" | "run" | "ignore" {
  if (command === "close-tab") return "close";
  return command === "new" || command === "preferences" || command === "default-markdown-app" ? "run" : "ignore";
}
