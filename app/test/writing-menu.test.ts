import { expect, test } from "bun:test";
import { fileURLToPath } from "node:url";
import { commandDefinitions, reviewMutation, writingCommand } from "../src/shared/commands";
import { DEFAULT_SETTINGS } from "../src/shared/types";
import { pasteAsMarkdown } from "../src/shared/html-to-markdown";

interface Item { id?: string; label?: string; role?: string; enabled?: boolean; submenu?: { items: Item[] } }
async function menuModule() {
  const file = new URL('../src/main/menu.ts', import.meta.url);
  const source = (await Bun.file(file).text()).replace(/\r\n/g, "\n");
  const built = await Bun.build({ entrypoints: [fileURLToPath(file)], target: "bun", plugins: [{ name: "menu-without-electron", setup(build) {
    build.onResolve({ filter: /^electron$/ }, () => ({ path: "electron", namespace: "test" }));
    build.onLoad({ filter: /.*/, namespace: "test" }, () => ({ contents: `
      export const app = { name: 'SimpleMD', isPackaged: false };
      export class Menu {
        static current;
        static buildFromTemplate(items) { return { items: items.map(item => ({ ...item, submenu: Array.isArray(item.submenu) ? Menu.buildFromTemplate(item.submenu) : item.submenu })) }; }
        static setApplicationMenu(menu) { Menu.current = menu; }
      }`, loader: "js" }));
    build.onLoad({ filter: /[\\/]main[\\/]menu\.ts$/ }, () => ({ contents: source + '\nexport { Menu as TestMenu };', loader: "ts" }));
  } }] });
  expect(built.success).toBe(true);
  return import('data:text/javascript;base64,' + Buffer.from(await built.outputs[0]!.text()).toString('base64'));
}
const mainSource = async () => (await Bun.file(new URL('../src/main/main.ts', import.meta.url)).text()).replace(/\r\n/g, "\n");

test("native labels come from shared definitions and retain dynamic labels", async () => {
  const { buildMenu, TestMenu } = await menuModule();
  buildMenu({ settings: () => DEFAULT_SETTINGS, mode: () => 'source', changesStatus: () => ({ available: false, reason: 'No file' }),
    command() {}, hasDocumentPath: () => true, tabPinned: () => true, relativePath: () => false, canReopen: () => true, reviewLocked: () => true,
    updateMenu: () => ({ checkLabel: 'Check for Updates: Up to Date', checkEnabled: true, installEnabled: false }) });
  const items: Item[] = [];
  const visit = (menu: { items: Item[] }) => { for (const item of menu.items) { items.push(item); if (item.submenu) visit(item.submenu); } };
  visit(TestMenu.current);
  expect(items.find(item => item.id === 'toggle-pin-tab')?.label).toBe('Unpin Tab');
  expect(items.find(item => item.id === 'check-updates')?.label).toBe('Check for Updates: Up to Date');
  expect(items.find(item => item.id === 'toggle-review-lock')?.label).toBe('Unlock Tab');
  expect(items.find(item => item.id === 'check-local-links')?.label).toBe('Check Local Links');
});

test("the View menu offers the two Source layout settings, unchanged by default", async () => {
  const { buildMenu, TestMenu } = await menuModule();
  expect([DEFAULT_SETTINGS.sourceWrap, DEFAULT_SETTINGS.sourceLineNumbers]).toEqual([true, false]);
  for (const settings of [DEFAULT_SETTINGS, { ...DEFAULT_SETTINGS, sourceWrap: false, sourceLineNumbers: true }]) {
    const patches: object[] = [];
    buildMenu({ settings: () => settings, mode: () => 'source', changesStatus: () => ({ available: false, reason: 'No file' }),
      command() {}, patch: (patch: object) => patches.push(patch), hasDocumentPath: () => true, tabPinned: () => false, relativePath: () => false, canReopen: () => true,
      updateMenu: () => ({ checkLabel: 'Check for Updates', checkEnabled: true, installEnabled: false }) });
    const view = (TestMenu.current.items as (Item & { type?: string; checked?: boolean; click?: () => void })[]).find(item => item.label === 'View')!;
    const item = (id: string) => (view.submenu!.items as (Item & { type?: string; checked?: boolean; click?: () => void })[]).find(entry => entry.id === id)!;
    const wrap = item('source-wrap'), numbers = item('source-line-numbers');
    expect([wrap.label, wrap.type, wrap.checked]).toEqual(['Wrap Source Lines', 'checkbox', settings.sourceWrap]);
    expect([numbers.label, numbers.type, numbers.checked]).toEqual(['Source Line Numbers', 'checkbox', settings.sourceLineNumbers]);
    wrap.click!(); numbers.click!();
    expect(patches).toEqual([{ sourceWrap: !settings.sourceWrap }, { sourceLineNumbers: !settings.sourceLineNumbers }]);
  }
  for (const id of ['source-wrap', 'source-line-numbers']) expect(commandDefinitions.some(command => command.id === id)).toBe(true);
});

