import { EditorView } from "@codemirror/view";
import { openPreparedDocument, settleDocument } from "../../src/main/lifecycle";
import type { Bridge } from "../../src/renderer/api";
import type { RenderedBlocks } from "../../src/shared/render-core";
import { TabLayout } from "../../src/shared/tab-layout";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRequestId, makeRevisionId, type DocumentId, type FlushResult, type Settings } from "../../src/shared/types";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
const paint = () => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())));
async function until(fn: () => boolean, message: string) {
  for (let i = 0; i < 300; i++) { if (fn()) return; await new Promise(resolve => setTimeout(resolve, 10)); }
  throw new Error(message);
}

/** The renderer runs as shipped. Main is stood in for by the real tab layout and the real settling rules. */
export async function runBatch(input: { rendered: RenderedBlocks; html: string; css: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  const style = document.createElement("style"); style.textContent = input.css; document.head.append(style);
  const on: Record<string, (...args: any[]) => void> = {};
  const listen = (name: string) => (cb: (...args: any[]) => void) => { on[name] = cb; };

  let settings: Settings = { ...DEFAULT_SETTINGS, tabStyle: "sidebar", autosave: true };
  const disk = new Map(["a.md", "b.md", "c.md"].map(name => [`/work/docs/${name}`, `Text of ${name}\n`]));
  const paths = new Map<DocumentId, string | null>();
  const layout = new TabLayout();
  const ready = new Set<DocumentId>();
  const opens: { name: string; inPlace: boolean }[] = [];
  const prompts: string[] = [];
  const listed: { id: DocumentId; painted: boolean }[] = [];
  let nextId = 1;
  let busy = 0;
  let answer: ((result: FlushResult) => void) | undefined;

  const nameOf = (file: string) => file.slice(file.lastIndexOf("/") + 1);
  const sync = () => on.layout!(structuredClone(layout.state));
  const create = (path: string | null) => { const id = makeDocumentId(nextId++); paths.set(id, path); return id; };
  function send(id: DocumentId): void {
    const path = paths.get(id)!;
    on.doc!({ ...input.rendered, documentId: id, paneId: makePaneId(0), revisionId: makeRevisionId(0), path, name: path ? nameOf(path) : "Untitled", baseUrl: path ? "file:///work/docs/" : null, text: path ? disk.get(path)! : "", intent: path ? "read" : "edit" });
  }
  const settle = (id: DocumentId) => {
    const path = paths.get(id)!;
    return settleDocument({
      documentId: id,
      autosave: () => settings.autosave,
      hasPath: true,
      flush: () => new Promise<FlushResult>(resolve => {
        // As in main, the text on disk decides whether the buffer is dirty.
        answer = result => resolve({ ...result, dirty: result.text !== disk.get(path) });
        on.flush!(makeRequestId(1), id);
      }),
      save: async text => {
        disk.set(path, text);
        on.saved!({ documentId: id, revisionId: makeRevisionId(0), path, name: nameOf(path), baseUrl: "file:///work/docs/", text });
        return true;
      },
      choose: async () => { prompts.push("unsaved"); return "cancel"; },
      resolveConflict: async () => { prompts.push("conflict"); return "cancel"; },
    });
  };
  async function openPath(file: string, _intent?: string, inPlace = false, current?: DocumentId): Promise<boolean> {
    opens.push({ name: nameOf(file), inPlace });
    const existing = layout.state.tabs.find(id => paths.get(id) === file);
    if (existing !== undefined) { layout.activate(existing); sync(); return true; }
    return openPreparedDocument({
      prepare: async () => create(file),
      transition: async operation => { busy++; on.transition!(true); try { return await operation(); } finally { on.transition!(false); busy--; } },
      settle: () => inPlace ? settle(current!) : Promise.resolve(true),
      refresh: async id => id,
      present: async id => {
        if (inPlace) { layout.replace(current!, id); on.closed!(current!); }
        send(id);
        if (!inPlace) layout.add(id);
        sync();
        await until(() => ready.has(id), `${nameOf(file)} did not paint`);
      },
    });
  }

  Object.assign(window, { simplemd: {
    proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }),
    menuCommands: async () => [], invokeMenu: async () => {}, setChromeVisible() {}, moveTab: async () => {},
    ready: async () => ({ settings, platform: "darwin", accent: "#0055aa" }),
    onContextMenu() {}, onNavigate() {}, onClosed: listen("closed"), onSaved: listen("saved"), onDiskChanged: listen("disk"),
    onTransition: listen("transition"), onFlushRequest: listen("flush"), onSettings: listen("settings"), onCommand: listen("command"),
    onDoc: listen("doc"), onLayout: listen("layout"), onFolderChanged: listen("folder"),
    flushResponse: (_request: unknown, result: FlushResult) => answer!(result),
    perfMarker() {}, documentReady: (id: DocumentId) => { ready.add(id); }, paneMode() {}, releaseView() {}, editing() {}, setDirty() {},
    edit: async () => true, save: async () => null, acceptDisk: async () => false,
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }),
    gitStatus: async () => ({ available: false, reason: "" }),
    renderBlocks: async () => input.rendered, mdxRanges: async () => ({ ranges: [] }),
    readFindText: async () => "", writeFindText: async () => {},
    setSettings: async (patch: Partial<Settings>) => { settings = { ...settings, ...patch }; on.settings!(settings); },
    activateTab: async (id: DocumentId) => { layout.activate(id); sync(); },
    openPath,
    command() {},
    folderFiles: async (id: DocumentId) => {
      listed.push({ id, painted: ready.has(id) });
      const path = paths.get(id);
      if (!path) return null;
      const files = [...disk.keys()].toSorted().map(file => ({ name: nameOf(file), path: file }));
      return { folder: "docs", files, more: 0 };
    },
  } satisfies Partial<Record<keyof Bridge, unknown>> });

  await import("../../src/renderer/app");
  await until(() => !!on.doc && !!on.layout && !!on.settings && !!on.command, "App did not boot");
  const first = create("/work/docs/a.md");
  send(first); layout.add(first); sync();

  const panel = document.querySelector<HTMLElement>("#folder-files")!;
  const rows = () => [...panel.querySelectorAll<HTMLButtonElement>(".folder-file")];
  const row = (name: string) => rows().find(node => node.getAttribute("aria-label") === name)!;
  const current = () => panel.querySelector("[aria-current]")?.getAttribute("aria-label");
  const visible = () => panel.getClientRects().length > 0;
  const active = () => paths.get(layout.active!.documentId);
  const tabs = () => layout.state.tabs.map(id => nameOf(paths.get(id) ?? "Untitled"));
  const button = () => document.querySelector<HTMLElement>('[data-active="true"] [data-element="folder-button"]')!;
  const setSettings = async (patch: Partial<Settings>) => { await window.simplemd.setSettings(patch); await paint(); };
  const click = (name: string, init: MouseEventInit = {}) => row(name).dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, detail: 1, ...init }));
  const showing = async (file: string) => {
    await until(() => !busy && active() === file && current() === nameOf(file) && ready.has(layout.active!.documentId), `${file} is not shown`);
    // The pane finishes its own side of the open one turn after main does.
    await paint();
  };
  const editor = () => EditorView.findFromDOM(document.querySelector<HTMLElement>('[data-active="true"] .cm-editor')!)!;
  async function type(text: string): Promise<void> {
    on.command!("mode-source", layout.active!.documentId);
    await until(() => !!document.querySelector('[data-active="true"] .cm-content[contenteditable="true"]'), "Editor did not open");
    editor().dispatch({ changes: { from: editor().state.doc.length, insert: text } });
    await paint();
  }

  // Listing: sidebar section, current file marked, nothing read before the document painted.
  await until(() => rows().length === 3 && visible(), "Folder list did not appear");
  assert(listed.length && listed.every(call => call.painted), "The folder was read before the document painted");
  assert(current() === "a.md" && rows().filter(node => node.tabIndex === 0).length === 1, "Current file or tab stop is wrong");
  assert(document.querySelector("#tabs")!.compareDocumentPosition(panel) & Node.DOCUMENT_POSITION_FOLLOWING, "The list does not follow the tabs in focus order");
  assert(panel.getBoundingClientRect().top >= document.querySelector("#tabs")!.getBoundingClientRect().bottom - 1, "The list is not under the tabs");
  assert(!button().getClientRects().length, "The sidebar needs no toolbar button");

  // A plain click replaces the tab, and Back returns.
  click("b.md"); await showing("/work/docs/b.md");
  assert(tabs().join() === "b.md" && opens.at(-1)!.inPlace, "A plain click did not open in place");
  const back = document.querySelector<HTMLElement>('[data-active="true"] [data-element="nav-back"]')!;
  await until(() => !back.hidden, "Back did not appear");
  back.click(); await showing("/work/docs/a.md");

  // Unsaved text is saved before the tab moves on.
  await type("kept by autosave");
  click("b.md"); await showing("/work/docs/b.md");
  assert(disk.get("/work/docs/a.md")!.endsWith("kept by autosave") && !prompts.length, "Autosave did not keep the text on switching");

  // Without autosave the switch asks, and Cancel leaves the text where it was.
  await setSettings({ autosave: false });
  await type("not yet saved");
  click("c.md"); await until(() => prompts.length === 1, "Switching did not ask about unsaved text");
  await paint();
  assert(active() === "/work/docs/b.md" && editor().state.doc.toString().endsWith("not yet saved"), "Cancel lost the unsaved text");
  assert(disk.get("/work/docs/b.md") === "Text of b.md\n", "Cancel wrote the file");

  // A conflict is asked about too, never skipped.
  on.disk!({ kind: "text", text: "Someone else wrote this\n" }, layout.active!.documentId);
  disk.set("/work/docs/b.md", "Someone else wrote this\n");
  await paint();
  click("c.md"); await until(() => prompts.at(-1) === "conflict", "Switching skipped a conflict");
  await paint();
  assert(active() === "/work/docs/b.md" && editor().state.doc.toString().endsWith("not yet saved"), "A conflict lost the unsaved text");

  // Command-click opens a new tab and leaves the unsaved one alone.
  const asked = prompts.length;
  click("c.md", { metaKey: true }); await showing("/work/docs/c.md");
  assert(tabs().join() === "b.md,c.md" && !opens.at(-1)!.inPlace && prompts.length === asked, "Command-click did not open a quiet new tab");

  // An open file focuses its tab, with its text intact.
  const count = opens.length;
  click("b.md"); await showing("/work/docs/b.md");
  assert(opens.length === count && tabs().join() === "b.md,c.md", "An open file was opened again");
  await until(() => !!document.querySelector('[data-active="true"] .cm-editor') && editor().state.doc.toString().endsWith("not yet saved"), "Returning to a tab lost its text");

  // Keyboard: next and previous, and the list itself.
  on.command!("next-folder-file"); await showing("/work/docs/c.md");
  on.command!("previous-folder-file"); await showing("/work/docs/b.md");
  on.command!("folder-files"); await until(() => document.activeElement === row("b.md"), "The command did not focus the current file");
  row("b.md").dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true, cancelable: true }));
  assert(document.activeElement === row("c.md") && row("c.md").tabIndex === 0 && row("b.md").tabIndex === -1, "Arrow keys did not move through the list");

  // Collapsing is saved.
  const heading = panel.querySelector<HTMLButtonElement>(".folder-heading")!;
  heading.click(); await until(() => settings.folderFilesCollapsed && !row("c.md").getClientRects().length, "The list did not collapse");
  assert(heading.getAttribute("aria-expanded") === "false" && visible(), "The collapsed heading is wrong");
  heading.click(); await until(() => !!row("c.md").getClientRects().length, "The list did not expand");

  // It follows the folder.
  disk.set("/work/docs/d.md", "New\n"); on.folder!(layout.active!.documentId);
  await until(() => rows().length === 4, "A new file did not appear");

  // In a long folder the current file is scrolled into sight.
  const extra = Array.from({ length: 80 }, (_, i) => `/work/docs/a-${i}.md`);
  for (const file of extra) disk.set(file, "");
  on.folder!(layout.active!.documentId);
  await until(() => rows().length === 84, "The long folder was not listed");
  layout.activate(layout.state.tabs.find(id => paths.get(id) === "/work/docs/c.md")!); sync();
  await showing("/work/docs/c.md");
  const inSight = (name: string) => {
    const list = panel.querySelector(".folder-list")!.getBoundingClientRect(), at = row(name).getBoundingClientRect();
    return at.top >= list.top - 1 && at.bottom <= list.bottom + 1;
  };
  await until(() => inSight("c.md"), "The current file is out of sight");
  // A new tab takes room from the list after it has scrolled.
  click("d.md", { metaKey: true }); await showing("/work/docs/d.md");
  await until(() => tabs().length === 3 && document.querySelectorAll("#tabs .tab").length === 3, "The new tab was not drawn");
  await paint();
  assert(inSight("d.md"), "A new tab pushed the current file out of sight");
  for (const file of extra) disk.delete(file);
  on.folder!(layout.active!.documentId);
  await until(() => rows().length === 4, "Removed files stayed listed");

  // Top tabs: a toolbar button opens the same list, and no row is added.
  click("c.md"); await showing("/work/docs/c.md");
  const stage = document.querySelector("#stage")!;
  await setSettings({ tabStyle: "top" });
  const stageTop = stage.getBoundingClientRect().top;
  assert(!visible() && button().getClientRects().length, "Top tabs should show only the button");
  button().click(); await until(() => visible() && document.activeElement === row("c.md"), "The button did not open the list");
  assert(stage.getBoundingClientRect().top === stageTop, "The list moved the page");
  click("d.md"); await showing("/work/docs/d.md");
  assert(!visible(), "The menu stayed open after a choice");

  // Off: no list, no button, and the folder is not read.
  await setSettings({ folderFiles: false });
  const reads = listed.length;
  assert(!button().getClientRects().length && !document.body.dataset.folderFiles, "Off still shows the button");
  const tab = (file: string) => layout.state.tabs.find(id => paths.get(id) === file)!;
  layout.activate(tab("/work/docs/b.md")); sync();
  await paint(); await paint();
  on.folder!(layout.active!.documentId); window.dispatchEvent(new Event("focus")); await paint();
  await setSettings({ tabStyle: "sidebar" });
  assert(listed.length === reads && !visible(), "Off still reads or shows the folder");
  await setSettings({ folderFiles: true });
  await until(() => visible() && current() === "b.md", "Turning it back on did not show the list");

  // Untitled text has no folder.
  const note = create(null); send(note); layout.add(note); sync();
  await until(() => !visible(), "An untitled file shows a folder list");

  // One file alone has nothing to switch to.
  for (const file of disk.keys()) if (!file.endsWith("/d.md")) disk.delete(file);
  layout.activate(tab("/work/docs/d.md")); sync();
  await paint(); await paint();
  assert(!visible() && !document.body.dataset.folderFiles, "A lone file shows a list");

  return { listing: true, inPlace: true, unsaved: true, newTab: true, openTab: true, keyboard: true, topTabs: true, off: true };
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
