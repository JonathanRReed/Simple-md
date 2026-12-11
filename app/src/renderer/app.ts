import { windowKeyCommand } from "./window-keymap.js";
import { paperSize, printableHeight } from "../shared/paper-size.js";
import { addPrintTitle, printLanguage, selectLightPrintPictures } from "./print-title.js";
import { opensAsText, refusedFile } from "../shared/open-policy.js";
import { tabRows } from "../shared/tab-presentation.js";
import { createTabBar } from "./tab-bar.js";
import { createWindowChrome } from "./window-chrome.js";
import type { TabLayoutState } from "../shared/tab-layout.js";
import { DEFAULT_SETTINGS, FOLLOW_NOTICE, type DiskChange, type DocPayload, type DocumentId, type PaneId, type Settings } from "../shared/types.js";
import { bridge } from "./api.js";
import { createPane, noticeSaveMetadata, type DormantDocument, type PaneController } from "./pane.js";
import { applyDocumentStyle } from "./document-style.js";
import { mountRenderedHtml, updateFragments } from "./author-html.js";
import { renderDiagrams } from "./diagrams.js";
import { closeOverlays, openPicker, toast } from "./ui.js";
import { createWelcome } from "./welcome.js";
import { armMotion, capturePaneBounds, configureMotion, flipPaneBounds } from "./motion.js";