test("writing menu items use the existing document and pane state", async () => {
  const source = await mainSource(), start = source.indexOf('function refreshWritingMenu(): void {');
  const body = source.slice(start, source.indexOf('\n}', start) + 2).replace('(): void', '()');
  const items = new Map(commandDefinitions.map(command => [command.id, { enabled: true }]));
  const doc = { readOnlyReason: null as string | null, reviewLocked: false, encoding: "utf8" };
  const paneModes = new Map([[0, 'read']]);
  const refresh = new Function('registry', 'frontmost', 'Menu', 'commandDefinitions', 'writingCommand', 'reviewMutation', `${body}; return refreshWritingMenu;`)(
    { get: () => doc }, { mainPane: { documentId: 1, paneId: 0 }, paneModes }, { getApplicationMenu: () => ({ getMenuItemById: (id: string) => items.get(id) }) }, commandDefinitions, writingCommand, reviewMutation);
  for (const [mode, readonly] of [['read', false], ['live', false], ['source', true], ['split', false]] satisfies [string, boolean][]) {
    paneModes.set(0, mode); doc.readOnlyReason = readonly ? 'Locked' : null; refresh();
    for (const command of commandDefinitions.filter(command => writingCommand(command.id))) {
      const fold = /^(?:un)?fold/.test(command.id);
      expect(items.get(command.id)?.enabled).toBe((mode !== 'read' || command.id === 'toggle-task') && (fold || !readonly));
    }
  }
  doc.reviewLocked = true;
  refresh();
  for (const command of commandDefinitions.filter(command => reviewMutation(command.id))) {
    expect(items.get(command.id)?.enabled).toBe(false);
  }
  expect(items.get('check-local-links')?.enabled).toBe(true);
});

test("Paste as Markdown returns converted text only for the active writable editor", async () => {
  const source = await mainSource();
  expect(source).not.toContain('"smd:clipboard-html"');
  const start = source.indexOf('handle("smd:paste-markdown", ');
  const callback = source.slice(start + 'handle("smd:paste-markdown", '.length, source.indexOf('\n  });', start) + 4)
    .replace('    const { pasteAsMarkdown } = await import("../shared/html-to-markdown.js");\n', '');
  const doc = { readOnlyReason: null as string | null, reviewLocked: false };
  const modes = new Map([[0, 'read']]);
  let reads = 0;
  let html = '<head><title>Junk</title></head><p>1. text</p>';
  let plain = '';
  const paste = new Function('ipcSession', 'context', 'currentSession', 'clipboard', 'pasteAsMarkdown', `return ${callback};`)(
    () => doc, () => ({ mainPane: { paneId: 0 }, paneModes: modes }), () => doc,
    { read: async () => { reads++; return html ? [{ types: ['text/html'], getType: async () => new Blob([html]) }] : []; }, readText: () => plain }, pasteAsMarkdown);
  expect(await paste(1)).toBeNull(); expect(reads).toBe(0);
  modes.set(0, 'live'); doc.readOnlyReason = 'Locked';
  expect(await paste(1)).toBeNull(); expect(reads).toBe(0);
  doc.readOnlyReason = null;
  doc.reviewLocked = true;
  expect(await paste(1)).toBeNull(); expect(reads).toBe(0);
  doc.reviewLocked = false;
  expect(await paste(1)).toEqual({ text: '1\\. text', table: false }); expect(reads).toBe(1);
  html = ''; plain = 'A\tB\n1\t2';
  expect(await paste(1)).toEqual({ text: '| A | B |\n| --- | --- |\n| 1 | 2 |', table: true });
});
