import type { EditorView } from "@codemirror/view";
import { createPane, noticeSaveMetadata } from "../../src/renderer/pane";
import { DEFAULT_SETTINGS, makeDocumentId, makePaneId, makeRevisionId } from "../../src/shared/types";
import type { RenderedBlocks } from "../../src/shared/render-core";
import { settleDocument } from "../../src/main/lifecycle";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
async function until(predicate: () => boolean, message: string) {
  for (let i = 0; i < 200; i++) { if (predicate()) return; await new Promise(resolve => setTimeout(resolve, 10)); }
  throw new Error(message);
}
export async function runBatch(input: { scenario: string; text: string; incoming: string; rendered: RenderedBlocks; updated: RenderedBlocks; html: string }) {
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  const template = document.querySelector<HTMLTemplateElement>("#pane-template")!;
  const root = template.content.firstElementChild!.cloneNode(true) as HTMLElement;
  for (const element of root.querySelectorAll<HTMLElement>("[id]")) element.dataset.element = element.id;
  document.querySelector("#stage")!.append(root);
  const api = {
    writingContext() {}, proseCounts: async () => ({ document: { words: 0, characters: 0 }, minutes: 1 }), menuCommands: async () => [], invokeMenu: async () => {},
    perfMarker() {}, documentReady() {}, paneMode() {}, releaseView() {}, editing() {}, setDirty() {}, edit() {},
    changes: async () => ({ kind: null, generation: 0, changes: { changed: [], deleted: [] } }),
    renderBlocks: async (text: string) => text === input.incoming ? input.updated : input.rendered,
    acceptDisk: async () => true,
  };
  Object.assign(window, { simplemd: api });
  const id = makeDocumentId(1), paneId = makePaneId(0);
  const pane = createPane(root, paneId, { active: () => true, changed() {}, tabs: () => [] });
  pane.settings({ ...DEFAULT_SETTINGS, autosave: false, mode: "source" });
  const payload = { ...input.rendered, documentId: id, paneId, revisionId: makeRevisionId(0), path: "/tmp/note.md", name: "note.md", baseUrl: "file:///tmp/", text: input.text, intent: "edit" as const };
  await pane.load(payload);
  if (input.scenario === "continuous typing") {
    const view = (root.querySelector(".cm-content") as HTMLElement & { cmTile: { root: { view: EditorView } } }).cmTile.root.view;
    const writes: string[] = [];
    Object.assign(api, { save: async (text: string) => {
      writes.push(text);
      return { documentId: id, revisionId: pane.flush().revisionId, path: payload.path, name: payload.name, baseUrl: payload.baseUrl, text };
    } });
    pane.settings({ ...DEFAULT_SETTINGS, autosave: true, mode: "source" });
    for (let i = 0; i < 13 && !writes.length; i++) {
      view.dispatch({ changes: { from: view.state.doc.length, insert: "!" } });
      await new Promise(resolve => setTimeout(resolve, 420));
    }
    assert(writes.length > 0 && writes[0]!.startsWith(input.text + "!"), "Continuous typing did not autosave");
    pane.suspend(); return true;
  }
  if (input.scenario.startsWith("missing")) {
    let attempt = 0;
    const requests: { text: string; saveAs: boolean; recreate: boolean }[] = [];
    Object.assign(api, { save: async (text: string, saveAs: boolean, _id: number, recreate = false) => {
      requests.push({ text, saveAs, recreate });
      if (++attempt === 1) return null;
      return { documentId: id, revisionId: pane.flush().revisionId, path: saveAs ? "/tmp/other.md" : payload.path, name: "note.md", baseUrl: payload.baseUrl, text };
    } });
    pane.diskChanged({ kind: "unavailable", message: "This file is missing or was moved." }, id);
    assert(pane.flush().dirty && pane.flush().conflict && pane.flush().unavailable, "Missing file did not retain a dirty buffer");
    assert(pane.flush().text === input.text, "Missing file changed the buffer");
    const banner = root.querySelector<HTMLElement>("[data-element=banner]")!;
    const buttons = [...banner.querySelectorAll("button")];
    assert(buttons.map(button => button.textContent).join(",") === "Recreate file,Save As…", "Recovery actions are missing");
    const button = buttons[input.scenario === "missing Save As" ? 1 : 0]!;
    button.click(); await until(() => !button.disabled, "Cancelled recovery stayed busy");
    assert(pane.flush().dirty && !banner.hidden, "Cancelled recovery discarded the buffer");
    button.click(); await until(() => !pane.flush().dirty, "Recovery did not accept the saved buffer");
    assert(requests.length === 2 && requests.every(request => request.text === input.text), "Recovery changed saved bytes");
    assert(requests.every(request => request.saveAs === (input.scenario === "missing Save As") && request.recreate === (input.scenario === "missing recreate")), "Recovery used the wrong save policy");
    assert(!pane.flush().conflict && !pane.flush().unavailable && banner.hidden, "Recovery left a missing-file conflict");
    pane.suspend(); return true;
  }
  if (input.scenario === "permissions") {
    const before = pane.flush();
    pane.diskChanged({ kind: "permissions", readOnlyReason: "This file is locked or not writable. Read only." }, id);
    assert(root.querySelector(".cm-content")?.getAttribute("contenteditable") === "false", "Read-only transition left editor writable");
    assert(pane.flush().text === before.text, "Permissions replaced the buffer");
    pane.diskChanged({ kind: "permissions" }, id);
    assert(root.querySelector(".cm-content")?.getAttribute("contenteditable") === "true", "Permission recovery left editor locked");
    assert(!pane.flush().conflict, "Permissions introduced a text conflict");
    pane.diskChanged({ kind: "unavailable", message: "This file is missing or was moved." }, id);
    pane.diskChanged({ kind: "text", text: input.incoming, readOnlyReason: "This file is locked or not writable. Read only." }, id);
    const reload = [...root.querySelectorAll<HTMLButtonElement>("[data-element=banner] button")].find(button => button.textContent === "Use disk version");
    assert(reload, "Reappearing read-only file lacks Reload"); reload.click();
    await until(() => !pane.flush().conflict, "Read-only reload did not settle");
    assert(!pane.flush().unavailable && pane.flush().text === input.incoming, "Read-only reload retained missing-file state");
    pane.command("undo");
    await until(() => pane.flush().text === input.text, "Undo did not restore the text before the read-only reload");
    assert(root.querySelector(".cm-content")?.getAttribute("contenteditable") === "false", "Undo unlocked the read-only editor");
    pane.suspend(); return true;
  }
  if (input.scenario === "metadata notice") {
    const result = { documentId: id, revisionId: makeRevisionId(0), path: payload.path, name: payload.name, baseUrl: payload.baseUrl, text: input.text, metadataCopyFailed: true };
    pane.saved(result);
    const toast = document.querySelector<HTMLElement>("#toast")!;
    assert(!toast.textContent?.includes("tags or extended attributes"), "Pane duplicated the app save notice");
    noticeSaveMetadata(result);
    assert(toast.textContent?.includes("tags or extended attributes"), "Metadata warning is missing");
    toast.textContent = "cleared";
    pane.saved(result); noticeSaveMetadata(result);
    assert(toast.textContent === "cleared", "Metadata warning repeated");
    const retained = pane.suspend();
    await pane.load(payload, retained);
    pane.saved(result); noticeSaveMetadata(result);
    assert(toast.textContent === "cleared", "Metadata warning repeated after tab restore");
    pane.suspend(); return true;
  }
  if (input.scenario.startsWith("reverted")) {
    // Stands in for the main process: only the text the disk holds can be accepted.
    let disk = input.text;
    const saves: string[] = [];
    Object.assign(api, {
      acceptDisk: async (text: string) => text === disk,
      save: async (text: string) => { saves.push(text); disk = text; return { documentId: id, revisionId: pane.flush().revisionId, path: payload.path, name: payload.name, baseUrl: payload.baseUrl, text }; },
    });
    const dirty = input.scenario === "reverted dirty";
    const view = (root.querySelector(".cm-content") as HTMLElement & { cmTile: { root: { view: EditorView } } }).cmTile.root.view;
    const type = () => view.dispatch({ changes: { from: view.state.doc.length, insert: "!" } });
    if (dirty) type();
    const local = pane.flush().text;
    const banner = root.querySelector<HTMLElement>("[data-element=banner]")!;
    // Another program wrote the incoming text and restored the original before it was accepted.
    pane.diskChanged({ kind: "text", text: input.incoming }, id);
    await new Promise(resolve => setTimeout(resolve, 60));
    assert(pane.flush().conflict && banner.hidden !== dirty, "An unaccepted change did not hold its conflict");
    // The main process then reports what the disk holds now.
    pane.diskChanged({ kind: "text", text: input.text }, id);
    await until(() => !pane.flush().conflict, "The restored file left the document in conflict");
    assert(banner.hidden, "The restored file left a conflict banner");
    assert(pane.flush().text === local && pane.flush().dirty === dirty, "The restored file changed the buffer");
    assert(root.querySelector(".cm-content")?.getAttribute("contenteditable") === "true", "The restored file left the editor locked");
    if (!dirty) type();
    pane.command("save");
    await until(() => saves.length === 1 && !pane.flush().dirty, "Saving did not resume");
    assert(saves[0] === input.text + "!" && disk === saves[0], "Saving wrote the wrong text");
    // Closing a tab and quitting both ask whether the document settles.
    assert(await settleDocument({ documentId: id, autosave: false, hasPath: true, flush: async () => pane.flush(), save: async () => false, choose: async () => "cancel" }), "The document cannot close or quit");
    pane.suspend(); return true;
  }
  const edit = async () => { pane.command("mode-source"); await until(() => !!root.querySelector(".cm-content"), "Editor did not mount"); await new Promise(resolve => setTimeout(resolve, 20)); };
  const read = async () => { pane.command("mode-read"); await until(() => root.dataset.view === "read", "Read did not mount"); };
  const local = input.text + "!";
  const explicit = input.scenario === "Use disk version" || input.scenario === "Keep mine";
  if (explicit) {
    const content = root.querySelector(".cm-content") as HTMLElement & { cmTile: { root: { view: EditorView } } };
    const view = content.cmTile.root.view;
    view.dispatch({ changes: { from: view.state.doc.length, insert: "!" } });
    assert(pane.flush().text === local && pane.flush().dirty, "Test did not create a dirty buffer");
  }
  await read();
  const retained = pane.suspend();
  assert(retained.editor, "Test did not retain an editor");
  await pane.load(payload, retained);
  pane.diskChanged({ kind: "text", text: input.incoming }, id);
  if (explicit) {
    const banner = root.querySelector<HTMLElement>("[data-element=banner]")!;
    await until(() => !banner.hidden, "Conflict actions were not offered");
    const button = [...banner.querySelectorAll("button")].find(button => button.textContent === input.scenario);
    assert(button, "Conflict choice is missing"); button.click();
    await until(() => !pane.flush().conflict, "Conflict choice was not accepted");
  } else await until(() => pane.flush().text === input.incoming, "Incoming text was not accepted");
  await edit();
  const expected = input.scenario === "Keep mine" ? local : input.incoming;
  assert(pane.flush().text === expected, "Retained editor replaced the chosen text");
  if (input.scenario === "Keep mine") {
    assert(pane.flush().dirty, "Keep mine lost the unsaved edit");
    pane.suspend(); return true;
  }
  const saved: string[] = [];
  Object.assign(api, { save: async (text: string) => {
    saved.push(text);
    return { documentId: id, revisionId: pane.flush().revisionId, path: payload.path, name: payload.name, baseUrl: payload.baseUrl, text };
  } });
  pane.settings({ ...DEFAULT_SETTINGS, autosave: true, mode: "source" });
  pane.command("undo");
  const original = explicit ? local : input.text;
  await until(() => pane.flush().dirty && pane.flush().text === original, "Undo did not restore the exact text before reload");
  await new Promise(resolve => setTimeout(resolve, 1100));
  assert(saved.length === 0, "Autosave wrote an undone reload to disk");
  pane.command("redo");
  await until(() => pane.flush().text === input.incoming && !pane.flush().dirty, "Redo did not restore the disk text");
  await read();
  const after = pane.suspend();
  assert(after.state.readText === input.incoming, "Suspend retained old text");
  assert(JSON.stringify(after.readBlocks) === JSON.stringify(input.updated.blocks), "Suspend retained the wrong read blocks");
  // A fresh load, including Back navigation, must discard all previous tab state.
  await pane.load({ ...payload, ...input.updated, text: input.incoming });
  await edit();
  assert(pane.flush().text === input.incoming, "Fresh load reused another source");
  pane.suspend();
  return true;
}
Object.assign(globalThis, { CorpusBrowser: { runBatch } });
