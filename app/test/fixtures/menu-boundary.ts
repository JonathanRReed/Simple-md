import { acceleratorChord, matchesAccelerator, windowKeyCommand } from "../../src/renderer/window-keymap";
import { writingKeymap } from "../../src/renderer/editor-bindings";
import { historyKeymap, selectAll } from "@codemirror/commands";
import { settingsMenuCommand } from "../../src/shared/commands";
import { expect, mock, test } from "bun:test";
import { updateMenu, type UpdateState } from "../../src/shared/update-state";
import type { MenuActions } from "../../src/main/menu";
import { DEFAULT_SETTINGS } from "../../src/shared/types";
import type { MenuItemConstructorOptions } from "electron";
let template: MenuItemConstructorOptions[] = [];
mock.module('electron', () => ({ app: { name: 'SimpleMD', isPackaged: false }, Menu: {
  buildFromTemplate(items: MenuItemConstructorOptions[]) {
    template = items;
    function native(entries: MenuItemConstructorOptions[]): { items: unknown[] } {
      return { items: entries.map(item => ({ ...item, submenu: Array.isArray(item.submenu) ? native(item.submenu) : item.submenu })) };
    }
    return native(items);
  }, setApplicationMenu() {},
} }));
const { buildMenu } = await import('../../src/main/menu');
test('Edit menu routes Find Next and Previous through app commands on every platform', () => {
  const commands: string[] = [];
  buildMenu({ settings: () => DEFAULT_SETTINGS, mode: () => 'read', changesStatus: () => ({ available: false, reason: '' }), command: command => commands.push(command),
    openDialog() {}, openPath() {}, patch() {}, clearRecents() {}, share() {}, hasDocumentPath: () => false, canReopen: () => false, updateMenu: () => updateMenu({ kind: "idle" }, false), tabPinned: () => false, quit() {}, installCli() {}, checkUpdates() {}, installUpdate() {},
  } satisfies MenuActions);
  const edit = template.find(item => item.label === 'Edit')!.submenu;
  expect(Array.isArray(edit)).toBe(true);
  if (!Array.isArray(edit)) throw new Error('Missing Edit menu');
  const next = edit.find(item => item.label === 'Find Next')!, previous = edit.find(item => item.label === 'Find Previous')!;
  expect(next.accelerator).toBe('CommandOrControl+G'); expect(previous.accelerator).toBe('CommandOrControl+Shift+G');
  next.click?.({} as never, undefined, {} as never); previous.click?.({} as never, undefined, {} as never);
  expect(commands).toEqual(['find-next', 'find-previous']);
});

test("file, recovery, default-app and update menu items follow document and system state", () => {
  const platform = process.platform;
  try {
    for (const system of ["darwin", "win32", "linux"] as const) {
      Object.defineProperty(process, "platform", { value: system });
      let saved = false, closed = false, downloaded = false;
      let state: UpdateState = { kind: "idle" };
      const commands: string[] = [];
      const actions: MenuActions = {
        settings: () => DEFAULT_SETTINGS, mode: () => "read", changesStatus: () => ({ available: false, reason: "" }), command: command => { commands.push(command); },
        openDialog() {}, openPath() {}, patch() {}, clearRecents() {}, share() {}, hasDocumentPath: () => saved, canReopen: () => closed,
        tabPinned: () => false, quit() {}, installCli() {}, checkUpdates() {}, installUpdate() {}, updateMenu: () => updateMenu(state, downloaded),
      };
      const entries = (label: string) => {
        const submenu = template.find(item => item.label === label)!.submenu;
        if (!Array.isArray(submenu)) throw new Error(`Missing ${label} menu`);
        return submenu;
      };
      buildMenu(actions);
      expect(entries("File").find(item => item.label === "Copy Path")?.enabled).toBe(false);
      expect(entries("File").find(item => item.label === "Rename or Move…")?.enabled).toBe(false);
      expect(entries("File").find(item => item.label === "Duplicate…")?.enabled).not.toBe(false);
      expect(entries("File").find(item => item.label === "Reopen Closed Tab")?.enabled).toBe(false);
      const recent = entries("File").find(item => item.label === "Open Recent")!.submenu;
      expect(Array.isArray(recent) && recent.some(item => item.label === "Clear Menu")).toBe(true);
      const appMenu = system === "darwin" ? "SimpleMD" : "Help";
      expect(entries(appMenu).find(item => item.label === "Restart to Install Update…")?.enabled).toBe(false);
      saved = closed = downloaded = true; state = { kind: "ready" }; buildMenu(actions);
      expect(entries("File").find(item => item.label === "Copy Path")?.enabled).toBe(true);
      expect(entries("File").find(item => item.label === "Copy Relative Path")?.enabled).toBe(true);
      const reopen = entries("File").find(item => item.label === "Reopen Closed Tab")!;
      expect(reopen.enabled).toBe(true); expect(reopen.accelerator).toBe("CommandOrControl+Shift+T");
      reopen.click?.({} as never, undefined, {} as never);
      entries(appMenu).find(item => item.label === "Make SimpleMD the Default Markdown App")!.click?.({} as never, undefined, {} as never);
      expect(commands).toEqual(["reopen-closed-tab", "default-markdown-app"]);
      expect(entries(appMenu).find(item => item.label === "Restart to Install Update…")?.enabled).toBe(true);
      expect(entries(appMenu).some(item => item.label?.includes("Ready to Install"))).toBe(true);
    }
  } finally { Object.defineProperty(process, "platform", { value: platform }); }
});