const api = bridge();
const printMode = new URLSearchParams(location.search).get("print");
const windowChrome = printMode === null ? createWindowChrome(api) : undefined;
const stage = document.querySelector<HTMLElement>("#stage")!;
const strip = document.querySelector<HTMLElement>("#tabs")!;
const tabBar = printMode === null ? createTabBar(strip, document.querySelector<HTMLElement>("#sidebar-divider")!, api) : undefined;
// The folder list loads after the first document has painted, so launch pays nothing for it.
let folderFiles: import("./folder-files.js").FolderFiles | undefined;
let folderLoading = false;
let tabFrame = 0;
let tabTimer: ReturnType<typeof setTimeout> | undefined;
const template = document.querySelector<HTMLTemplateElement>("#pane-template")!;
let settings: Settings = DEFAULT_SETTINGS;
let layout: TabLayoutState | undefined;
let firstPane = true;
// Closed positions belong to this window and expire with its renderer.
const closedReadingPositions = new Map<string, import("./scroll-sync.js").SourceAnchor>();
const documents = new Map<DocumentId, { payload: DocPayload; retained?: DormantDocument; disk?: DiskChange; pinMountPending?: boolean }>();
const panes = new Map<PaneId, { element: HTMLElement; controller: PaneController }>();
let windowTransition = false;
let welcome: ((settings: Settings) => void) | undefined;
const active = () => layout ? panes.get(layout.activePane)?.controller : undefined;
function applyWindowSettings(next: Settings): void {
  configureMotion(next);
  applyDocumentStyle(next);
  tabBar?.configure(next);
  windowChrome?.configure(next);
  document.documentElement.style.setProperty("--tab-accent", next.systemAccent ?? "Highlight");
  document.documentElement.dataset.theme = next.theme;
  document.documentElement.style.colorScheme = next.theme === "system" ? "light dark" : next.theme;
  document.documentElement.style.setProperty("--zoom", String(next.zoom));
}
// The editor module is loaded ahead of the first edit, never a dormant editor view. It waits for
// the first readable paint and then for idle time, so it does not compete with that paint.
let editorPreloaded = false;
function preloadEditor(): void {
  if (editorPreloaded) return;
  editorPreloaded = true;
  const mark = (marker: string) => { const id = active()?.documentId; if (id !== undefined) api.perfMarker(id, marker); };
  const load = () => { mark("editor-preload"); void import("./editor.js").then(() => mark("editor-ready")); };
  if (typeof requestIdleCallback === "function") requestIdleCallback(load, { timeout: 2000 });
  else setTimeout(load, 200);
}
function syncChrome(): void {
  if (!layout) return;
  const controller = active();
  const element = panes.get(layout.activePane)?.element;
  if (element?.dataset.documentPainted !== undefined) armMotion();
  if (element?.dataset.firstReadable !== undefined) preloadEditor();
  for (const key of ["documentPath", "documentPainted", "firstReadable", "fullyHighlighted", "renderComplete", "documentId", "revisionId"]) {
    if (element?.dataset[key] === undefined) delete document.documentElement.dataset[key];
    else document.documentElement.dataset[key] = element.dataset[key];
  }
  const windowTitle = document.querySelector<HTMLElement>(".tb-title")!;
  windowTitle.textContent = controller?.meta.name ?? "SimpleMD";
  if (controller?.meta.dirty) {
    const edited = document.createElement("span"); edited.className = "window-edited"; edited.textContent = "Edited";
    windowTitle.append(edited);
  }
  document.title = controller?.meta.name ?? "SimpleMD";
  windowTitle.title = controller?.meta.logicalPath ?? controller?.meta.path ?? "";
  if (settings.tabStyle === "sidebar") {
    // Let the document paint before populating sidebar rows. Coalesce load and dirty notifications.
    if (!tabFrame && tabTimer === undefined) tabFrame = requestAnimationFrame(() => {
      tabFrame = 0;
      tabTimer = setTimeout(() => { tabTimer = undefined; syncTabs(); }, 0);
    });
  } else {
    cancelAnimationFrame(tabFrame); tabFrame = 0;
    clearTimeout(tabTimer); tabTimer = undefined;
    syncTabs();
  }
  syncFolder();
  document.body.toggleAttribute("data-nav-back", element?.querySelector<HTMLElement>('[data-element="nav-back"]')?.hidden === false);
  for (const [id, pane] of panes) {
    // Only a viewport already marked is measured again, so a new document drops the line at no cost to first paint.
    const scrolled = pane.element.querySelector<HTMLElement>(".pane-viewport[data-scrolled]");
    if (scrolled) markScrolled(scrolled);
    pane.element.dataset.active = String(id === layout.activePane);
    for (const button of pane.element.querySelectorAll<HTMLButtonElement>(".layout-controls button")) {
      const command = button.dataset.command;
      button.setAttribute("aria-pressed", String(command === "toggle-tab-sidebar" ? settings.tabStyle === "sidebar" && !settings.sidebarCollapsed : layout.panes.length === 2 && layout.axis === (command === "split-panes" ? "horizontal" : "vertical")));
    }
    pane.controller.activeChanged(id === layout.activePane);
  }
}
async function openFolderFile(file: string, newTab: boolean): Promise<void> {
  // A file already open here keeps its tab, view and place.
  const open = layout?.tabs.find(id => tabMetaForPalette(id).path === file);
  if (open !== undefined) await api.activateTab(open);
  else await active()?.openSibling(file, newTab);
}
function focusDocument(): void { active()?.focus(false); }
function syncFolder(): void {
  const controller = active();
  const painted = !!layout && panes.get(layout.activePane)?.element.dataset.documentPainted !== undefined;
  const file = controller ? controller.meta.logicalPath ?? controller.meta.path : null;
  if (folderFiles) {
    folderFiles.configure(settings);
    folderFiles.show(controller?.documentId, file, painted);
    return;
  }
  const { folderFiles: list } = api;
  if (folderLoading || printMode !== null || !list || !settings.folderFiles || !painted || !file) return;
  folderLoading = true;
  const load = () => void import("./folder-files.js").then(({ createFolderFiles }) => {
    folderFiles = createFolderFiles(document.querySelector<HTMLElement>("#folder-files")!, { folderFiles: list, setSettings: patch => api.setSettings(patch) }, { open: openFolderFile, focusDocument });
    syncFolder();
  });
  if (typeof requestIdleCallback === "function") requestIdleCallback(load, { timeout: 500 });
  else setTimeout(load, 50);
}
function syncTabs(): void {
  if (!layout) return;
  const names = layout.tabs.map(id => {
    const mounted = [...panes.values()].find(p => p.controller.documentId === id)?.controller;
    const tab = documents.get(id);
    const meta = mounted?.meta ?? tab?.retained?.state.meta ?? tab?.payload;
    return { name: meta?.name ?? "Untitled", path: meta?.logicalPath ?? meta?.path ?? null, dirty: !!(mounted?.meta.dirty ?? tab?.retained?.state.dirty ?? tab?.payload.dirty) };
  });
  tabBar?.render(tabRows(layout, names));
}
function tabMetaForPalette(id: DocumentId) {
  const meta = [...panes.values()].find(p => p.controller.documentId === id)?.controller.meta
    ?? documents.get(id)?.retained?.state.meta ?? documents.get(id)?.payload;
  return meta ? { ...meta, path: meta.logicalPath ?? meta.path } : { name: "Untitled", path: null };
}
function stash(entry: { element: HTMLElement; controller: PaneController }): void {
  const tab = documents.get(entry.controller.documentId);
  const snapshot = entry.controller.suspend();
  if (tab) {
    tab.retained = snapshot;
    tab.payload = { ...tab.payload, text: snapshot.state.readText, revisionId: snapshot.state.revisionId, blocks: [], stream: undefined };
  }
}
const waking = new Set<DocumentId>();
const wakeAttempts = new Map<DocumentId, number>();
function setTabBusy(id: DocumentId, busy: boolean): void {
  const row = strip.querySelector<HTMLElement>(`.tab[aria-controls="document-${id}"]`);
  if (!row) return;
  if (busy) row.setAttribute("aria-busy", "true");
  else row.removeAttribute("aria-busy");
}
/** Asks main for the document of a restored tab, then shows it if its tab is still the one in a pane. */
function wake(id: DocumentId, attempt = 0): void {
  if (waking.has(id)) return;
  waking.add(id);
  wakeAttempts.set(id, attempt);
  setTabBusy(id, true);
  const requested = documents.get(id)?.payload;
  void api.wake(id).then(payload => {
    waking.delete(id);
    setTabBusy(id, false);
    const tab = documents.get(id);
    // The tab can close while its document is on the way.
    if (!tab) { wakeAttempts.delete(id); return; }
    const slot = layout?.panes.find(pane => pane.documentId === id);
    const entry = slot && panes.get(slot.paneId);
    if (payload.path !== tab.payload.path) {
      // Save As changed the path while wake was rendering the old one.
      if (entry && attempt < 3) wake(id, attempt + 1);
      else if (entry) toast(`Couldn’t reopen “${tab.payload.name}”.`, { action: { label: "Retry", run: () => wake(id, 0) } });
      return;
    }
    if (tab.payload !== requested && (requested?.readOnlyReason === FOLLOW_NOTICE || payload.readOnlyReason === FOLLOW_NOTICE) &&
        (tab.payload.revisionId > payload.revisionId ||
          payload.readOnlyReason === FOLLOW_NOTICE && tab.payload.readOnlyReason !== FOLLOW_NOTICE)) {
      if (entry && attempt < 3) wake(id, attempt + 1);
      return;
    }
    wakeAttempts.delete(id);
    if (tab.payload !== requested) {
      payload.dirty = tab.payload.dirty;
      payload.savedText = tab.payload.savedText;
    }
    documents.set(id, { payload, disk: tab.disk, pinMountPending: true });
    if (slot && entry && entry.controller.documentId !== id) { loadTab(entry, slot); syncChrome(); }
  }, () => {
    waking.delete(id);
    setTabBusy(id, false);
    const tab = documents.get(id);
    if (tab && layout?.panes.some(pane => pane.documentId === id)) {
      toast(`Couldn’t reopen “${tab.payload.name}”.`, { action: { label: "Retry", run: () => wake(id, 0) } });
    }
  });
}
/** Puts a tab's document in its pane. */
function loadTab(entry: { element: HTMLElement; controller: PaneController }, slot: TabLayoutState["panes"][number]): void {
  const tab = documents.get(slot.documentId);
  // A restored tab is a name until it is first shown. The document on screen stays until the new one has come.
  if (tab?.payload.dormant) { wake(slot.documentId); return; }
  if (entry.element.dataset.documentId !== undefined) stash(entry);
  if (!tab) return;
  entry.element.id = `document-${slot.documentId}`;
  entry.element.setAttribute("role", "tabpanel");
  entry.element.setAttribute("aria-label", tab.payload.name);
  const path = tab.retained ? null : tab.payload.path;
  const anchor = path && tab.payload.intent === "read" && !tab.payload.initialLocation ? closedReadingPositions.get(path) : undefined;
  if (path) closedReadingPositions.delete(path);
  const loading = entry.controller.load(tab.payload, tab.retained, anchor);
  if (tab.pinMountPending && entry.controller.documentId === slot.documentId) {
    if (tab.disk) { entry.controller.diskChanged(tab.disk, slot.documentId); tab.disk = undefined; }
    tab.pinMountPending = false;
    api.pinMounted(slot.documentId);
  }
  void loading.then(() => {
    const disk = tab.disk ?? tab.retained?.disk;
    if (disk && entry.controller.documentId === slot.documentId) {
      entry.controller.diskChanged(disk, slot.documentId); tab.disk = undefined;
      if (tab.retained) tab.retained.disk = undefined;
    }
    syncChrome();
  });
}
const stageDivider = document.createElement("div");
stageDivider.className = "split-divider";
stageDivider.setAttribute("role", "separator");
stageDivider.setAttribute("aria-label", "Resize panes");
stageDivider.setAttribute("aria-valuemin", "20");
stageDivider.setAttribute("aria-valuemax", "80");
stageDivider.setAttribute("aria-valuenow", "50");
stageDivider.tabIndex = 0;
stageDivider.hidden = true;
const stageRatioKey = (axis: "horizontal" | "vertical") => `simplemd:stage-ratio:${axis}`;
let stageRatio = 50;
function loadStageRatio(axis: "horizontal" | "vertical"): number {
  try {
    const saved = Number(window.localStorage.getItem(stageRatioKey(axis)));
    if (Number.isFinite(saved) && saved >= 20 && saved <= 80) return saved;
  } catch { /* ignore */ }
  return 50;
}
function applyStageSplit(axis: "horizontal" | "vertical", ratio: number, persist = false): void {
  stageRatio = Math.max(20, Math.min(80, Math.round(ratio)));
  stageDivider.setAttribute("aria-orientation", axis === "vertical" ? "horizontal" : "vertical");
  stageDivider.setAttribute("aria-valuenow", String(stageRatio));
  const mounted = [...stage.querySelectorAll<HTMLElement>(":scope > .document-pane")];
  if (mounted.length === 2) {
    mounted[0]!.style.flex = `${stageRatio} 1 0`;
    mounted[1]!.style.flex = `${100 - stageRatio} 1 0`;
    stageDivider.hidden = false;
    if (stageDivider.previousElementSibling !== mounted[0]) mounted[0]!.after(stageDivider);
  } else {
    for (const el of mounted) el.style.flex = "";
    stageDivider.hidden = true;
    stageDivider.remove();
  }
  if (persist) { try { window.localStorage.setItem(stageRatioKey(axis), String(stageRatio)); } catch { /* ignore */ } }
}
stageDivider.addEventListener("pointerdown", event => {
  if (event.button !== 0 || !layout || layout.panes.length !== 2) return;
  const axis = layout.axis;
  event.preventDefault();
  stageDivider.setPointerCapture(event.pointerId);
  stageDivider.dataset.dragging = "true";
  document.body.classList.add("resizing-split");
  document.body.dataset.splitAxis = axis;
  const rect = stage.getBoundingClientRect();
  const move = (e: PointerEvent) => {
    const size = axis === "vertical" ? rect.height : rect.width;
    if (size <= 0) return;
    const offset = axis === "vertical" ? e.clientY - rect.top : e.clientX - rect.left;
    applyStageSplit(axis, (offset / size) * 100);
  };
  const stop = () => {
    stageDivider.removeEventListener("pointermove", move);
    stageDivider.removeEventListener("pointerup", stop);
    stageDivider.removeEventListener("pointercancel", stop);
    delete stageDivider.dataset.dragging;
    document.body.classList.remove("resizing-split");
    delete document.body.dataset.splitAxis;
    applyStageSplit(axis, stageRatio, true);
  };
  stageDivider.addEventListener("pointermove", move);
  stageDivider.addEventListener("pointerup", stop);
  stageDivider.addEventListener("pointercancel", stop);
});
stageDivider.addEventListener("dblclick", () => { if (layout?.panes.length === 2) applyStageSplit(layout.axis, 50, true); });
stageDivider.addEventListener("keydown", event => {
  if (!layout || layout.panes.length !== 2) return;
  const axis = layout.axis;
  if (event.key === "Home") { event.preventDefault(); applyStageSplit(axis, 50, true); }
  else if (axis === "horizontal" && event.key === "ArrowLeft" || axis === "vertical" && event.key === "ArrowUp") { event.preventDefault(); applyStageSplit(axis, stageRatio - 4, true); }
  else if (axis === "horizontal" && event.key === "ArrowRight" || axis === "vertical" && event.key === "ArrowDown") { event.preventDefault(); applyStageSplit(axis, stageRatio + 4, true); }
});

