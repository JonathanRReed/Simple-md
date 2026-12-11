import { isDocumentId, makeDocumentId, type DiskChange, type DocumentId, type RevisionId, type RequestId } from "./shared/types.js";
import { applyBlockDelta, isBlockDelta } from "./shared/block-delta.js";
import type { RenderedBlock } from "./shared/render-core.js";
import type { DocumentEdit } from "./shared/document-edit.js";
import { contextBridge, ipcRenderer, webUtils } from "electron";

const on = <T extends unknown[]>(channel: string, cb: (...args: T) => void) => {
  ipcRenderer.on(channel, (_e, ...args) => cb(...(args as T)));
};

let performanceTracing = false;
on("smd:performance-tracing", (enabled: unknown) => { performanceTracing = enabled === true; });
let activeDocumentId = makeDocumentId(0);
const renderStates = new Map<DocumentId, RenderedBlock[]>();
const viewGenerations = new Map<DocumentId, number>();

contextBridge.exposeInMainWorld("simplemd", {
  setChromeVisible: (visible: boolean) => ipcRenderer.send("smd:chrome-visible", visible),
  moveTab: (id: DocumentId, pinned: boolean, before?: DocumentId) => ipcRenderer.invoke("smd:move-tab", id, pinned, before),
  // Known before the first message arrives, so panes created early still show this platform's shortcuts.
  platform: process.platform,
  ready: () => ipcRenderer.invoke("smd:ready"),

  readFindText: () => ipcRenderer.invoke("smd:find-read"),
  writeFindText: (text: string) => ipcRenderer.invoke("smd:find-write", text),
  onContextMenu: (cb: (context: import("./shared/native-context.js").NativeContext) => void) => on("smd:context-request", cb),
  contextMenu: (context: import("./shared/native-context.js").NativeContext, id: DocumentId, heading?: string, viewImage?: boolean, copyTable?: boolean) => ipcRenderer.invoke("smd:context-menu", context, id, heading, viewImage, copyTable),
  onLayout: (cb: (state: import("./shared/tab-layout.js").TabLayoutState) => void) => on("smd:layout", (state: import("./shared/tab-layout.js").TabLayoutState) => {
    const active = state.panes.find(p => p.paneId === state.activePane);
    if (active) activeDocumentId = active.documentId;
    cb(state);
  }),
  onNavigate: (cb: (id: DocumentId, target: import("./shared/types.js").DocumentLocation) => void) => on("smd:navigate", cb),
  onClosed: (cb: (id: DocumentId, remember?: boolean) => void) => on("smd:closed", (id: DocumentId, remember?: boolean) => { renderStates.delete(id); viewGenerations.delete(id); cb(id, remember); }),
  releaseView: (id: DocumentId) => { renderStates.delete(id); viewGenerations.set(id, (viewGenerations.get(id) ?? 0) + 1); ipcRenderer.send("smd:release-view", id); },
  activateTab: async (id: DocumentId) => { await ipcRenderer.invoke("smd:activate-tab", id); activeDocumentId = id; },
  paneMode: (id: number, mode: string) => ipcRenderer.send("smd:pane-mode", id, mode),
  focusPane: async (id: number) => {
    const documentId: unknown = await ipcRenderer.invoke("smd:focus-pane", id);
    if (isDocumentId(documentId)) activeDocumentId = documentId;
  },
  pinMounted: (id: DocumentId) => ipcRenderer.send("smd:pin-mounted", id),
  wake: (id: DocumentId) => ipcRenderer.invoke("smd:wake", id),
  closeTab: (id: DocumentId) => ipcRenderer.invoke("smd:close-tab", id),
  tabContextMenu: (id: DocumentId) => ipcRenderer.invoke("smd:tab-context-menu", id),
  onDoc: (cb: (doc: { documentId: DocumentId }) => void) => on("smd:doc", (doc: { documentId: DocumentId }) => { activeDocumentId = doc.documentId; cb(doc); }),
  onSettings: (cb: (s: unknown) => void) => on("smd:settings", cb),
  onNotice: (cb: (message: string) => void) => on("smd:notice", cb),
  onCommand: (cb: (cmd: string, id?: DocumentId) => void) => on("smd:cmd", cb),
  onDiskChanged: (cb: (change: DiskChange, documentId: DocumentId) => void) => on("smd:disk-changed", cb),
  onFollow: (cb: (id: DocumentId, update: import("./shared/types.js").FollowUpdate) => void) => on("smd:follow", cb),
  onTransition: (cb: (busy: boolean) => void) => on("smd:transition", cb),
  onSaved: (cb: (result: unknown) => void) => on("smd:saved", cb),
  onFlushRequest: (cb: (id: RequestId, documentId: DocumentId) => void) => on("smd:flush-request", cb),

  flushResponse: (id: RequestId, result: import("./shared/types.js").FlushResult) =>
    ipcRenderer.send("smd:flush-response", id, result),
  setDirty: (dirty: boolean, documentId: DocumentId, revisionId: RevisionId) => ipcRenderer.send("smd:dirty", dirty, documentId, revisionId),
  edit: (change: DocumentEdit, documentId: DocumentId, revisionId: RevisionId) => ipcRenderer.invoke("smd:edit", change, documentId, revisionId),
  editing: (documentId: DocumentId) => ipcRenderer.send("smd:editing", documentId),
  perfMarker: (documentId: DocumentId, marker: string) => {
    if (performanceTracing) ipcRenderer.send("smd:perf-marker", documentId, marker, performance.timeOrigin + performance.now());
  },
  documentReady: (documentId: DocumentId) => ipcRenderer.send("smd:document-ready", documentId),
  acceptDisk: (value: string | number, documentId: DocumentId, automatic = false, revision?: RevisionId) => ipcRenderer.invoke("smd:accept-disk", value, documentId, automatic, revision),
  changes: (documentId: DocumentId, revisionId: RevisionId) => ipcRenderer.invoke("smd:changes", documentId, revisionId),
  markSeen: (documentId: DocumentId, revisionId: RevisionId, watchOnly = false) => ipcRenderer.invoke("smd:mark-seen", documentId, revisionId, watchOnly),
  gitStatus: (documentId: DocumentId) => ipcRenderer.invoke("smd:git-status", documentId),
  headChanges: (documentId: DocumentId, enabled: boolean) => ipcRenderer.invoke("smd:head-changes", documentId, enabled),

  mdxRanges: (_text: string | undefined, documentId: DocumentId, revisionId: RevisionId) => ipcRenderer.invoke("smd:mdx-ranges", documentId, revisionId),
  nextBlocks: (stream: number, documentId: DocumentId) => ipcRenderer.invoke("smd:next-blocks", stream, documentId),
  renderBlocks: async (_text: string | undefined, documentId: DocumentId, revisionId: RevisionId) => {
    const generation = viewGenerations.get(documentId) ?? 0;
    const delta: unknown = await ipcRenderer.invoke("smd:render-blocks", documentId, revisionId, renderStates.has(documentId));
    if (!isBlockDelta(delta)) throw new Error("Invalid block delta");
    const result = applyBlockDelta(renderStates.get(documentId) ?? [], delta);
    if (generation === (viewGenerations.get(documentId) ?? 0)) renderStates.set(documentId, result.blocks);
    return result;
  },
  renderFragment: (text: string, documentId: DocumentId, revisionId: RevisionId) => ipcRenderer.invoke("smd:render-fragment", text, documentId, revisionId),
  save: (text: string, forceDialog: boolean, documentId: DocumentId, recreate = false) => ipcRenderer.invoke("smd:save", text, forceDialog, documentId, recreate),
  setReviewLocked: (id: DocumentId, locked: boolean, revision: RevisionId) => ipcRenderer.invoke("smd:review-lock", id, locked, revision),
  onReviewLock: (cb: (id: DocumentId, locked: boolean) => void) => on("smd:review-lock", cb),
  saveCopy: (text: string, documentId: DocumentId) => ipcRenderer.invoke("smd:save-copy", text, documentId),
  proseCounts: (_text: string, selection: { from: number; to: number } | undefined, mdx: boolean, id: DocumentId, revision: RevisionId, selectedText?: string) => ipcRenderer.invoke("smd:prose-counts", selection, mdx, id, revision, selectedText),
  menuCommands: () => ipcRenderer.invoke("smd:menu-commands"),
  invokeMenu: (id: string) => ipcRenderer.invoke("smd:invoke-menu", id),
  renderClipboard: (text: string, id: DocumentId, revision: RevisionId) => ipcRenderer.invoke("smd:clipboard-render", text, id, revision),
  checkLocalLinks: (id: DocumentId, revision: RevisionId) => ipcRenderer.invoke("smd:check-local-links", id, revision),
  pasteMarkdown: (id: DocumentId) => ipcRenderer.invoke("smd:paste-markdown", id),
  readImageStatus: (url: string, documentId: DocumentId) => ipcRenderer.invoke("smd:read-image-status", url, documentId),
  writeClipboard: (text: string, html?: string) => ipcRenderer.invoke("smd:clipboard-write", text, html),
  pickImage: (id: DocumentId) => ipcRenderer.invoke("smd:pick-image", id),
  insertDroppedImage: async (file: File, id: DocumentId) => {
    const image = webUtils.getPathForFile(file);
    if (image) return ipcRenderer.invoke("smd:drop-image", image, id);
  },
  saveImage: (bytes: Uint8Array, ext: string, documentId: DocumentId) => ipcRenderer.invoke("smd:save-image", bytes, ext, documentId),
  prepareDragExport: (text: string, documentId: DocumentId, revisionId: RevisionId, format: "html" | "pdf") => ipcRenderer.invoke("smd:prepare-drag-export", text, documentId, revisionId, format),
  startDragExport: (documentId: DocumentId, revisionId: RevisionId, token: string) => ipcRenderer.send("smd:start-drag-export", documentId, revisionId, token),
  exportPdf: (text: string, documentId: DocumentId) => ipcRenderer.invoke("smd:export-pdf", text, documentId),
  exportHtml: (text: string, documentId: DocumentId) => ipcRenderer.invoke("smd:export-html", text, documentId),
  print: (text: string, documentId: DocumentId) => ipcRenderer.invoke("smd:print", text, documentId),

  onQuicklyResults: (cb: (request: number, matches: import("./shared/open-quickly.js").QuicklyMatch[]) => void) => {
    const listener = (_event: Electron.IpcRendererEvent, request: number, matches: import("./shared/open-quickly.js").QuicklyMatch[]) => cb(request, matches);
    ipcRenderer.on("smd:quickly-results", listener);
    return () => ipcRenderer.removeListener("smd:quickly-results", listener);
  },
  quicklyQuery: (query: string, scope: string, request: number) => ipcRenderer.invoke("smd:quickly-query", query, scope, request),
  quicklyClose: () => ipcRenderer.send("smd:quickly-close"),
  quicklyOpen: (file: string, otherPane: boolean) => ipcRenderer.invoke("smd:quickly-open", file, otherPane),
  folderFiles: (id: DocumentId) => ipcRenderer.invoke("smd:folder-files", id),
  onFolderChanged: (cb: (id: DocumentId) => void) => on("smd:folder-changed", cb),
  onHeadChanged: (cb: (id: DocumentId) => void) => on("smd:head-changed", cb),
  openDialog: () => ipcRenderer.invoke("smd:open-dialog"),
  openPath: (p: string, intent?: "read" | "edit", inPlace = false, documentId = activeDocumentId, logicalPath?: string) => ipcRenderer.invoke("smd:open-path", p, intent, documentId, inPlace, logicalPath),
  openLink: (href: string, intent?: "read" | "edit", newTab = false, documentId = activeDocumentId, keyboard = false) => ipcRenderer.invoke("smd:open-link", href, intent, documentId, newTab, keyboard),
  setSettings: (patch: unknown) => ipcRenderer.invoke("smd:set-settings", patch),
  defaultAppStatus: () => ipcRenderer.invoke("smd:default-app-status"),
  command: (cmd: string, documentId = activeDocumentId) => ipcRenderer.send("smd:command", cmd, documentId),
  hide: () => ipcRenderer.send("smd:hide", activeDocumentId),
  pathForFile: (f: File) => webUtils.getPathForFile(f),
});