test("Electron menu and renderer bindings do not assign the same chord to different commands", () => {
  const platform = process.platform;
  try {
    for (const system of ["darwin", "win32", "linux"] as const) {
      Object.defineProperty(process, "platform", { value: system });
      const mac = system === "darwin";
      buildMenu({ settings: () => DEFAULT_SETTINGS, mode: () => "source", changesStatus: () => ({ available: false, reason: "" }),
        command() {}, openDialog() {}, openPath() {}, patch() {}, clearRecents() {}, share() {}, hasDocumentPath: () => true,
        canReopen: () => true, tabPinned: () => false, quit() {}, installCli() {}, checkUpdates() {}, installUpdate() {},
        updateMenu: () => updateMenu({ kind: "idle" }, false),
      });
      const nativeRoles: Record<string, string> = { cut: "Mod+X", copy: "Mod+C", paste: "Mod+V", selectAll: "Mod+A", hide: "Cmd+H", hideOthers: "Cmd+Alt+H", minimize: "Cmd+M" };
      const menu = new Map<string, string>();
      const visit = (items: MenuItemConstructorOptions[]) => {
        for (const item of items) {
          if (Array.isArray(item.submenu)) visit(item.submenu);
          const accelerator = item.accelerator ?? (item.role ? nativeRoles[item.role] : undefined);
          if (!accelerator || !item.id) continue;
          const chord = acceleratorChord(accelerator, mac);
          expect(menu.get(chord), `${system} ${chord}: ${item.id}`).toBeUndefined();
          menu.set(chord, item.id);
        }
      };
      visit(template);
      for (const binding of writingKeymap) {
        const key = (mac ? binding.mac : system === "win32" ? binding.win : binding.linux) ?? binding.key;
        if (!key) continue;
        const chord = acceleratorChord(key.replace(/-/g, "+"), mac);
        const hits = [[chord, binding.run], ...(binding.shift ? [[acceleratorChord(chord + "+shift", mac), binding.shift]] : [])] as const;
        for (const [candidate, run] of hits) {
          const command = menu.get(candidate as string);
          if (!command) continue;
          const equivalent = run === selectAll ? "selectAll" : run === historyKeymap[0]?.run ? "undo"
            : historyKeymap.slice(1, 3).some(history => history.run === run) ? "redo" : undefined;
          expect(command, `${system} ${candidate}: ${key}`).toBe(equivalent);
        }
      }
      for (const [chord, command] of menu) {
        const keys = chord.split("+"), key = keys.find(value => !["cmd", "ctrl", "alt", "shift"].includes(value))!;
        const event = { key, code: "", isComposing: false, metaKey: keys.includes("cmd"), ctrlKey: keys.includes("ctrl"), altKey: keys.includes("alt"), shiftKey: keys.includes("shift") };
        const renderer = windowKeyCommand(event, mac) ?? (matchesAccelerator(event, "toggle-edit", mac) ? "toggle-edit" : undefined);
        if (renderer !== undefined) expect(renderer, `${system} ${chord}`).toBe(command);
      }
      const tab = { key: "T", code: "KeyT", isComposing: false, metaKey: mac, ctrlKey: !mac, shiftKey: false, altKey: false };
      expect(windowKeyCommand(tab, mac)).toBe("new-tab");
      expect(windowKeyCommand({ ...tab, shiftKey: true }, mac)).toBeUndefined();
      expect(windowKeyCommand({ ...tab, altKey: true }, mac)).toBeUndefined();
      expect(windowKeyCommand({ ...tab, key: "W", code: "KeyW", shiftKey: true }, mac)).toBeUndefined();
      expect(menu.get(acceleratorChord("Mod+Shift+T", mac))).toBe("reopen-closed-tab");
    }
  } finally { Object.defineProperty(process, "platform", { value: platform }); }
});

test("Settings consumes Close and keeps document menu commands out of the background", () => {
  expect(settingsMenuCommand("close-tab")).toBe("close");
  for (const command of ["save", "find", "undo", "share", "reopen-closed-tab"] as const) expect(settingsMenuCommand(command)).toBe("ignore");
  for (const command of ["new", "preferences", "default-markdown-app"] as const) expect(settingsMenuCommand(command)).toBe("run");
});