function mountLayout(next: TabLayoutState): void {
  const bounds = layout && (layout.axis !== next.axis || layout.panes.length !== next.panes.length) ? capturePaneBounds() : new Map();
  closeOverlays();
  const previousActive = layout?.activePane;
  const previousPane = previousActive === undefined ? undefined : panes.get(previousActive);
  const previousDocument = previousPane?.controller.documentId;
  const paneHadFocus = previousPane?.element.contains(document.activeElement);
  for (const [id, entry] of panes) entry.controller.activeChanged(next.activePane === id && next.panes.some(slot => slot.paneId === id && slot.documentId === entry.controller.documentId));
  layout = next;
  stage.dataset.axis = next.axis;
  stage.dataset.panes = String(next.panes.length);
  for (const [id, entry] of panes) {
    if (!next.panes.some(p => p.paneId === id)) {
      stash(entry); entry.element.remove(); panes.delete(id);
    }
  }
  for (const slot of next.panes) {
    let entry = panes.get(slot.paneId);
    if (!entry) {
      const fragment = template.content.cloneNode(true) as DocumentFragment;
      const element = fragment.querySelector<HTMLElement>(".document-pane")!;
      for (const node of element.querySelectorAll<HTMLElement>("[id]")) {
        node.dataset.element = node.id;
        if (!firstPane) node.id = `${node.id}-${slot.paneId}`;
      }
      firstPane = false;
      element.dataset.paneId = String(slot.paneId);
      element.addEventListener("pointerdown", () => {
        if (layout?.activePane !== slot.paneId) void api.focusPane(slot.paneId);
      }, { capture: true });
      element.addEventListener("focusin", () => {
        if (layout?.activePane !== slot.paneId) void api.focusPane(slot.paneId);
      });
      stage.append(element);
      const controller = createPane(element, slot.paneId, {
        active: () => layout?.activePane === slot.paneId,
        changed: syncChrome,
        tabs: () => (layout?.tabs ?? []).map(id => ({ id, ...tabMetaForPalette(id) })),
        folder: () => {
          const open = new Set((layout?.tabs ?? []).map(id => tabMetaForPalette(id).path));
          return (folderFiles?.others() ?? []).filter(file => !open.has(file.path)).map(file => ({ label: file.name, hint: "This folder", run: (newTab?: boolean) => void openFolderFile(file.path, !!newTab) }));
        },
      });
      entry = { element, controller }; panes.set(slot.paneId, entry);
      new MutationObserver(records => {
        // Every typed key changes the revision and nothing else. The title, the tabs and the pane controls
        // do not depend on it, so only the copy of the revision on the root element is brought up to date.
        if (records.some(record => record.attributeName !== "data-revision-id")) syncChrome();
        else if (layout && panes.get(layout.activePane)?.element === element) {
          if (element.dataset.revisionId === undefined) delete document.documentElement.dataset.revisionId;
          else document.documentElement.dataset.revisionId = element.dataset.revisionId;
        }
      }).observe(element, { attributes: true, attributeFilter: ["data-document-path", "data-document-painted", "data-first-readable", "data-fully-highlighted", "data-render-complete", "data-document-id", "data-revision-id"] });
      controller.settings(settings);
      if (windowTransition) controller.transition(true);
    }
    if (entry.controller.documentId !== slot.documentId) loadTab(entry, slot);
    else if (entry.element.dataset.documentPainted !== undefined) {
      const id = slot.documentId;
      delete entry.element.dataset.firstReadable;
      delete entry.element.dataset.documentPainted;
      requestAnimationFrame(() => requestAnimationFrame(() => {
        if (entry?.controller.documentId === id) {
          const { logicalPath, path } = entry.controller.meta;
          const file = logicalPath ?? path ?? "";
          entry.element.dataset.firstReadable = file;
          entry.element.dataset.documentPainted = file;
          api.perfMarker(id, "first-readable"); api.documentReady(id);
        }
      }));
    }
  }
  applyStageSplit(next.axis, next.panes.length === 2 ? loadStageRatio(next.axis) : 50);
  syncChrome();
  if (!next.panes.length) welcome?.(settings);
  flipPaneBounds(bounds);
  const current = active();
  if ((previousActive !== next.activePane || paneHadFocus && previousDocument !== current?.documentId) && !strip.contains(document.activeElement)) {
    current?.focus(previousActive !== undefined);
  }
}

async function printView(): Promise<void> {
  document.body.classList.add("print");
  const fragment = template.content.cloneNode(true) as DocumentFragment;
  // Styles select panes by data-element, and the print page is one more copy of the template.
  for (const node of fragment.querySelectorAll<HTMLElement>("[id]")) node.dataset.element = node.id;
  stage.append(fragment);
  api.onPrintDoc((doc, s) => {
    applyWindowSettings(s);
    const article = document.querySelector<HTMLElement>("#doc")!;
    article.hidden = false;
    for (const block of doc.blocks) {
      const node = document.createElement("div"); mountRenderedHtml(node, block, s.remoteImages, doc.documentId); article.append(node);
    }
    addPrintTitle(article, doc);
    document.documentElement.lang = printLanguage(article) ?? "en";
    selectLightPrintPictures(article);
    document.documentElement.style.setProperty("--printable-height", printableHeight(paperSize(s.paperSize, navigator.language)));
    updateFragments(article);
    void (async () => {
      await renderDiagrams(article);
      const css = document.createElement("link"); css.rel = "stylesheet"; css.href = "katex.min.css";
      await new Promise<void>(resolve => { css.onload = () => resolve(); css.onerror = () => resolve(); document.head.append(css); });
      await document.fonts.ready;
      if (printMode !== "html") {
        let pending = 0;
        const decoding = [...article.querySelectorAll("img")].filter(image =>
          image.hasAttribute("src") || image.currentSrc || image.closest("picture")?.querySelector("source[srcset]")).map(async image => {
          image.loading = "eager";
          pending++;
          try { await image.decode(); } catch (error) { console.warn("simplemd: skipped print image", error); }
          finally { pending--; }
        });
        let deadline: ReturnType<typeof setTimeout> | undefined;
        await Promise.race([Promise.all(decoding), new Promise<void>(resolve => { deadline = setTimeout(resolve, 2000); })]);
        clearTimeout(deadline);
        if (pending) throw new Error("Timed out waiting for print images to load.");
      }
      api.printReady();
    })().catch(error => api.printReady(String(error)));
  });
}
const scrollers = ".scroller, .cm-scroller";
function markScrolled(viewport: HTMLElement): void {
  viewport.toggleAttribute("data-scrolled", [...viewport.querySelectorAll<HTMLElement>(scrollers)].some(node => node.scrollTop > 0 && node.getClientRects().length > 0));
}
async function boot(): Promise<void> {
  if (printMode !== null) { await printView(); return; }
  stage.addEventListener("scroll", event => {
    const viewport = event.target instanceof Element && event.target.matches(scrollers) && event.target.closest<HTMLElement>(".pane-viewport");
    if (viewport) markScrolled(viewport);
  }, { capture: true, passive: true });
  let contextTarget: PaneController | undefined;
  document.addEventListener("contextmenu", event => {
    contextTarget = [...panes.values()].find(p => event.target instanceof Node && p.element.contains(event.target))?.controller;
  });
  api.onContextMenu(context => { if (contextTarget) void contextTarget.contextMenu(context).catch(console.error); });
  // Panes read the platform when they are created, which can be before the ready reply.
  if (api.platform) document.body.dataset.platform = api.platform;
  api.onNavigate((id, target) => { const pane = [...panes.values()].find(entry => entry.controller.documentId === id); if (pane) void pane.controller.navigate(target).catch(console.error); });
  api.onDoc(payload => { documents.set(payload.documentId, { payload }); });
  api.onLayout(mountLayout);
  api.onClosed((id, remember) => {
    if (remember) {
      const mounted = [...panes.values()].find(entry => entry.controller.documentId === id)?.controller;
      const tab = documents.get(id);
      const path = mounted?.meta.path ?? tab?.retained?.state.meta.path ?? tab?.payload.path;
      const anchor = mounted?.readPosition() ?? tab?.retained?.anchors.read;
      if (path && anchor) {
        closedReadingPositions.delete(path);
        closedReadingPositions.set(path, anchor);
        if (closedReadingPositions.size > 24) closedReadingPositions.delete(closedReadingPositions.keys().next().value!);
      }
    }
    documents.delete(id);
  });
  api.onSaved(result => {
    noticeSaveMetadata(result);
    const tab = documents.get(result.documentId);
    const mounted = [...panes.values()].find(p => p.controller.documentId === result.documentId);
    if (mounted) mounted.controller.saved(result);
    else if (tab?.retained) {
      const changedPath = tab.retained.state.meta.path !== result.path;
      const incomingText = tab.disk?.kind === "text" || tab.retained.disk?.kind === "text";
      if (changedPath || !incomingText) {
        tab.retained.state.unavailableReason = result.unavailableReason;
        tab.retained.state.diskConflict = !!result.unavailableReason;
        tab.disk = result.unavailableReason ? { kind: "unavailable", message: result.unavailableReason } : undefined;
        tab.retained.disk = undefined;
      }
      tab.retained.state.savedText = result.text;
      tab.retained.state.dirty = !!tab.retained.state.unavailableReason || tab.retained.state.readText !== result.text;
      tab.retained.state.meta = result;
    } else if (tab) {
      const changedPath = tab.payload.path !== result.path;
      if (changedPath || tab.disk?.kind === "unavailable") {
        tab.disk = result.unavailableReason ? { kind: "unavailable", message: result.unavailableReason } : undefined;
      }
      const dormant = changedPath || tab.payload.dormant ? true : undefined;
      tab.payload = {
        ...tab.payload, dormant, path: result.path, name: result.name, baseUrl: result.baseUrl, revisionId: result.revisionId,
        text: dormant ? "" : result.text, dirty: !!result.unavailableReason, savedText: undefined,
        blocks: dormant ? [] : tab.payload.blocks, stream: dormant ? undefined : tab.payload.stream,
      };
    }
    syncChrome();
  });
  api.onReviewLock?.((id, locked) => {
    const tab = documents.get(id);
    const mounted = [...panes.values()].find(p => p.controller.documentId === id);
    if (tab) {
      tab.payload.reviewLocked = locked;
      if (!mounted && tab.retained) {
        tab.retained.state.reviewLocked = locked;
        tab.retained.state.reviewLockPending = undefined;
      }
    }
    mounted?.controller.reviewLockChanged(locked);
  });
  api.onDiskChanged((change, id) => {
    const mounted = [...panes.values()].find(p => p.controller.documentId === id);
    if (mounted) mounted.controller.diskChanged(change, id);
    else {
      const tab = documents.get(id);
      if (!tab) return;
      if (change.kind === "permissions") {
        tab.payload.readOnlyReason = change.readOnlyReason;
        if (tab.retained) tab.retained.state.readOnlyReason = change.readOnlyReason;
        if (tab.disk?.kind === "text") tab.disk.readOnlyReason = change.readOnlyReason;
        else if (!tab.disk) tab.disk = change;
      } else {
        tab.disk = change;
        const state = tab.retained?.state;
        // A hidden tab without unsaved edits has nothing to protect. It takes the new text when it is next shown, and may close.
        const clean = change.kind === "text" && !change.message && !!state && !state.diskConflict && !state.unavailableReason && state.readText === state.savedText;
        if (state && !clean) {
          state.diskConflict = true;
          if (change.kind === "unavailable") {
            state.unavailableReason = change.message;
            state.dirty = true;
          }
        }
      }
    }
  });
  api.onFollow?.((id, update) => {
    const tab = documents.get(id);
    if (!tab || update.revisionId < tab.payload.revisionId) return;
    const mounted = [...panes.values()].find(p => p.controller.documentId === id);
    const readOnlyReason = update.done ? undefined : FOLLOW_NOTICE;
    const dirty = update.done && !!update.text;
    tab.payload = { ...tab.payload, readOnlyReason, dirty, savedText: "", text: update.text, revisionId: update.revisionId,
      blocks: tab.retained || mounted ? [] : update.blocks ?? tab.payload.blocks, mdx: update.mdx ?? tab.payload.mdx };
    if (mounted) mounted.controller.follow(update);
    else if (tab.retained) {
      const state = tab.retained.state;
      Object.assign(state, { readOnlyReason, dirty, readText: update.text, revisionId: update.revisionId, lastGoodBlocks: null });
    }
    if (update.done) syncChrome();
  });
  api.onTransition(busy => { windowTransition = busy; for (const pane of panes.values()) pane.controller.transition(busy); });
  let quicklyLoading = false;
  let cachedOpenQuickly: typeof import("./open-quickly.js").openQuickly | undefined;
  function showQuickly(initialQuery = ""): void {
    if (quicklyLoading) return;
    closeOverlays();
    const tabs = (layout?.tabs ?? []).flatMap(id => { const file = tabMetaForPalette(id).path; return file ? [{ path: file, source: "tab" as const }] : []; });
    const seen = new Set<string>();
    const instant = [...tabs, ...settings.recents.map(path => ({ path, source: "recent" as const }))].filter(file => {
      if (!/\.(md|mdx|markdown|mdown|mkd)$/i.test(file.path) || seen.has(file.path)) return false;
      seen.add(file.path); return true;
    });
    const restore = document.activeElement instanceof HTMLElement ? document.activeElement : undefined;
    if (cachedOpenQuickly) {
      cachedOpenQuickly(api, settings.openQuicklyScope, instant, initialQuery, restore);
      return;
    }
    quicklyLoading = true;
    let closed = false;
    // Paint tabs and recents synchronously, before fetching the lazy search module.
    openPicker("Open Quickly", instant.slice(0, 200).map(file => {
      const at = Math.max(file.path.lastIndexOf("/"), file.path.lastIndexOf("\\"));
      return { label: file.path.slice(at + 1), parent: file.path.split(/[\\/]/).at(-2) || undefined, title: file.path, run: (otherPane?: boolean) => {
        void api.quicklyOpen(file.path, !!otherPane).then(opened => { if (!opened) toast("Couldn’t open this file."); }).catch(() => toast("Couldn’t open this file."));
      } };
    }), () => { closed = true; if (restore?.isConnected) restore.focus({ preventScroll: true }); });
    const input = document.querySelector<HTMLInputElement>("#picker-input")!;
    input.value = initialQuery;
    input.dispatchEvent(new Event("input"));
    void import("./open-quickly.js").then(({ openQuickly }) => {
      cachedOpenQuickly = openQuickly;
      if (closed) return;
      const query = document.querySelector<HTMLInputElement>("#picker-input")!.value.slice(0, 256);
      openQuickly(api, settings.openQuicklyScope, instant, query, restore);
    }).finally(() => { quicklyLoading = false; });
  }
  document.querySelector("#tab-search-button")!.addEventListener("click", () => showQuickly());
  const search = document.querySelector<HTMLInputElement>("#sidebar-search-input")!;
  const searchQuickly = () => { const query = search.value; search.value = ""; showQuickly(query); };
  search.addEventListener("click", searchQuickly);
  search.addEventListener("input", searchQuickly);
  search.addEventListener("keydown", event => { if (event.key === "Enter") { event.preventDefault(); searchQuickly(); } });
  api.onCommand((command, id) => {
    if (command === "open-quickly") { showQuickly(); return; }
    if (command === "folder-files") { closeOverlays(); void folderFiles?.reveal(); return; }
    if (command === "next-folder-file" || command === "previous-folder-file") { void folderFiles?.step(command === "next-folder-file" ? 1 : -1); return; }
    const target = id === undefined ? active() : [...panes.values()].find(pane => pane.controller.documentId === id)?.controller;
    target?.command(command);
  });
  api.onNotice?.(toast);
  api.onFolderChanged?.(id => folderFiles?.changed(id));
  api.onHeadChanged?.(id => {
    const mounted = [...panes.values()].find(p => p.controller.documentId === id);
    mounted?.controller.refreshHeadLive();
  });
  api.onSettings(next => {
    const modeChanged = settings.mode !== next.mode;
    settings = next;
    applyWindowSettings(next);
    syncChrome();
    if (!panes.size) welcome?.(next);
    for (const pane of panes.values()) pane.controller.settings(next);
    if (modeChanged) active()?.command(next.mode === "live" ? "mode-live" : next.mode === "source" ? "mode-source" : "mode-split");
  });
  api.onFlushRequest((request, id) => {
    const mounted = [...panes.values()].find(p => p.controller.documentId === id);
    const tab = documents.get(id);
    const state = tab?.retained?.state;
    if (mounted) {
      const result = mounted.controller.flush();
      if (windowTransition && result.pendingImage) toast("Wait for the image to finish inserting.");
      api.flushResponse(request, result);
    }
    else if (state) api.flushResponse(request, { documentId: id, revisionId: state.revisionId, dirty: state.dirty, conflict: state.diskConflict, unavailable: !!state.unavailableReason, text: state.readText });
    else if (tab && !tab.payload.dormant) api.flushResponse(request, { documentId: id, revisionId: tab.payload.revisionId, dirty: !!tab.payload.dirty, conflict: tab.disk?.kind === "text" || tab.disk?.kind === "unavailable", unavailable: tab.disk?.kind === "unavailable", text: tab.payload.text });
  });
  const ready = await api.ready();
  search.title = document.querySelector<HTMLButtonElement>("#tab-search-button")!.title = ready.platform === "darwin" ? "Open Quickly (⌘⇧O)" : "Open Quickly (Ctrl+Shift+O)";
  settings = ready.settings;
  document.body.dataset.platform = ready.platform;
  applyWindowSettings(settings);
  welcome = createWelcome(api, ready.platform);
  if (!panes.size) welcome(settings);
  document.addEventListener("keydown", e => {
    if (e.isComposing) return;
    if (document.querySelector("dialog[open]")) return;
    const mac = ready.platform === "darwin";
    const command = windowKeyCommand(e, mac);
    if (command) {
      e.preventDefault();
      api.command(command === "new-tab" ? "new" : command);
    } else if ((mac ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey) && !e.altKey && !e.shiftKey && /^[1-9]$/.test(e.key) && layout) {
      e.preventDefault();
      const index = Number(e.key) === 9 ? layout.tabs.length - 1 : Number(e.key) - 1;
      const id = layout.tabs[index];
      if (id !== undefined) void api.activateTab(id);
    }
  }, { capture: true });
  document.addEventListener("dragover", e => e.preventDefault());
  document.addEventListener("drop", e => {
    const handled = e.defaultPrevented; e.preventDefault();
    if (handled) return;
    const folders = new Set([...e.dataTransfer?.items ?? []].flatMap(item => {
      const entry = item.webkitGetAsEntry?.();
      return entry?.isDirectory ? [entry.name] : [];
    }));
    for (const file of e.dataTransfer?.files ?? []) {
      if (file.type.startsWith("image/")) continue;
      const path = api.pathForFile(file);
      if (folders.has(file.name)) toast("Drop a Markdown file here instead. SimpleMD only opens individual files.");
      else if (!opensAsText(path)) toast(refusedFile(path));
      else void api.openPath(path);
    }
  });
}
void boot();
