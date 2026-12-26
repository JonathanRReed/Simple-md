import { matchesAccelerator } from "./window-keymap.js";
import { resolveAuthorUrl } from "../shared/url-resolver.js";
import { FRAGMENT_PREFIX } from "../shared/sanitizer-policy.js";
import { commandDefinition, reviewMutation, commandAccelerator, shortcutHint } from "../shared/commands.js";
import type { BlockCommand } from "./block-commands.js";
import type { TableCommand } from "./table-source.js";
import { cloneReadSelection, selectedSource, selectedReadProse, selectedReadRange, stripClipboardFileUrls } from "./read-selection.js";
import { createProseCounter } from "./prose-counter.js";
import { bindFootnotePreview } from "./footnote-preview.js";
import { showReadImage, serializeSvg } from "./read-image-view.js";
import { extractSectionMarkdown } from "../shared/section-slice.js";
import { focusReader, readerFocus } from "./reader-focus.js";
import { isMdxDocument } from "../shared/open-policy.js";
import { fileLabels, tabLabel } from "../shared/tab-labels.js";
import { FirstAutosave } from "../shared/first-autosave.js";
import type { TextChange } from "../shared/document-edit.js";
import { publishEdit } from "./edit-sync.js";
import { showConflictComparison, type ConflictChoice } from "./conflict-comparison.js";
import { threeWayMerge } from "../shared/three-way-merge.js";
import { changeTarget, holdReadingPosition } from "./reading-anchor.js";
import { readTabBlocks } from "./read-tab.js";
import { containRenderedTables, renderedTableTSV } from "./table-scroll.js";
import { renderedHeadings } from "./outline-model.js";
import type { createOutlineRail } from "./outline-rail.js";
import { blockAnchor, restoreBlockAnchor, type SourceAnchor } from "./scroll-sync.js";
import type { HighlightState } from "../shared/change-highlights.js";
import { openRemovalPopover, paintReadWords, removalMark } from "./read-change-marks.js";
import { BlockAccumulator } from "../shared/block-update.js";
import type { MdxResult, RenderedBlocks } from "../shared/render-core.js";
import { moveReadFind } from "./ui.js";
import { inputHistory } from "./text-focus.js";
import { mountRenderedHtml, updateFragments, appendFragments, fragmentTarget, prepareReadImages, retryReadImages } from "./author-html.js";
import { makeDocumentId, makeRevisionId, type DiskChange, type DocumentId, type PaneId, type RevisionId, type Command, DEFAULT_SETTINGS, ENCODING_NOTICE, FOLLOW_NOTICE, PROSE_COUNT_MAX_CHARS, type DocPayload, type EditMode, type FollowUpdate, type ViewMode, type RenderedBlock, type Settings, type SaveResult } from "../shared/types.js";
import { bridge } from "./api.js";
import { destroyDiagrams, prepareFailedMath, renderDiagrams } from "./diagrams.js";
import { previewDelay } from "./preview-delay.js";
import { enterPanel, exitChrome } from "./motion.js";

import type { EditorHandle, EditorSnapshot, FormatKind } from "./editor.js";
import {
  type PickerItem,
  closeOverlays,
  closeReadFind,
  hideBanner as hidePaneBanner,
  isFindOpen,
  isPickerOpen,
  openPicker,
  openReadFind,
  showBanner as showPaneBanner,
  toast,
} from "./ui.js";

const metadataNotices = new Set<DocumentId>();
export function noticeSaveMetadata(result: SaveResult): void {
  if (!result.metadataCopyFailed || metadataNotices.has(result.documentId)) return;
  metadataNotices.add(result.documentId);
  toast("Saved, but tags or extended attributes could not be preserved.");
}

interface DocMeta {
  path: string | null;
  logicalPath?: string;
  name: string;
  baseUrl: string | null;
}

interface DocumentState {
  firstAutosave: FirstAutosave;
  meta: DocMeta;
  hasDoc: boolean;
  readText: string;
  savedText: string;
  readOnlyReason?: string;
  reviewLocked?: boolean;
  reviewLockPending?: symbol;
  dirty: boolean;
  diskConflict: boolean;
  unavailableReason?: string;
  diskSeq: number;
  autosaveHeld?: boolean;
  autosaveStarted?: number;
  reloadOriginal?: string;
  pendingReloads?: string[];
  saveFailure?: { message: string; count: number; retryAt: number };
  saveQueue: Promise<void>;
  editSync?: Promise<boolean>;
  revisionId: RevisionId;
  mdx?: MdxResult;
  lastGoodBlocks: RenderedBlock[] | null;
}
export interface DormantDocument {
  state: DocumentState;
  editor?: EditorSnapshot;
  view: "read" | "edit";
  mode: EditMode;
  anchors: Partial<Record<ViewMode, SourceAnchor>>;
  readBlocks: RenderedBlock[];
  readComplete: boolean;
  readPath: string | null;
  readRevision: RevisionId;
  back: NavigationEntry[];
  forward: NavigationEntry[];
  disk?: DiskChange;
  seenOnReturn?: RevisionId;
}
interface NavigationEntry { path: string; logicalPath?: string; anchor: SourceAnchor }
// KaTeX styles are loaded from JS because the CSP forbids inline onload handlers, and without
// blocking the first paint because math is rare enough to not deserve render-blocking CSS.
// The document gets one link, however many panes are made and removed.
let katexStyles: Promise<void> | undefined;
function loadKatexStyles(): Promise<void> {
  return katexStyles ??= new Promise<void>((resolve) => {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = "katex.min.css";
    link.onload = () => resolve();
    link.onerror = () => resolve();
    document.head.appendChild(link);
  });
}

function hasVisibleText(root: HTMLElement, scroller: HTMLElement, read: boolean): boolean {
  const viewport = scroller.getBoundingClientRect();
  if (!viewport.width || !viewport.height) return false;
  const range = document.createRange();
  const intersects = (rect: DOMRect) => rect.width && rect.height &&
    rect.bottom > viewport.top && rect.top < viewport.bottom && rect.right > viewport.left && rect.left < viewport.right;
  const textIn = (block: Element) => {
    const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
    for (let text = walker.nextNode(); text; text = walker.nextNode()) {
      const parent = text.parentElement;
      if (!/\S/.test(text.textContent ?? "") || !parent || parent.closest("button, script, style, [hidden], .sr-only, .katex-mathml") ||
        !parent.checkVisibility({ opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true })) continue;
      range.selectNodeContents(text);
      if (Array.from(range.getClientRects()).some(intersects)) return true;
    }
    return false;
  };
  // CodeMirror already mounts a viewport of lines. Read mode mounts all its blocks in order.
  if (!read) return textIn(root);
  const blocks = root.children;
  let low = 0, high = blocks.length;
  while (low < high) {
    const mid = (low + high) >>> 1;
    if (blocks[mid]!.getBoundingClientRect().bottom <= viewport.top) low = mid + 1;
    else high = mid;
  }
  for (let i = low; i < blocks.length; i++) {
    const block = blocks[i]!;
    const rect = block.getBoundingClientRect();
    if (rect.top >= viewport.bottom) break;
    if (intersects(rect) && textIn(block)) return true;
  }
  return false;
}

const afterFrame = () => new Promise<void>(resolve => requestAnimationFrame(() => resolve()));

export function createPane(container: HTMLElement, paneId: PaneId, options: {
  active(): boolean;
  changed(): void;
  tabs(): { id: DocumentId; name: string; path: string | null }[];
  folder?(): PickerItem[];
}) {
  const simplemd = bridge();
  const hideBanner = () => hidePaneBanner(container);
  const showBanner = (message: string, actions: Parameters<typeof showPaneBanner>[1], urgent = false) => showPaneBanner(message, actions, container, urgent);
  const $ = <T extends HTMLElement>(id: string) => container.querySelector(`[data-element="${id}"]`) as T;

  const docEl = $("doc");
  const readScroll = $("read-scroll");
  readScroll.tabIndex = 0;
  const readPane = $("read");
  const editPane = $("edit");
  const editorHost = $("editor-host");
  const previewPane = $("preview-pane");
  const splitDivider = document.createElement("div");
  splitDivider.className = "split-divider";
  splitDivider.setAttribute("role", "separator");
  splitDivider.setAttribute("aria-label", "Resize side-by-side preview");
  splitDivider.setAttribute("aria-orientation", "vertical");
  splitDivider.setAttribute("aria-valuemin", "20");
  splitDivider.setAttribute("aria-valuemax", "80");
  splitDivider.setAttribute("aria-valuenow", "50");
  splitDivider.tabIndex = 0;
  splitDivider.hidden = true;
  previewPane.before(splitDivider);
  const SPLIT_RATIO_KEY = "simplemd:split-ratio";
  let splitRatio = 50;
  try {
    const saved = Number(window.localStorage.getItem(SPLIT_RATIO_KEY));
    if (Number.isFinite(saved) && saved >= 20 && saved <= 80) splitRatio = saved;
  } catch { /* ignore */ }
  const applySplitRatio = (ratio: number, persist = false) => {
    splitRatio = Math.max(20, Math.min(80, Math.round(ratio)));
    splitDivider.setAttribute("aria-valuenow", String(splitRatio));
    if (pane.mode === "split") {
      editorHost.style.flex = `${splitRatio} 1 0`;
      previewPane.style.flex = `${100 - splitRatio} 1 0`;
    } else {
      editorHost.style.flex = "";
      previewPane.style.flex = "";
    }
    if (persist) { try { window.localStorage.setItem(SPLIT_RATIO_KEY, String(splitRatio)); } catch { /* ignore */ } }
  };
  splitDivider.addEventListener("pointerdown", event => {
    if (event.button !== 0 || pane.mode !== "split") return;
    event.preventDefault();
    splitDivider.setPointerCapture(event.pointerId);
    splitDivider.dataset.dragging = "true";
    document.body.classList.add("resizing-split");
    const rect = editPane.getBoundingClientRect();
    const move = (e: PointerEvent) => {
      if (rect.width <= 0) return;
      applySplitRatio(((e.clientX - rect.left) / rect.width) * 100);
    };
    const stop = () => {
      splitDivider.removeEventListener("pointermove", move);
      splitDivider.removeEventListener("pointerup", stop);
      splitDivider.removeEventListener("pointercancel", stop);
      delete splitDivider.dataset.dragging;
      document.body.classList.remove("resizing-split");
      applySplitRatio(splitRatio, true);
    };
    splitDivider.addEventListener("pointermove", move);
    splitDivider.addEventListener("pointerup", stop);
    splitDivider.addEventListener("pointercancel", stop);
  });
  splitDivider.addEventListener("dblclick", () => applySplitRatio(50, true));
  splitDivider.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft") { event.preventDefault(); applySplitRatio(splitRatio - 4, true); }
    else if (event.key === "ArrowRight") { event.preventDefault(); applySplitRatio(splitRatio + 4, true); }
    else if (event.key === "Home") { event.preventDefault(); applySplitRatio(50, true); }
  });
  const previewScroll = $("preview-scroll");
  const previewEl = $("preview");
  const closeReadFootnote = bindFootnotePreview(docEl);
  const closeSplitFootnote = bindFootnotePreview(previewEl);
  const nameEl = $("name");
  const dirtyEl = $("dirty");
  const hintEl = $("hint");
  const modesEl = $("modes");
  const editBtn = $("edit-btn");
  const modeMenu = container.querySelector<HTMLSelectElement>(".mode-menu")!;
  const mac = document.body.dataset.platform === "darwin";
  for (const [index, button] of [...modesEl.querySelectorAll<HTMLButtonElement>("button")].entries()) {
    button.title = `${button.getAttribute("aria-label")} (${mac ? "⌘⌥" : "Ctrl+Alt+"}${index})`;
  }
  const shortcuts = mac ? ["⌘\\", "⌘⇧\\", "⌃⌘S"] : ["Ctrl+\\", "Ctrl+Shift+\\", "Ctrl+Alt+S"];
  for (const [index, button] of [...container.querySelectorAll<HTMLButtonElement>(".layout-controls button")].entries()) {
    button.title = `${button.getAttribute("aria-label")} (${shortcuts[index]})`;
    button.querySelector("kbd")!.textContent = shortcuts[index]!;
  }
  readScroll.removeAttribute("title");
  readScroll.setAttribute("aria-label", "Document");

  const root = container;

  let settings: Settings = DEFAULT_SETTINGS;
  let retainedEditor: EditorSnapshot | undefined;
  let anchors: Partial<Record<ViewMode, SourceAnchor>> = {};
  let suspendedAnchor: SourceAnchor = { kind: "start" };
  let retainedReadBlocks: RenderedBlock[] = [];
  let disposed = false;
  let outlineFrame = 0, outlineTimer = 0, outlineSequence = 0;
  const outlines = new Map<HTMLElement, ReturnType<typeof createOutlineRail>>();
  function clearOutlines(): void {
    ++outlineSequence;
    cancelAnimationFrame(outlineFrame); clearTimeout(outlineTimer);
    outlineFrame = 0; outlineTimer = 0;
    for (const rail of outlines.values()) rail.destroy();
    outlines.clear();
  }
  function scheduleOutlines(delay = 0): void {
    if (disposed || !settings.outlineRail || !doc.hasDoc) return;
    if (pane.view === "edit" && pane.mode === "source" && !outlines.size) return;
    clearTimeout(outlineTimer);
    cancelAnimationFrame(outlineFrame);
    outlineFrame = requestAnimationFrame(() => {
      outlineFrame = requestAnimationFrame(() => {
        outlineFrame = 0;
        outlineTimer = window.setTimeout(() => { outlineTimer = 0; void refreshOutlines(); }, delay);
      });
    });
  }
  async function refreshOutlines(): Promise<void> {
    const sequence = ++outlineSequence;
    const [{ createOutlineRail }, { renderedOutline }] = await Promise.all([import("./outline-rail.js"), import("./outline-model.js")]);
    if (disposed || !settings.outlineRail || sequence !== outlineSequence) return;
    const hosts = doc.hasDoc ? pane.view === "read" ? [readPane] : pane.mode === "split" ? [previewPane] : pane.mode === "live" ? [editorHost] : [] : [];
    for (const [host, rail] of outlines) if (!hosts.includes(host)) { rail.destroy(); outlines.delete(host); }
    for (const host of hosts) {
      const existing = outlines.get(host);
      if (existing) { existing.refresh(); continue; }
      if (host === editorHost && pane.editor) {
        const editor = pane.editor;
        outlines.set(host, createOutlineRail({ host, scroller: editor.scroller, content: editor.scroller.querySelector<HTMLElement>(".cm-content") ?? editor.scroller,
          items: () => editor.outlineItems(settings.outlineRailLevels), offset: pos => editor.outlineOffset(pos),
          navigate: () => { scrollDriver = "editor"; },
        }));
      } else {
        const scroller = host === readPane ? readScroll : previewScroll;
        const content = host === readPane ? docEl : previewEl;
        outlines.set(host, createOutlineRail({ host, scroller, content,
          items: () => renderedOutline(content, settings.outlineRailLevels),
          offset: element => element.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop,
          element: element => element,
          jump: (element, keyboard) => navigateRenderedTarget(element, keyboard, true),
          navigate: () => { readRestoreAnchor = undefined; scrollDriver = "preview"; },
        }));
      }
    }
  }
  let navigatingLink = false;
  let linkOrigin: { documentId: DocumentId; anchor: SourceAnchor } | undefined;
  let pendingDisk: DormantDocument["disk"];
  let closeComparison: (() => void) | undefined;
  let highlights: HighlightState = { kind: null, generation: 0, changes: { changed: [], deleted: [] } };
  let changeTimer: number | undefined;
  let changeSequence = 0;
  let changeIndex = -1;
  let changeWork: Promise<void> | undefined;
  let changePending = false;
  let visibleRevision: RevisionId | undefined;
  let visibleSince: number | undefined;
  let seenOnReturn: RevisionId | undefined;
  let active = options.active();
  let syncAnchor: SourceAnchor = { kind: "start" };
  let scrollDriver: "editor" | "preview" = "editor";
  let readRestoreAnchor: SourceAnchor | undefined;
  let followTail = false;
  let diskFollowMode = false;
  let diskFollowAtTail = true;
  let inlineDeletions = false;
  let closeRemovalPopover: (() => void) | undefined;
  let layoutFrame = 0;
  let readMetricsFrame = 0;
  const paneViewport = container.querySelector<HTMLElement>(".pane-viewport")!;
  const statusEl = container.querySelector<HTMLElement>(".pane-status")!;
  const headingPickerBtn = $<HTMLButtonElement>("heading-picker");
  const changesEl = $("changes");

  // Agent-Age status controls: task progress pill, sticky heading breadcrumb, follow-tail indicator, inline deletion toggle.
  const breadcrumbBtn = document.createElement("button");
  breadcrumbBtn.type = "button";
  breadcrumbBtn.className = "status-breadcrumb";
  breadcrumbBtn.hidden = true;
  breadcrumbBtn.title = "Current section (click for Outline)";
  breadcrumbBtn.addEventListener("click", () => openOutline());
  headingPickerBtn.before(breadcrumbBtn);

  const taskProgressBtn = document.createElement("button");
  taskProgressBtn.type = "button";
  taskProgressBtn.className = "task-progress-btn";
  taskProgressBtn.hidden = true;
  taskProgressBtn.title = "Jump to tasks in this file";
  taskProgressBtn.addEventListener("click", () => openTasks());
  headingPickerBtn.after(taskProgressBtn);

  const followTailBtn = document.createElement("button");
  followTailBtn.type = "button";
  followTailBtn.className = "follow-tail-btn";
  followTailBtn.textContent = "Following";
  followTailBtn.setAttribute("aria-pressed", "true");
  followTailBtn.title = "Following disk updates at the bottom (click to stop)";
  followTailBtn.hidden = true;
  followTailBtn.addEventListener("click", () => toggleFollowTail(false));
  statusEl.insertBefore(followTailBtn, changesEl);

  const inlineDelBtn = document.createElement("button");
  inlineDelBtn.type = "button";
  inlineDelBtn.className = "change-inline-toggle";
  inlineDelBtn.textContent = "Show deleted";
  inlineDelBtn.setAttribute("aria-pressed", "false");
  inlineDelBtn.title = "Show deleted text inline";
  inlineDelBtn.addEventListener("click", () => {
    inlineDeletions = !inlineDeletions;
    inlineDelBtn.setAttribute("aria-pressed", String(inlineDeletions));
    inlineDelBtn.textContent = inlineDeletions ? "Hide deleted" : "Show deleted";
    for (const art of [docEl, previewEl]) {
      if (inlineDeletions) art.dataset.inlineDeletions = "true";
      else delete art.dataset.inlineDeletions;
    }
  });
  changesEl.insertBefore(inlineDelBtn, $("mark-seen"));

  // Floating off-screen change radar pills & jump-to-latest pill inside .pane-viewport.
  const radarTop = document.createElement("button");
  radarTop.type = "button";
  radarTop.className = "change-radar";
  radarTop.dataset.edge = "top";
  radarTop.hidden = true;
  const radarBottom = document.createElement("button");
  radarBottom.type = "button";
  radarBottom.className = "change-radar";
  radarBottom.dataset.edge = "bottom";
  radarBottom.hidden = true;
  const jumpLivePill = document.createElement("button");
  jumpLivePill.type = "button";
  jumpLivePill.className = "jump-live-pill";
  jumpLivePill.textContent = "↓ Jump to latest";
  jumpLivePill.hidden = true;
  jumpLivePill.addEventListener("click", () => {
    diskFollowAtTail = true;
    followTail = true;
    jumpLivePill.hidden = true;
    readScroll.scrollTop = readScroll.scrollHeight;
  });
  paneViewport.append(radarTop, radarBottom, jumpLivePill);

  let radarAboveTarget: HTMLElement | null = null;
  let radarBelowTarget: HTMLElement | null = null;
  radarTop.addEventListener("click", () => {
    radarAboveTarget?.scrollIntoView({ block: "center" });
    scheduleReadMetrics();
  });
  radarBottom.addEventListener("click", () => {
    radarBelowTarget?.scrollIntoView({ block: "center" });
    scheduleReadMetrics();
  });

  function updateChangeRadar(): void {
    const activeScroller = pane.view === "read" ? readScroll : pane.mode === "split" ? previewScroll : null;
    const activeArticle = pane.view === "read" ? docEl : pane.mode === "split" ? previewEl : null;
    const total = highlights.changes.changed.length + highlights.changes.deleted.length;
    if (!activeScroller || !activeArticle || !total || changesEl.hidden) {
      radarTop.hidden = true;
      radarBottom.hidden = true;
      radarAboveTarget = null;
      radarBelowTarget = null;
      return;
    }
    const viewRect = activeScroller.getBoundingClientRect();
    if (viewRect.height <= 0) { radarTop.hidden = true; radarBottom.hidden = true; return; }
    const nodes = activeArticle.querySelectorAll<HTMLElement>(":scope > .block.change-highlight, :scope > .change-deleted, li.change-highlight, .change-word");
    let above = 0, below = 0;
    let nearestAbove: HTMLElement | null = null, nearestBelow: HTMLElement | null = null;
    for (const node of nodes) {
      const rect = node.getBoundingClientRect();
      if (rect.height === 0 && !node.classList.contains("change-deleted")) continue;
      if (rect.bottom < viewRect.top - 4) { above++; nearestAbove = node; }
      else if (rect.top > viewRect.bottom + 4) { below++; nearestBelow ??= node; }
    }
    radarAboveTarget = nearestAbove;
    radarBelowTarget = nearestBelow;
    radarTop.hidden = above === 0;
    if (above > 0) radarTop.textContent = `↑ ${above} ${above === 1 ? "change" : "changes"} above`;
    radarBottom.hidden = below === 0 || !jumpLivePill.hidden;
    if (below > 0) radarBottom.textContent = `↓ ${below} ${below === 1 ? "change" : "changes"} below`;
  }

  function updateReadingMetrics(): void {
    if (disposed || !doc.hasDoc) return;
    if (pane.view === "read") {
      const maxScroll = Math.max(0, readScroll.scrollHeight - readScroll.clientHeight);
      const progress = maxScroll > 24 ? Math.max(0, Math.min(1, readScroll.scrollTop / maxScroll)) : 0;
      paneViewport.style.setProperty("--read-progress", progress.toFixed(4));
      if (readScroll.scrollTop > 48) {
        const top = readScroll.getBoundingClientRect().top + 28;
        const headings = renderedHeadings(docEl);
        const trail: { level: number; text: string }[] = [];
        for (const h of headings) {
          if (h.getBoundingClientRect().top > top) break;
          const level = Number(h.tagName[1]);
          const label = [...h.childNodes].filter(n => !(n instanceof Element && (n.classList.contains("copy-heading") || n.classList.contains("copy-section")))).map(n => n.textContent ?? "").join("").trim();
          if (!label) continue;
          while (trail.length && trail.at(-1)!.level >= level) trail.pop();
          trail.push({ level, text: label });
        }
        const shown = trail.slice(-2).map(t => t.text).join(" › ");
        breadcrumbBtn.textContent = shown;
        breadcrumbBtn.hidden = !shown;
      } else {
        breadcrumbBtn.hidden = true;
      }
      if (diskFollowMode) {
        diskFollowAtTail = atTail();
        jumpLivePill.hidden = diskFollowAtTail;
      } else if (doc.readOnlyReason !== FOLLOW_NOTICE) {
        jumpLivePill.hidden = true;
      }
    } else {
      paneViewport.style.setProperty("--read-progress", "0");
      breadcrumbBtn.hidden = true;
      jumpLivePill.hidden = true;
    }
    updateChangeRadar();
  }

  function scheduleReadMetrics(): void {
    if (readMetricsFrame || disposed) return;
    readMetricsFrame = requestAnimationFrame(() => {
      readMetricsFrame = 0;
      updateReadingMetrics();
    });
  }

  function updateTaskProgress(): void {
    if (disposed || !doc.hasDoc) { taskProgressBtn.hidden = true; return; }
    let total = 0, done = 0;
    if (pane.view === "read") {
      const boxes = docEl.querySelectorAll<HTMLInputElement>(".task-list-item-checkbox");
      total = boxes.length;
      for (const b of boxes) if (b.checked) done++;
    } else {
      const text = currentText();
      if (text.length <= PROSE_COUNT_MAX_CHARS) {
        let fence: { ch: string; len: number } | null = null;
        for (const line of text.split(/\r\n|[\r\n]/)) {
          const fm = /^\s{0,3}(`{3,}|~{3,})/.exec(line);
          if (fm) {
            const ch = fm[1]![0]!, len = fm[1]!.length;
            if (!fence) fence = { ch, len };
            else if (fence.ch === ch && len >= fence.len && /^\s*$/.test(line.slice(fm[0].length))) fence = null;
            continue;
          }
          if (fence) continue;
          const m = /^\s*(?:>\s*)*(?:[-*+]|\d+[.)])\s+\[([ xX])\]\s+/.exec(line);
          if (m) { total++; if (m[1] !== " ") done++; }
        }
      }
    }
    taskProgressBtn.hidden = total === 0;
    if (total > 0) {
      taskProgressBtn.textContent = `${done}/${total} ${total === 1 ? "task" : "tasks"}`;
      taskProgressBtn.style.setProperty("--task-pct", `${Math.round((done / total) * 100)}%`);
    }
  }

  function toggleFollowTail(force?: boolean): void {
    if (!doc.hasDoc) return;
    const next = force ?? !diskFollowMode;
    diskFollowMode = next;
    diskFollowAtTail = next;
    followTailBtn.hidden = !diskFollowMode;
    followTailBtn.setAttribute("aria-pressed", String(diskFollowMode));
    if (diskFollowMode) {
      jumpLivePill.hidden = true;
      if (pane.view === "read") readScroll.scrollTop = readScroll.scrollHeight;
      toast("Following tail for disk updates.");
    } else {
      jumpLivePill.hidden = true;
    }
    scheduleReadMetrics();
  }

  function openTasks(): void {
    const previous = document.activeElement;
    const items: PickerItem[] = [];
    if (pane.view === "read") {
      const boxes = [...docEl.querySelectorAll<HTMLInputElement>(".task-list-item-checkbox")];
      for (const box of boxes) {
        const li = box.closest<HTMLElement>(".task-list-item");
        if (!li) continue;
        const label = (box.getAttribute("aria-label") || li.textContent || "").trim().split("\n")[0]!.slice(0, 120);
        items.push({
          label: `${box.checked ? "☑" : "☐"} ${label || "Task"}`,
          hint: box.checked ? "Done" : "Open",
          run: (_other, keyboard) => navigateRenderedTarget(li, !!keyboard, true),
        });
      }
    } else if (pane.editor) {
      const lines = currentText().replace(/^\uFEFF/, "").split(/\r\n|[\r\n]/);
      let fence: { ch: string; len: number } | null = null;
      lines.forEach((line, index) => {
        const fm = /^\s{0,3}(`{3,}|~{3,})/.exec(line);
        if (fm) {
          const ch = fm[1]![0]!, len = fm[1]!.length;
          if (!fence) fence = { ch, len };
          else if (fence.ch === ch && len >= fence.len && /^\s*$/.test(line.slice(fm[0].length))) fence = null;
          return;
        }
        if (fence) return;
        const m = /^\s*(?:>\s*)*(?:[-*+]|\d+[.)])\s+\[([ xX])\]\s+(.*)$/.exec(line);
        if (!m) return;
        const checked = m[1] !== " ";
        items.push({
          label: `${checked ? "☑" : "☐"} ${m[2]!.trim().slice(0, 120) || "Task"}`,
          hint: `Line ${index + 1}`,
          run: () => pane.editor?.goToSourceLine(index + 1),
        });
      });
    }
    if (!items.length) { toast("No tasks in this file."); return; }
    openPicker("Tasks…", items, () => restorePickerFocus(previous));
  }
  const atTail = () => readScroll.scrollHeight - readScroll.clientHeight - readScroll.scrollTop <= 2;
  const modeKey = (): ViewMode => pane.view === "read" ? "read" : pane.mode;
  const visibleAnchor = (): SourceAnchor => disposed ? suspendedAnchor : pane.view === "read" ? blockAnchor(docEl, readScroll) : pane.editor?.sourceAnchor() ?? syncAnchor;
  const restoreRenderedAnchor = (article: HTMLElement, scroller: HTMLElement, anchor: SourceAnchor) =>
    restoreBlockAnchor(article, scroller, anchor, blockEls.get(article));
  let previewSyncFrame = 0;
  function resyncPreview(): void {
    cancelAnimationFrame(layoutFrame);
    layoutFrame = requestAnimationFrame(() => {
      if (disposed) return;
      if (followTail && doc.readOnlyReason === FOLLOW_NOTICE) readScroll.scrollTop = readScroll.scrollHeight;
      else if (pane.view === "read" && readRestoreAnchor) restoreRenderedAnchor(docEl, readScroll, readRestoreAnchor);
      else if (pane.view === "edit" && pane.mode === "split" && scrollDriver !== "preview") restoreRenderedAnchor(previewEl, previewScroll, syncAnchor);
    });
  }
  const layoutObserver = new ResizeObserver(resyncPreview);
  layoutObserver.observe(previewEl);
  layoutObserver.observe(docEl);
  // ResizeObserver covers images, fonts, math and diagram replacement without timers.
  previewEl.addEventListener("load", resyncPreview, true);
  docEl.addEventListener("load", resyncPreview, true);
  for (const event of ["wheel", "pointerdown", "touchstart", "keydown"]) {
    readScroll.addEventListener(event, () => { readRestoreAnchor = undefined; followTail = false; }, { capture: true, passive: true });
    editorHost.addEventListener(event, () => { scrollDriver = "editor"; }, { capture: true, passive: true });
    previewScroll.addEventListener(event, () => { scrollDriver = "preview"; }, { capture: true, passive: true });
  }
  readScroll.addEventListener("scroll", () => {
    if (doc.readOnlyReason === FOLLOW_NOTICE) followTail = atTail();
    scheduleReadMetrics();
  }, { passive: true });
  previewScroll.addEventListener("scroll", () => {
    scheduleReadMetrics();
    if (disposed || pane.view !== "edit" || pane.mode !== "split" || scrollDriver !== "preview") return;
    if (previewSyncFrame) return;
    previewSyncFrame = requestAnimationFrame(() => {
      previewSyncFrame = 0;
      if (disposed || pane.view !== "edit" || pane.mode !== "split" || scrollDriver !== "preview") return;
      syncAnchor = blockAnchor(previewEl, previewScroll);
      pane.editor?.restoreAnchor(syncAnchor);
    });
  });
  const exportButton = $<HTMLButtonElement>("drag-export");
  const exportFormat = $<HTMLSelectElement>("export-format");
  const EXPORT_FORMAT_KEY = "simplemd:export-format";
  try {
    const savedFormat = window.localStorage.getItem(EXPORT_FORMAT_KEY);
    if (savedFormat === "html" || savedFormat === "pdf") exportFormat.value = savedFormat;
  } catch { /* storage may be unavailable in restricted contexts */ }
  let preparedExport: { token: string; name: string; revision: RevisionId } | undefined;
  let exportSequence = 0;
  let exportExpiryTimer: number | undefined;
  function invalidateExport(): void {
    ++exportSequence;
    clearTimeout(exportExpiryTimer);
    preparedExport = undefined;
    exportButton.draggable = false;
    exportButton.title = "Save an exported file, or drag it out";
  }
  let preparingExport = false;
  async function prepareExport(): Promise<void> {
    if (preparedExport || preparingExport || disposed || !doc.hasDoc) return;
    preparingExport = true;
    const id = pane.documentId, revision = doc.revisionId, sequence = ++exportSequence;
    const format = exportFormat.value === "pdf" ? "pdf" : "html";
    try {
      const result = await simplemd.prepareDragExport(currentText(), id, revision, format);
      if (!result || disposed || id !== pane.documentId || revision !== doc.revisionId || sequence !== exportSequence) return;
      preparedExport = { ...result, revision };
      exportExpiryTimer = window.setTimeout(invalidateExport, Math.max(0, result.expiresAt - Date.now()));
      exportButton.draggable = true;
      exportButton.title = `Save ${format.toUpperCase()}, or drag ${result.name}`;
    } catch (error) { console.warn("simplemd: drag export unavailable", error); }
    finally { preparingExport = false; }
  }
  exportFormat.addEventListener("change", () => {
    try { window.localStorage.setItem(EXPORT_FORMAT_KEY, exportFormat.value); } catch { /* ignore */ }
    invalidateExport();
    if (exportButton.matches(":hover, :focus")) void prepareExport();
  });
  exportButton.addEventListener("pointerenter", () => void prepareExport());
  exportButton.addEventListener("focus", () => void prepareExport());
  exportButton.addEventListener("click", () => {
    const isPdf = exportFormat.value === "pdf";
    const save = isPdf ? simplemd.exportPdf : simplemd.exportHtml;
    exportButton.disabled = true;
    void runExport(save, isPdf ? "Exporting PDF…" : "Exporting HTML…", isPdf ? "Exported PDF." : "Exported HTML.").finally(() => { exportButton.disabled = false; });
  });
  exportButton.addEventListener("dragstart", event => {
    event.preventDefault();
    if (!preparedExport || preparedExport.revision !== doc.revisionId) return;
    simplemd.startDragExport(pane.documentId, preparedExport.revision, preparedExport.token);
  });


  interface PaneState {
    paneId: PaneId;
    documentId: DocumentId;
    view: "read" | "edit";
    mode: EditMode;
    editor: EditorHandle | null;
    editorLoading: Promise<EditorHandle | null> | null;
    mountedReadText: string | null;
    previewTimer?: number;
    /** What the last finished preview of this document took, from the request to the mounted result. */
    previewCost?: number;
    autosaveTimer?: number;
    readRenderSeq: number;
    previewRenderSeq: number;
    previewWork: Promise<void> | null;
    previewPending: boolean;
    readWork: Promise<void> | null;
    readPending: { text: string; keepScroll: boolean; id: DocumentId; revisionId: RevisionId; seq: number } | null;
    viewSeq: number;
  }
  function createDocumentState(): DocumentState {
    return {
      firstAutosave: new FirstAutosave("", false),
      meta: { path: null, name: "Untitled", baseUrl: null },
      hasDoc: false, readText: "", savedText: "", dirty: false,
      diskConflict: false, diskSeq: 0, saveQueue: Promise.resolve(),
      revisionId: makeRevisionId(0), lastGoodBlocks: null,
    };
  }
  function createPaneState(paneId: PaneId, documentId: DocumentId): PaneState {
    return {
      paneId, documentId, view: "read", mode: settings.mode, editor: null, editorLoading: null,
      mountedReadText: null, readRenderSeq: 0, previewRenderSeq: 0,
      previewWork: null, previewPending: false, readWork: null, readPending: null, viewSeq: 0,
    };
  }
  let doc = createDocumentState();
  let pane = createPaneState(paneId, makeDocumentId(0));

  async function runExport(use: (text: string, id: DocumentId) => Promise<unknown>, progress: string, doneMessage?: string): Promise<void> {
    const timer = window.setTimeout(() => toast(progress, 15_000), 300);
    try {
      const result = await use(currentText(), pane.documentId);
      if (doneMessage && result !== false && result !== null && result !== "") toast(doneMessage);
    } catch { toast("Couldn’t finish that export or print job."); }
    finally { clearTimeout(timer); }
  }

  function changedText(text: string, acceptedRevision?: RevisionId, changes?: readonly TextChange[]): void {
    if (pane.view === "read" && text !== doc.savedText) doc.firstAutosave.confirm();
    const state = doc, id = pane.documentId, baseRevision = state.revisionId;
    const revision = acceptedRevision ?? makeRevisionId(baseRevision + 1);
    doc.revisionId = revision;
    root.dataset.revisionId = String(doc.revisionId);
    state.editSync = acceptedRevision === undefined
      ? publishEdit(change => simplemd.edit(change, id, revision), text, baseRevision, changes, () => state.revisionId === revision)
      : undefined;
    visibleRevision = undefined;
    visibleSince = undefined;
    invalidateExport();
    if (highlights.kind) scheduleChanges();
  }

  async function settledEdits(state: DocumentState): Promise<boolean> {
    for (let pending = state.editSync; pending; pending = state.editSync) {
      const accepted = await pending;
      if (pending === state.editSync) return accepted;
    }
    return true;
  }

  let transitioning = false;
  // In-place navigation history for sibling link clicks. `navigating` marks the next doc as
  // history-driven so onDoc doesn't push it as a fresh entry.
  const navBack: NavigationEntry[] = [];
  const navForward: NavigationEntry[] = [];
  let navigating: { target: NavigationEntry; direction: "back" | "forward" } | null = null;

  const isMdx = () => isMdxDocument(doc.meta);
  const reviewLocked = () => !!(doc.reviewLocked || doc.reviewLockPending);
  const isReadOnly = () => !!doc.readOnlyReason || reviewLocked();
  const updateEditorEditability = () => {
    const pauseInsertions = !doc.reviewLocked && !doc.readOnlyReason && (transitioning || !!doc.reviewLockPending);
    pane.editor?.setEditable(!transitioning && !isReadOnly(), pauseInsertions);
  };

  function acceptRender(result: RenderedBlocks, source: string): RenderedBlock[] {
    doc.mdx = result.mdx;
    if (doc.mdx && pane.editor?.getText() === source) pane.editor.setMdx(source, doc.mdx);
    if (!doc.mdx?.error) { doc.lastGoodBlocks = result.blocks; return result.blocks; }
    return doc.lastGoodBlocks ? [...doc.lastGoodBlocks, ...result.blocks.filter((block) => block.key.startsWith("mdx-error"))] : result.blocks;
  }
  const activeDocumentId = () => pane.documentId;
  const currentText = () => (pane.editor ? pane.editor.getText() : doc.readText);

  // Inline widgets exist before KaTeX fills them; display math arrives as rendered KaTeX.
  const editorMathSelector = ".cm-math-inline, .katex";
  const editorMath = new MutationObserver(records => {
    for (const record of records) for (const node of record.addedNodes) {
      if (node instanceof Element && (node.matches(editorMathSelector) || node.querySelector(editorMathSelector))) {
        void loadKatexStyles();
        editorMath.disconnect();
        return;
      }
    }
  });

  // Retained blocks stay attached so diagrams and browser selections survive unchanged renders.
  const blockEls = new WeakMap<HTMLElement, Map<string, HTMLElement>>();
  // What each block element was last given, so a render that brings the same block again writes nothing.
  const mountedBlocks = new WeakMap<HTMLElement, { fingerprint: string; start: number; end: number; items: RenderedBlock["itemRanges"] }>();
  // Diagrams that have not finished, for the blocks of one container.
  const diagramWaits = new WeakMap<Map<string, HTMLElement>, Map<HTMLElement, Promise<void>>>();
  let tasksLocked: boolean | undefined;
  const sameRanges = (a: RenderedBlock["itemRanges"], b: RenderedBlock["itemRanges"]) =>
    a === b || (!!a && !!b && a.length === b.length && a.every(([start, end], index) => start === b[index]![0] && end === b[index]![1]));

  let paintedChanges = false;
  let wordLines: string[] = [];
  function paintChanges(): void {
    const { changed, deleted } = highlights.changes;
    const hasChanges = !!(changed.length || deleted.length);
    if (!hasChanges && !paintedChanges && !highlights.changes.note) { $("changes").hidden = true; return; }
    paintedChanges = hasChanges;
    const ranges = [...changed].sort((a, b) => a[0] - b[0]);
    const details = visibleRevision === doc.revisionId ? highlights.changes : undefined;
    const words = new Map(details?.words?.map(span => [span.range[0], span]));
    const removed = new Map(details?.removed?.filter(span => !span.block).map(span => [span.line, span.text]));
    const deletedText = new Map(details?.removed?.filter(span => span.block).map(span => [span.line, span.text]));
    const paintWords = (node: HTMLElement, start: number, end: number) => {
      const span = words.get(start);
      const edits = span && span.range[1] <= end && !changedBlock(span.range[1], end) ? span.edits : undefined;
      return paintReadWords(node, edits ? wordLines.slice(start, end).join("\n") : "", edits,
        removed.get(start) ?? (!edits ? span?.edits.flatMap(edit => edit.removed ? [edit.removed] : []).join("\n") : undefined));
    };
    const maxEnds: number[] = [];
    for (const [, end] of ranges) maxEnds.push(Math.max(end, maxEnds.at(-1) ?? 0));
    const changedBlock = (start: number, end: number) => {
      if (end <= start) return false;
      let lo = 0, hi = ranges.length;
      while (lo < hi) { const mid = (lo + hi) >>> 1; if (ranges[mid]![0] < end) lo = mid + 1; else hi = mid; }
      return lo > 0 && maxEnds[lo - 1]! > start;
    };
    for (const article of [docEl, previewEl]) {
      const previous = new Map([...article.querySelectorAll<HTMLElement>(":scope > .change-deleted")].map(marker => [Number(marker.dataset.sourceStart), marker]));
      const blocks = [...article.querySelectorAll<HTMLElement>(":scope > .block")];
      for (const block of blocks) {
        const start = Number(block.dataset.sourceStart), end = Number(block.dataset.sourceEnd);
        const items = block.querySelectorAll<HTMLElement>("li[data-source-start]");
        const precise = !items.length && paintWords(block, start, end);
        block.classList.toggle("change-highlight", !items.length && !precise && changedBlock(start, end));
        for (const item of items) {
          const start = Number(item.dataset.sourceStart), end = Number(item.dataset.sourceEnd);
          const nestedItems = item.querySelectorAll<HTMLElement>("li[data-source-start]");
          const firstEnd = nestedItems.length ? Number(nestedItems[0]!.dataset.sourceStart) : end;
          const precise = paintWords(item, start, firstEnd);
          let cursor = start, changed = false;
          for (const nested of nestedItems) {
            const start = Number(nested.dataset.sourceStart);
            if (cursor < start && !(precise && cursor === Number(item.dataset.sourceStart)) && changedBlock(cursor, start)) changed = true;
            cursor = Math.max(cursor, Number(nested.dataset.sourceEnd));
          }
          item.classList.toggle("change-highlight", changed || !(precise && cursor === start) && changedBlock(cursor, end));
        }
      }
      const bySource = deleted.length ? [...blocks].sort((a, b) => Number(a.dataset.sourceStart) - Number(b.dataset.sourceStart)) : [];
      for (const line of deleted) {
        let lo = 0, hi = bySource.length;
        while (lo < hi) { const mid = (lo + hi) >>> 1; if (Number(bySource[mid]!.dataset.sourceStart) < line) lo = mid + 1; else hi = mid; }
        const former = previous.get(line);
        const text = deletedText.get(line);
        const before = bySource[lo] ?? null;
        const marker = former ?? document.createElement("div");
        previous.delete(line);
        marker.className = "change-deleted";
        marker.dataset.sourceStart = String(line);
        marker.dataset.sourceEnd = String(line);
        if (marker.dataset.deleted !== text) {
          marker.replaceChildren(...(text ? [removalMark(text)] : []));
          if (text) marker.dataset.deleted = text;
          else delete marker.dataset.deleted;
        }
        marker.title = text ? "" : "Deleted block";
        if (marker.parentElement !== article || marker.nextElementSibling !== before) article.insertBefore(marker, before);
      }
      for (const marker of previous.values()) marker.remove();
    }
    $("changes").hidden = (pane.view === "read" && !highlights.kind) || (!changed.length && !deleted.length && !highlights.changes.note);
    const count = changed.length + deleted.length;
    $("change-count").textContent = highlights.changes.note ?? `${count} ${count === 1 ? "change" : "changes"}`;
    $("change-count").title = highlights.kind === "head" ? "Since last commit" : "Since last seen";
    pane.editor?.setChanges(details ?? { changed, deleted });
    scheduleReadMetrics();
  }

  function refreshChanges(): Promise<void> {
    clearTimeout(changeTimer);
    changePending = true;
    if (changeWork) return changeWork;
    const owner = pane;
    changeWork = (async () => {
      while (changePending && !disposed && owner === pane) {
        changePending = false;
        const stateRef = doc;
        if (!await settledEdits(stateRef) || disposed || owner !== pane || stateRef !== doc) continue;
        const id = pane.documentId, revision = doc.revisionId, sequence = ++changeSequence;
        try {
          const state = await simplemd.changes(id, revision);
          if (disposed || owner !== pane || id !== pane.documentId || revision !== doc.revisionId || sequence !== changeSequence) continue;
          highlights = state;
          wordLines = state.changes.words?.length ? currentText().replace(/^\uFEFF/, "").split(/\r\n|[\r\n]/) : [];
          changeIndex = -1;
          visibleRevision = revision;
          paintChanges();
          updateVisibleDwell();
        } catch (error) {
          if (!disposed && owner === pane && revision === doc.revisionId && sequence === changeSequence) console.warn("simplemd: changes unavailable", error);
        }
      }
    })().finally(() => { if (owner === pane) changeWork = undefined; });
    return changeWork;
  }
  /** Re-reads the commit baseline. Only Git moves HEAD, so this follows focus, tab activation and reloads, never typing or saves. */
  function refreshHead(): void {
    if (disposed || !options.active() || highlights.kind !== "head") return;
    const id = pane.documentId;
    void simplemd.headChanges(id, true).then(() => {
      if (!disposed && id === pane.documentId) return refreshChanges();
    }).catch(error => console.warn("simplemd: HEAD refresh unavailable", error));
  }
  window.addEventListener("focus", refreshHead);
  function retryImages(): void { retryReadImages(docEl); retryReadImages(previewEl); }
  window.addEventListener("focus", retryImages);
  window.addEventListener("online", retryImages);
  let stopReaderFocus = readerFocus(readScroll);

  function scheduleChanges(): void {
    ++changeSequence;
    clearTimeout(changeTimer);
    changeTimer = window.setTimeout(() => void refreshChanges(), 180);
  }
  async function markSeen(watchOnly = false, revision = doc.revisionId): Promise<void> {
    const id = pane.documentId;
    if (await simplemd.markSeen(id, revision, watchOnly) && id === pane.documentId && !disposed) {
      await refreshChanges();
    }
  }
  async function toggleHeadChanges(): Promise<void> {
    const id = pane.documentId;
    const status = await simplemd.headChanges(id, highlights.kind !== "head");
    if (id !== pane.documentId || disposed) return;
    if (!status.available) toast(status.reason);
    await refreshChanges();
  }
  function navigateChange(direction: number): void {
    readRestoreAnchor = undefined;
    const lines = [...new Set([...highlights.changes.changed.map(([start]) => start), ...highlights.changes.deleted])].sort((a, b) => a - b);
    if (!lines.length) { toast("No changes."); return; }
    changeIndex = changeIndex < 0 ? direction > 0 ? 0 : lines.length - 1 : (changeIndex + direction + lines.length) % lines.length;
    if (!highlights.changes.note) $("change-count").textContent = `${changeIndex + 1} of ${lines.length}`;
    toast(`Change ${changeIndex + 1} of ${lines.length}`);
    const line = lines[changeIndex]!;
    if (pane.view === "edit") pane.editor?.scrollToLine(line);
    else {
      changeTarget(docEl, line)?.scrollIntoView({ block: "center" });
    }
  }
  function updateVisibleDwell(): void {
    const mounted = pane.view === "read" ? pane.mountedReadText === doc.readText : pane.editor !== null;
    if (active && mounted && highlights.kind === "watch" && visibleRevision === doc.revisionId && !document.hidden && document.hasFocus()) {
      visibleSince ??= performance.now();
    } else visibleSince = undefined;
  }

  function activeChanged(next: boolean): void {
    if (next === active) return;
    if (!next) {
      seenOnReturn = visibleSince !== undefined && !document.hidden && document.hasFocus() && performance.now() - visibleSince >= 1000 ? doc.revisionId : undefined;
    } else if (seenOnReturn !== undefined) {
      void markSeen(true, seenOnReturn);
      seenOnReturn = undefined;
    }
    active = next;
    updateVisibleDwell();
    if (next) updateHint();
  }

  // A render brings every block of the document again, and almost all of them are unchanged. The
  // work below is for the blocks that are new, changed or moved: an unchanged block costs a lookup.
  function mountBlocks(el: HTMLElement, blocks: RenderedBlock[], mode: "replace" | "append" | "patch" = "replace"): void {
    const append = mode === "append";
    const patch = mode === "patch";
    const tracked = blockEls.get(el);
    const prev = tracked ?? new Map<string, HTMLElement>();
    const next = mode === "replace" ? new Map<string, HTMLElement>() : prev;
    const waits = diagramWaits.get(prev) ?? new Map<HTMLElement, Promise<void>>();
    const pending = document.createDocumentFragment();
    const fresh: HTMLElement[] = [];
    let cursor = append ? null : el.firstChild;
    // Whether the element children of `el` are still the ones its last fragment pass saw, in that order.
    let sameNodes = !!tracked, onlyAdded = !!tracked && append;
    const anchorNodes = "h1,h2,h3,h4,h5,h6,[id],[name],[href],[for],[headers],[usemap]";
    let fragmentsChanged = !patch;
    for (const block of blocks) {
      let node = prev.get(block.key);
      if (patch && !node) continue;
      const fingerprint = block.fingerprint ?? block.key;
      const state = node && mountedBlocks.get(node);
      let html = false;
      if (node && (state ? state.fingerprint : node.dataset.fingerprint) !== fingerprint) {
        destroyDiagrams(node);
        waits.delete(node);
        if (patch && node.querySelector(anchorNodes)) fragmentsChanged = true;
        mountRenderedHtml(node, block, settings.remoteImages, pane.documentId);
        html = true;
      }
      if (node) onlyAdded = false;
      else {
        node = document.createElement("div");
        node.className = "block";
        mountRenderedHtml(node, block, settings.remoteImages, pane.documentId);
        node.dataset.blockKey = block.key;
        html = true;
      }
      if (html) {
        if (/<img\b/i.test(block.html)) {
          const id = pane.documentId;
          prepareReadImages(node, url => simplemd.readImageStatus?.(url, id) ?? Promise.resolve("missing"), doc.meta.baseUrl);
        }
        if (block.html.includes("katex") && node.querySelector(".katex")) void loadKatexStyles();
        if (block.html.includes("katex-error")) prepareFailedMath(node);
        containRenderedTables(node, true);
        for (const blockEl of node.querySelectorAll<HTMLElement>(".code-block")) {
          const copyBtn = blockEl.querySelector<HTMLButtonElement>(":scope > .copy-code");
          if (copyBtn && !blockEl.querySelector(":scope > .wrap-code")) {
            const wrapBtn = document.createElement("button");
            wrapBtn.type = "button";
            wrapBtn.className = "wrap-code";
            wrapBtn.textContent = "Wrap";
            wrapBtn.setAttribute("aria-pressed", "false");
            wrapBtn.title = "Toggle line wrapping for this code block";
            copyBtn.before(wrapBtn);
          }
        }
        for (const heading of renderedHeadings(node)) {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "copy-heading";
          button.setAttribute("aria-label", "Copy Heading Link");
          button.title = "Copy Heading Link";
          const sectionBtn = document.createElement("button");
          sectionBtn.type = "button";
          sectionBtn.className = "copy-section";
          sectionBtn.setAttribute("aria-label", "Copy section as Markdown");
          sectionBtn.title = "Copy this section as Markdown";
          heading.append(button, sectionBtn);
        }
        node.dataset.fingerprint = fingerprint;
        fresh.push(node);
        sameNodes = false;
        if (patch && node.querySelector(anchorNodes)) fragmentsChanged = true;
      }
      const [start, end] = block.sourceRange;
      if (html || !state || state.start !== start || state.end !== end) {
        node.dataset.sourceStart = String(start);
        node.dataset.sourceEnd = String(end);
      }
      if (block.itemRanges && (html || !state || !sameRanges(state.items, block.itemRanges))) {
        const items = node.querySelectorAll<HTMLElement>("li");
        block.itemRanges.forEach(([start, end], index) => {
          const item = items[index];
          if (item) { item.dataset.sourceStart = String(start); item.dataset.sourceEnd = String(end); }
        });
      }
      if (state) { state.fingerprint = fingerprint; state.start = start; state.end = end; state.items = block.itemRanges; }
      else mountedBlocks.set(node, { fingerprint, start, end, items: block.itemRanges });
      if (patch) continue;
      if (!append) prev.delete(block.key);
      next.set(block.key, node);
      if (node === cursor) {
        if (pending.childNodes.length) { el.insertBefore(pending, cursor); sameNodes = false; }
        cursor = cursor.nextSibling;
      } else pending.append(node);
    }
    // Blocks that only add to the end continue the last fragment pass. They are still outside the document here.
    const continued = onlyAdded && pending.childNodes.length > 0 && appendFragments(el, pending);
    if (pending.childNodes.length) { el.insertBefore(pending, cursor); sameNodes = false; }
    for (const stale of mode === "replace" ? prev.values() : []) {
      destroyDiagrams(stale);
      waits.delete(stale);
      stale.remove();
      sameNodes = false;
    }
    if (el === docEl) {
      // A task box changes only with its block, or when the whole document becomes editable or not.
      const locked = isReadOnly() || !!doc.mdx?.error;
      const everyBox = !tracked || locked !== tasksLocked;
      tasksLocked = locked;
      for (const scope of everyBox ? [el] : fresh) for (const box of scope.querySelectorAll<HTMLInputElement>("input.task-list-item-checkbox")) {
        box.disabled = locked;
        const item = box.closest("li");
        if (!item) continue;
        const walker = document.createTreeWalker(item, NodeFilter.SHOW_TEXT);
        const labels: string[] = [];
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
          if (node.parentElement?.closest("li") === item && !node.parentElement.closest("button, [hidden], .katex-mathml")) labels.push(node.textContent ?? "");
        }
        box.setAttribute("aria-label", labels.join("").replace(/\s+/g, " ").trim() || "Task");
      }
    }
    blockEls.set(el, next);
    diagramWaits.set(next, waits);
    paintChanges();
    if (!continued && !sameNodes && fragmentsChanged) updateFragments(el);
    scheduleOutlines();
    // Only a block with a diagram is watched. A retained block that is still waiting stays in the readiness wait.
    for (const node of fresh) if (node.querySelector("pre.mermaid")) {
      const ready = renderDiagrams(node);
      waits.set(node, ready);
      void ready.then(() => { if (waits.get(node) === ready) waits.delete(node); });
    }
    const id = pane.documentId;
    void Promise.all(waits.values()).then(() => {
      if (!disposed && id === pane.documentId && blockEls.get(el) === next && blocks.length) { simplemd.perfMarker(id, "diagrams-ready"); resyncPreview(); }
    });
  }

  function finishRead(id: DocumentId): void {
    const displayPath = doc.meta.logicalPath ?? doc.meta.path ?? "";
    simplemd.perfMarker(id, "fully-highlighted");
    root.dataset.fullyHighlighted = displayPath;
    root.dataset.renderComplete = displayPath;
  }

  async function appendStream(payload: DocPayload, id: DocumentId, checkReadable: () => Promise<void>): Promise<void> {
    const stream = payload.stream;
    if (stream === undefined) return;
    const state = doc;
    const targetPane = pane;
    const accumulator = new BlockAccumulator(payload.blocks.slice());
    const seq = targetPane.readRenderSeq;
    const live = () => !disposed && pane === targetPane && id === targetPane.documentId &&
      seq === targetPane.readRenderSeq && state.revisionId === payload.revisionId && targetPane.view === "read";
    try {
      while (live()) {
        const update = await simplemd.nextBlocks(stream, id).catch(() => ({ kind: "done" } as const));
        if (!live()) return;
        if (update.kind === "done") {
          if (!("complete" in update) || !update.complete) {
            await renderRead(state.readText, true);
            await checkReadable();
            return;
          }
          if (!payload.mdx?.error) state.lastGoodBlocks = accumulator.blocks;
          finishRead(id);
          return;
        }
        accumulator.apply(update);
        let start = performance.now();
        for (let index = 0; index < update.blocks.length && live(); index += 32) {
          const end = index + 32;
          mountBlocks(docEl, update.blocks.slice(index, end), index && update.kind === "replace" ? "append" : update.kind);
          if (performance.now() - start >= 6) {
            await afterFrame();
            start = performance.now();
          }
        }
        if (update.kind === "replace" && !update.blocks.length) mountBlocks(docEl, []);
        if (root.dataset.firstReadable === undefined) await checkReadable();
        else await afterFrame();
      }
    } catch {
      if (pane === targetPane && id === targetPane.documentId && seq === targetPane.readRenderSeq) toast("Couldn’t finish this preview. Switch to Source to keep working.");
    }
  }

  function renderRead(text: string, keepScroll: boolean): Promise<void> {
    const state = doc;
    const targetPane = pane;
    targetPane.readPending = { text, keepScroll, id: targetPane.documentId, revisionId: state.revisionId, seq: ++targetPane.readRenderSeq };
    if (targetPane.readWork) return targetPane.readWork;
    targetPane.readWork = (async () => {
      try {
        while (targetPane.readPending) {
          const request = targetPane.readPending;
          targetPane.readPending = null;
          const top = request.keepScroll ? readScroll.scrollTop : undefined;
          try {
            if (!await settledEdits(state) || request.revisionId !== state.revisionId || disposed) continue;
            const result = await simplemd.renderBlocks(state.readOnlyReason === ENCODING_NOTICE ? undefined : request.text, request.id, request.revisionId);
            if (request.seq !== targetPane.readRenderSeq || disposed || request.id !== activeDocumentId() || request.revisionId !== state.revisionId) continue;
            // Keep the passage under the top edge where it is, even when text above it changed.
            const hold = request.keepScroll && !readRestoreAnchor ? holdReadingPosition(docEl, readScroll) : undefined;
            mountBlocks(docEl, acceptRender(result, request.text));
            targetPane.mountedReadText = request.text;
            updateVisibleDwell();
            if (readRestoreAnchor) restoreRenderedAnchor(docEl, readScroll, readRestoreAnchor);
            else if (!hold?.() && top !== undefined) readScroll.scrollTop = top;
            updateHint();
            if (!root.dataset.renderComplete) finishRead(request.id);
          } catch {
            if (request.seq === targetPane.readRenderSeq && request.id === activeDocumentId() && request.revisionId === state.revisionId) toast("Couldn’t render this file. Switch to Source to keep working.");
          }
        }
      } finally {
        targetPane.readWork = null;
      }
    })();
    return targetPane.readWork;
  }

  function renderPreview(): Promise<void> {
    const state = doc;
    const targetPane = pane;
    if (!targetPane.editor || targetPane.view !== "edit" || (pane.mode !== "split" && !isMdx())) return Promise.resolve();
    targetPane.previewPending = true;
    if (targetPane.previewWork) return targetPane.previewWork;
    targetPane.previewWork = (async () => {
      try {
        while (targetPane.previewPending) {
          targetPane.previewPending = false;
          if (!targetPane.editor || targetPane.view !== "edit" || (pane.mode !== "split" && !isMdx())) break;
          const seq = ++targetPane.previewRenderSeq;
          const id = targetPane.documentId;
          const revisionId = state.revisionId;
          try {
            const source = targetPane.editor.getText();
            const started = performance.now();
            if (!await settledEdits(state) || revisionId !== state.revisionId || disposed) continue;
            const input = state.readOnlyReason === ENCODING_NOTICE ? undefined : source;
            if (pane.mode !== "split") {
              const result = await simplemd.mdxRanges(input, id, revisionId);
              if (disposed || seq !== targetPane.previewRenderSeq || id !== activeDocumentId() || revisionId !== state.revisionId || targetPane.view !== "edit" || targetPane.editor?.getText() !== source) continue;
              state.mdx = result;
              targetPane.editor.setMdx(source, result);
            } else {
              const result = await simplemd.renderBlocks(input, id, revisionId);
              if (disposed || seq !== targetPane.previewRenderSeq || id !== activeDocumentId() || revisionId !== state.revisionId || targetPane.view !== "edit" || targetPane.editor?.getText() !== source) continue;
              mountBlocks(previewEl, acceptRender(result, source));
            }
            targetPane.previewCost = performance.now() - started;
            resyncPreview();
          } catch {
            if (seq === targetPane.previewRenderSeq && id === activeDocumentId() && revisionId === state.revisionId) toast("Couldn’t render this preview. Switch to Source to keep working.");
          }
        }
      } finally {
        targetPane.previewWork = null;
      }
    })();
    return targetPane.previewWork;
  }

  function schedulePreview(): void {
    ++pane.previewRenderSeq;
    clearTimeout(pane.previewTimer);
    pane.previewTimer = window.setTimeout(() => void renderPreview(), previewDelay(pane.previewCost, isMdx()));
  }

  const counter = createProseCounter(hintEl, () => {
    if (disposed || !doc.hasDoc) return null;
    const text = currentText();
    if (text.length > PROSE_COUNT_MAX_CHARS) {
      hintEl.textContent = "Large file (counts off)";
      hintEl.title = "Word and character counts turn off above 2,000,000 characters to keep typing fast.";
      return null;
    }
    hintEl.removeAttribute("title");
    return { key: `${pane.documentId}:${doc.revisionId}:${isMdx()}`, text, mdx: isMdx(), selection: pane.view === "edit" ? pane.editor?.sourceSelection() : undefined,
      selectedText: pane.view === "read" ? selectedReadProse(docEl, window.getSelection()) : undefined };
  }, async source => {
    const state = doc, id = pane.documentId, revision = state.revisionId;
    if (!await settledEdits(state) || state !== doc || revision !== state.revisionId || disposed) return null;
    return simplemd.proseCounts(source.text, source.selection, source.mdx, id, revision, source.selectedText);
  });
  const linkDestination = $("link-destination");
  const linkSelector = "a[href], .cm-link[data-href]";
  let hoveredLink: Element | null = null;
  let focusedLink: Element | null = null;
  let caretLink: string | null = null;
  let linkSequence = 0;
  const linkElement = (target: EventTarget | null) => target instanceof Element ? target.closest(linkSelector) : null;

  function displayDestination(href: string): string {
    if (!href.startsWith("file:")) return href.startsWith("#" + FRAGMENT_PREFIX) ? "#" + href.slice(1 + FRAGMENT_PREFIX.length) : href;
    try {
      if (!doc.meta.baseUrl) return "";
      const target = new URL(href), base = new URL(doc.meta.baseUrl);
      if (target.host !== base.host) return "";
      const from = decodeURIComponent(base.pathname).split("/").filter(Boolean);
      const to = decodeURIComponent(target.pathname).split("/").filter(Boolean);
      let common = 0;
      while (common < from.length && from[common] === to[common]) common++;
      return "../".repeat(from.length - common) + to.slice(common).join("/") + target.search + target.hash;
    } catch { return ""; }
  }
  function showLinkDestination(): void {
    const link = [hoveredLink, focusedLink].find(element => element && container.contains(element) && !element.closest("[hidden]"));
    const href = link?.getAttribute("href") ?? null;
    const raw = link?.getAttribute("data-href") ?? caretLink;
    const safe = href ?? (raw ? resolveAuthorUrl(raw, "anchor", doc.lastGoodBlocks?.[0]?.urls ?? { baseUrl: doc.meta.baseUrl ?? undefined }) : null);
    const label = safe ? displayDestination(safe) : "";
    if (linkDestination.textContent !== label) linkDestination.textContent = label;
    if (linkDestination.hidden !== !label) linkDestination.hidden = !label;
  }
  function liveCaretDestination(): void {
    const seq = ++linkSequence;
    const selection = window.getSelection();
    const focus = selection?.focusNode?.parentElement;
    const editor = focus?.closest<HTMLElement>(".cm-editor");
    const href = focus?.closest(".cm-link[data-href]")?.getAttribute("data-href");
    caretLink = href ?? null;
    showLinkDestination();
    if (!(pane.view === "edit" && pane.mode === "live" && editor && editorHost.contains(editor) && focus?.closest(".cm-link-source"))) return;
    void import("./reader-link.js").then(({ liveLinkAtCaret }) => {
      if (seq !== linkSequence || disposed || pane.view !== "edit" || pane.mode !== "live" || !editorHost.contains(editor)) return;
      caretLink = liveLinkAtCaret(editor);
      showLinkDestination();
    });
  }
  const selectionChanged = () => {
    if (!options.active()) return;
    updateHint();
    if (pane.view === "edit" && pane.mode === "live") liveCaretDestination();
  };
  container.addEventListener("pointerover", event => {
    const link = linkElement(event.target);
    if (link !== hoveredLink) { hoveredLink = link; showLinkDestination(); }
  });
  container.addEventListener("pointerout", event => {
    if (linkElement(event.target) === hoveredLink && linkElement(event.relatedTarget) !== hoveredLink) {
      hoveredLink = null;
      showLinkDestination();
    }
  });
  container.addEventListener("focusin", event => {
    focusedLink = linkElement(event.target);
    showLinkDestination();
  });
  container.addEventListener("focusout", event => {
    focusedLink = linkElement(event.relatedTarget);
    caretLink = null;
    ++linkSequence;
    showLinkDestination();
  });
  document.addEventListener("selectionchange", selectionChanged);
  function updateHint(): void {
    hintEl.hidden = !doc.hasDoc;
    counter.schedule();
  }

  function updateChrome(): void {
    nameEl.textContent = doc.meta.name;
    root.dataset.view = pane.view;
    container.querySelector<HTMLElement>(".pane-toolbar")!.title = doc.meta.logicalPath ?? doc.meta.path ?? doc.meta.name;
    readScroll.removeAttribute("title");
    readScroll.setAttribute("aria-label", doc.readOnlyReason === FOLLOW_NOTICE ? FOLLOW_NOTICE : isReadOnly() ? "Read only" : "Document");
    root.toggleAttribute("data-following", doc.readOnlyReason === FOLLOW_NOTICE);
    const viewMode = pane.view === "read" ? "read" : pane.mode;
    simplemd.paneMode(pane.paneId, viewMode);
    $("review-lock").hidden = !doc.reviewLocked;
    modeMenu.hidden = !doc.hasDoc || !!doc.readOnlyReason;
    modeMenu.value = viewMode;
    dirtyEl.hidden = !doc.dirty;
    modesEl.hidden = !doc.hasDoc || !!doc.readOnlyReason;
    editBtn.hidden = true;
    $("reader-options").hidden = !doc.hasDoc;
    $("nav-back").hidden = !navBack.length;
    $("heading-picker").hidden = !doc.hasDoc;
    const overridden = settings.readingStyle === "github";
    $("reading-size").textContent = `${overridden ? 16 : settings.readingFontSize}px`;
    $<HTMLButtonElement>("reading-smaller").disabled = overridden || settings.readingFontSize <= 10;
    $<HTMLButtonElement>("reading-larger").disabled = overridden || settings.readingFontSize >= 40;
    $("reading-override").hidden = !overridden;
    for (const b of modesEl.querySelectorAll<HTMLButtonElement>("button")) {
      b.setAttribute("aria-pressed", String(b.dataset.mode === viewMode));
      b.tabIndex = b.dataset.mode === viewMode ? 0 : -1;
    }
    if (pane.view !== "read") closeReadFootnote();
    if (pane.view !== "edit" || pane.mode !== "split") closeSplitFootnote();
    readPane.hidden = pane.view !== "read";
    editPane.hidden = pane.view !== "edit";
    editPane.dataset.mode = pane.mode;
    previewPane.hidden = pane.mode !== "split";
    splitDivider.hidden = pane.mode !== "split";
    applySplitRatio(splitRatio);
    if (pane.view !== "edit" || pane.mode !== "live") { caretLink = null; ++linkSequence; }
    showLinkDestination();
    updateHint();
    updateTaskProgress();
    paintChanges();
    updateVisibleDwell();
    scheduleReadMetrics();
    options.changed();
    if (settings.outlineRail) scheduleOutlines();
    else clearOutlines();
  }

  function applySettings(s: Settings): void {
    const remoteChanged = settings.remoteImages !== s.remoteImages;

    const vimChanged = settings.vim !== s.vim;
    settings = s;
    if (!s.autosave) clearTimeout(pane.autosaveTimer);
    if (pane.editor && vimChanged) pane.editor.setVim(s.vim);
    pane.editor?.setSourceLayout(s.sourceWrap, s.sourceLineNumbers);
    if (remoteChanged && doc.hasDoc) {
      invalidateExport();
      blockEls.delete(docEl);
      blockEls.delete(previewEl);
      destroyDiagrams(docEl);
      destroyDiagrams(previewEl);
      docEl.replaceChildren();
      previewEl.replaceChildren();
      if (pane.view === "read") void renderRead(currentText(), true);
      if (pane.editor) {
        pane.editor.setMode("source");
        pane.editor.setMode(pane.mode);
        if (pane.mode === "split") void renderPreview();
      }
    }
    updateChrome();
    pane.editor?.refreshLayout();
  }

  function setDirty(next: boolean): void {
    if (next === doc.dirty) return;
    doc.dirty = next;
    simplemd.setDirty(doc.dirty, pane.documentId, doc.revisionId);
    dirtyEl.hidden = !doc.dirty;
    options.changed();
  }

  function editorChanged(text: string, changes?: readonly TextChange[]): void {
    if (disposed || text === doc.readText) return;
    for (const rail of outlines.values()) rail.release();
    if (text !== doc.savedText && text === doc.reloadOriginal) doc.autosaveHeld = true;
    if (text === doc.savedText) doc.autosaveHeld = false;
    doc.firstAutosave.edit(text);
    changedText(text, undefined, changes);
    doc.readText = text;
    updateHint();
    if (pane.view === "read") void renderRead(text, true);
    setDirty(text !== doc.savedText);
    if (doc.readOnlyReason && !doc.diskConflict) showReadOnly(doc.readOnlyReason);
    schedulePreview();
    scheduleAutosave();
  }

  function ensureEditor(): Promise<EditorHandle | null> {
    if (pane.editor) return Promise.resolve(pane.editor);
    const id = pane.documentId;
    const owner = pane;
    pane.editorLoading ??= import("./editor.js").then(({ createEditor }) => {
      if (disposed || owner !== pane || id !== pane.documentId) return null;
      pane.editor = createEditor(editorHost, {
        text: doc.pendingReloads?.[0] ?? doc.readText,
        filename: doc.meta.path ?? doc.meta.name,
        isMdx,
        snapshot: retainedEditor,
        mdx: doc.mdx,
        parseMdx: async source => {
          const state = doc, revision = doc.revisionId;
          if (!await settledEdits(state) || state !== doc || revision !== doc.revisionId || disposed) return null;
          return simplemd.mdxRanges(source, id, revision);
        },
        onBlockError: () => toast("Couldn’t check the MDX for this edit."),
        mode: pane.mode,
        vim: settings.vim,
        sourceWrap: settings.sourceWrap,
        sourceLineNumbers: settings.sourceLineNumbers,
        host: {
          renderFragment: async (text) => {
            // CodeMirror can mount widgets before its change listener publishes the edit.
            await Promise.resolve();
            if (id !== pane.documentId) throw new Error("This document has been replaced.");
            for (;;) {
              if (disposed || id !== pane.documentId) throw new Error("This document has been replaced.");
              if (!await settledEdits(doc) || disposed || id !== pane.documentId) throw new Error("This document has been replaced.");
              const revision = doc.revisionId;
              try { return await simplemd.renderFragment(text, id, revision); }
              catch (error) {
                if (revision === doc.revisionId || disposed || id !== pane.documentId) throw error;
                // A valid widget may outlive edits elsewhere in the document.
                await new Promise(resolve => setTimeout(resolve, 50));
              }
            }
          },
          baseUrl: () => doc.meta.baseUrl,
          remoteImages: () => settings.remoteImages,
          documentId: id,
          openLink: (href) => void navigateLink(href),
          onViewImage: (image) => openImageView(image),
        },
        onChange(text, changes) { if (owner === pane) editorChanged(text, changes); },
        onSelectionChange: updateHint,
        onLiveFallback(off) { if (off) toast("This file is large, so Live Preview is off to keep typing fast."); },
        onOutlineChange: () => { if (pane.mode === "live") scheduleOutlines(180); },
        onScroll() {
          if (pane.view === "edit" && pane.mode === "split" && pane.editor && scrollDriver === "editor") {
            syncAnchor = pane.editor.sourceAnchor(); resyncPreview();
          }
        },
        onImages: insertImages,
        onImageNotInserted: reportUninsertedImages,
      });
      for (const text of doc.pendingReloads?.slice(1) ?? []) pane.editor.setText(text, true);
      doc.pendingReloads = undefined;
      retainedEditor = undefined;
      if (!katexStyles) {
        if (editorHost.querySelector(editorMathSelector)) void loadKatexStyles();
        else editorMath.observe(editorHost, { childList: true, subtree: true });
      }
      updateEditorEditability();
      pane.editor.setChanges(highlights.changes);
      return pane.editor;
    });
    return pane.editorLoading;
  }

  function dropEditor(): void {
    editorMath.disconnect();
    clearOutlines();
    pane.editor?.destroy();
    pane.editor = null;
    pane.editorLoading = null;
  }

  async function showEdit(initializing = false, prepared?: RenderedBlock[], keepModeFocus = false): Promise<void> {
    if (!doc.hasDoc || (transitioning && !initializing)) return;
    if (doc.readOnlyReason) { if (!initializing) toast(doc.readOnlyReason); return; }
    closeReadFind();
    const anchor = initializing ? anchors[pane.mode] ?? anchors.read ?? { kind: "start" } : visibleAnchor();
    anchors[modeKey()] = anchor;
    pane.view = "edit";
    const id = pane.documentId;
    const owner = pane;
    const seq = ++pane.viewSeq;
    syncAnchor = anchor;
    readRestoreAnchor = undefined;
    scrollDriver = "editor";
    const restoring = initializing && !!retainedEditor;
    const ed = await ensureEditor();
    if (!ed || pane !== owner || id !== pane.documentId || seq !== pane.viewSeq || (transitioning && !initializing)) return;
    pane.view = "edit";
    simplemd.editing(pane.documentId);
    // CodeMirror applies this after measuring. Queue it before the editor is
    // visible so entry cannot restore an old anchor after the reader moves on.
    if (!restoring) ed.restoreAnchor(syncAnchor, !initializing);
    updateChrome();
    // The tab may have been left before its last edit was parsed. Split mode renders below and does the same.
    if (restoring && isMdx() && pane.mode !== "split") schedulePreview();
    if (pane.mode === "split") {
      if (prepared) mountBlocks(previewEl, prepared);
      else await renderPreview();
    }
    if (pane !== owner || id !== pane.documentId || seq !== pane.viewSeq) return;
    requestAnimationFrame(() => {
      if (pane !== owner || id !== pane.documentId || seq !== pane.viewSeq || pane.view !== "edit" || transitioning) return;
      if (pane.mode === "split") resyncPreview();
      if (!keepModeFocus && options.active() && (!initializing || !document.activeElement?.closest("#tabs, #folder-files"))) ed.focus();
    });
  }

  async function showRead(): Promise<void> {
    if (!doc.hasDoc || transitioning || (pane.view === "read" && pane.mountedReadText === currentText())) return;
    ++pane.viewSeq;
    ++pane.previewRenderSeq;
    const id = pane.documentId;
    const owner = pane;
    const moveFocus = editPane.contains(document.activeElement) || document.activeElement === document.body;
    const anchor = visibleAnchor();
    anchors[modeKey()] = anchor;
    anchors.read = anchor;
    const activeQuery = pane.editor?.searchQuery();
    if (activeQuery) void simplemd.writeFindText(activeQuery);
    doc.readText = currentText();
    pane.view = "read";
    updateChrome();
    if (moveFocus && options.active()) focusReader(readScroll);
    await renderRead(doc.readText, false);
    if (pane !== owner || id !== pane.documentId || pane.view !== "read") return;
    readRestoreAnchor = anchor.kind === "start" ? undefined : anchor;
    restoreRenderedAnchor(docEl, readScroll, anchor);
    if (settings.autosave) void saveNow(false, true);
  }

  async function onDoc(payload: DocPayload & { autosaveHeld?: boolean }, retained?: DormantDocument, reopened?: SourceAnchor): Promise<void> {
    const previousAnchor = visibleAnchor();
    closeReadFootnote(); closeSplitFootnote();
    closeImageView?.(); closeImageView = undefined;
    closeRemovalPopover?.(); closeRemovalPopover = undefined;
    diskFollowMode = !!payload.followTail;
    diskFollowAtTail = diskFollowMode;
    followTailBtn.hidden = !diskFollowMode;
    jumpLivePill.hidden = true;
    disposed = false;
    hintEl.textContent = "";
    document.addEventListener("selectionchange", selectionChanged);
    window.addEventListener("focus", refreshHead);
    window.addEventListener("focus", retryImages);
    window.addEventListener("online", retryImages);
    stopReaderFocus();
    stopReaderFocus = readerFocus(readScroll);
    bindReaderOptions();
    closeComparison?.();
    layoutObserver.observe(previewEl);
    layoutObserver.observe(docEl);
    readRestoreAnchor = undefined;
    invalidateExport();
    clearTimeout(changeTimer);
    ++changeSequence;
    changeWork = undefined;
    changePending = false;
    highlights = { kind: null, generation: 0, changes: { changed: [], deleted: [] } };
    wordLines = [];
    active = options.active();
    seenOnReturn = retained?.seenOnReturn;
    visibleRevision = undefined;
    visibleSince = undefined;
    pendingDisk = undefined;
    const id = payload.documentId;
    const mode = retained?.mode ?? payload.initialMode ?? (doc.hasDoc ? pane.mode : settings.mode);
    simplemd.perfMarker(id, "renderer-receive");
    ++pane.readRenderSeq;
    ++pane.previewRenderSeq;
    ++pane.viewSeq;
    clearTimeout(pane.previewTimer);
    clearTimeout(pane.autosaveTimer);
    pane.readPending = null;
    pane.previewPending = false;
    closeOverlays();
    const navigation = navigating;
    const navigationAnchor = navigation?.target.anchor;
    if (!navigation && !navigatingLink && !retained) { navBack.length = 0; navForward.length = 0; }
    if (navigation?.target.path === payload.path && doc.meta.path) {
      const from = navigation.direction === "back" ? navBack : navForward;
      const to = navigation.direction === "back" ? navForward : navBack;
      from.pop();
      to.push({ path: doc.meta.path, logicalPath: doc.meta.logicalPath, anchor: previousAnchor });
    } else if (navigatingLink && doc.meta.path !== null && payload.path !== doc.meta.path) {
      navBack.push({ path: doc.meta.path, logicalPath: doc.meta.logicalPath, anchor: previousAnchor });
      navForward.length = 0;
    }
    navigating = null;
    navigatingLink = false;
    if (retained) { navBack.splice(0, navBack.length, ...retained.back); navForward.splice(0, navForward.length, ...retained.forward); }
    dropEditor();
    doc = retained?.state ?? createDocumentState();
    if (!retained) doc.revisionId = payload.revisionId;
    root.dataset.revisionId = String(doc.revisionId);
    pane = createPaneState(paneId, id);
    syncAnchor = { kind: "start" };
    scrollDriver = "editor";
    const owner = pane;
    pane.mode = mode;
    retainedEditor = retained?.editor;
    anchors = retained?.anchors ?? (reopened ? { read: reopened } : {});
    const cachedRead = retained && retained.readPath === doc.meta.path && retained.readRevision === doc.revisionId;
    retainedReadBlocks = cachedRead ? retained.readBlocks : [];
    if (navigationAnchor) anchors.read = anchors[mode] = navigationAnchor;
    if (!retained) {
      doc.readOnlyReason = payload.readOnlyReason;
      doc.reviewLocked = payload.reviewLocked;
      doc.autosaveHeld = payload.autosaveHeld;
      doc.mdx = payload.mdx;
      doc.lastGoodBlocks = payload.stream !== undefined || payload.mdx?.error || !payload.blocks.length ? null : payload.blocks;
      doc.meta = { path: payload.path, logicalPath: payload.logicalPath, name: payload.name, baseUrl: payload.baseUrl };
    }
    const displayPath = doc.meta.logicalPath ?? doc.meta.path ?? "";
    root.dataset.documentPath = displayPath;
    delete root.dataset.documentPainted;
    delete root.dataset.firstReadable;
    delete root.dataset.fullyHighlighted;
    root.dataset.renderComplete = "";
    doc.hasDoc = true;
    if (!retained) {
      doc.firstAutosave = new FirstAutosave(payload.savedText ?? payload.text, payload.firstAutosaveAllowed === undefined ? !!payload.path && payload.intent === "read" : !payload.firstAutosaveAllowed);
      doc.readText = payload.text;
      doc.savedText = payload.savedText ?? payload.text;
      doc.dirty = payload.dirty ?? false;
      doc.diskConflict = false;
      ++doc.diskSeq;
    }
    hideBanner();
    if (doc.readOnlyReason && doc.readOnlyReason !== FOLLOW_NOTICE) showReadOnly(doc.readOnlyReason);
    else if (doc.saveFailure) showSaveFailure();
    docEl.hidden = false;
    mountBlocks(previewEl, []);
    const sourceEdit = (retained ? retained.view === "edit" : payload.intent === "edit") && !doc.readOnlyReason;
    const completeRead = cachedRead && retained.readComplete;
    if (completeRead) doc.lastGoodBlocks = retainedReadBlocks;
    mountBlocks(docEl, sourceEdit ? [] : retained ? retainedReadBlocks : doc.lastGoodBlocks ?? payload.blocks);
    pane.mountedReadText = sourceEdit || retained && !completeRead ? null : doc.readText;
    readScroll.scrollTop = 0;
    pane.view = sourceEdit ? "edit" : "read";
    updateChrome();
    const readAnchor = navigationAnchor ?? anchors.read;
    if (!sourceEdit && readAnchor) {
      readRestoreAnchor = readAnchor.kind === "start" ? undefined : readAnchor;
      if (retained && readRestoreAnchor) {
        // Give the retained passage real metrics without changing the block's formatting context.
        for (const node of docEl.querySelectorAll<HTMLElement>(":scope > .block")) {
          const near = readAnchor.kind === "end" ? node === docEl.lastElementChild
            : readAnchor.kind === "line" && Number(node.dataset.sourceEnd) >= readAnchor.line - 12 && Number(node.dataset.sourceStart) <= readAnchor.line + 12;
          if (near) node.classList.add("restore-metrics");
        }
      }
      restoreRenderedAnchor(docEl, readScroll, readAnchor);
    }
    followTail = doc.readOnlyReason === FOLLOW_NOTICE && (!readAnchor || readAnchor.kind === "end");
    if (sourceEdit) {
      await showEdit(true, retained || !payload.blocks.length ? undefined : payload.blocks);
      if (disposed || pane !== owner || id !== pane.documentId) return;
    }
    const pendingRead = retained && !sourceEdit && !completeRead;
    const current = () => !disposed && pane === owner && id === pane.documentId;
    if (!current()) return;
    const revision = doc.revisionId;
    const visibleRoot = sourceEdit ? editorHost : docEl;
    const scroller = sourceEdit ? editorHost.querySelector<HTMLElement>(".cm-scroller") ?? editorHost : readScroll;
    const checkReadable = async () => {
      if (!current() || root.dataset.firstReadable !== undefined) return;
      await afterFrame();
      await afterFrame();
      if (!current() || doc.revisionId !== revision || sourceEdit !== (pane.view === "edit") ||
        root.dataset.firstReadable !== undefined || !hasVisibleText(visibleRoot, scroller, !sourceEdit)) return;
      root.dataset.firstReadable = displayPath;
      simplemd.perfMarker(id, "first-readable");
    };
    if (pendingRead) void renderRead(doc.readText, true).then(() => {
      if (!current()) return;
      resyncPreview();
      void checkReadable();
    });
    if (retained && !sourceEdit) requestAnimationFrame(() => {
      if (!current()) return;
      for (const node of docEl.querySelectorAll(".restore-metrics")) node.classList.remove("restore-metrics");
    });
    simplemd.perfMarker(id, "renderer-mount");
    setTimeout(() => {
      if (!current()) return;
      if (active && seenOnReturn !== undefined) { void markSeen(true, seenOnReturn); seenOnReturn = undefined; }
      else void refreshChanges().then(refreshHead);
    }, 0);
    void checkReadable().then(() => {
      if (!current()) return;
      if (!retained && payload.stream !== undefined) void appendStream(payload, id, checkReadable);
      else if (!pendingRead) {
        root.dataset.renderComplete = displayPath;
        if (payload.intent === "read" || isReadOnly() || pane.mode === "split") simplemd.perfMarker(id, "fully-highlighted");
      }
    });
    if (navigationAnchor) {
      if (pane.view === "read") { readRestoreAnchor = navigationAnchor.kind === "start" ? undefined : navigationAnchor; restoreRenderedAnchor(docEl, readScroll, navigationAnchor); }
      else pane.editor?.restoreAnchor(navigationAnchor);
      syncAnchor = navigationAnchor;
      resyncPreview();
    }
    scheduleAutosave();
    const mathRoot = sourceEdit && pane.mode === "split" ? previewEl : visibleRoot;
    if (mathRoot.querySelector(".katex, .cm-math-inline")) {
      await loadKatexStyles();
      await document.fonts.ready;
      if (!current()) return;
    }
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (disposed || pane !== owner || id !== pane.documentId) return;
      root.dataset.documentPainted = displayPath;
      root.dataset.documentId = String(id);
      simplemd.documentReady(id);
    }));
  }

  function onSaved(result: SaveResult & { resolvesConflict?: boolean }): void {
    if (result.documentId !== pane.documentId) return;
    const changedPath = doc.meta.path !== result.path;
    const moved = doc.meta.baseUrl !== result.baseUrl;
    if (doc.meta.path !== result.path) {
      invalidateExport();
      if (!result.moved) void refreshChanges();
    }
    doc.meta = { path: result.path, logicalPath: result.logicalPath, name: result.name, baseUrl: result.baseUrl };
    if (moved) {
      pane.editor?.setMode(pane.mode);
      if (pane.view === "read") void renderRead(currentText(), true);
      else if (pane.mode === "split") void renderPreview();
    }
    if (result.unavailableReason) {
      doc.savedText = result.text;
      onDiskChanged({ kind: "unavailable", message: result.unavailableReason }, pane.documentId);
      return;
    }
    if (doc.unavailableReason || changedPath || doc.saveFailure || result.resolvesConflict && doc.diskConflict) hideBanner();
    doc.unavailableReason = undefined;
    if (changedPath || pendingDisk?.kind === "unavailable" || result.resolvesConflict) { doc.diskConflict = false; pendingDisk = undefined; }
    if (!result.moved) {
      doc.autosaveHeld = false;
      doc.autosaveStarted = undefined;
      doc.saveFailure = undefined;
      doc.firstAutosave.confirm();
    }
    if (changedPath && !result.moved) {
      doc.readOnlyReason = undefined;
      updateEditorEditability();
    }
    doc.savedText = result.text;
    doc.dirty = currentText() !== doc.savedText;
    simplemd.setDirty(doc.dirty, pane.documentId, doc.revisionId);
    updateChrome();
    scheduleAutosave();
  }

  function saveError(error: unknown, state = doc): void {
    const raw = error instanceof Error ? error.message : String(error);
    const message = raw.replace(/^Error invoking remote method '[^']+': (?:Error: )?/, "");
    const count = (state.saveFailure?.count ?? 0) + 1;
    state.saveFailure = {
      message, count,
      retryAt: message === "The volume is taking too long to respond." ? Infinity : Date.now() + Math.min(30_000, 1000 * 2 ** count),
    };
    if (state === doc && !disposed && !doc.diskConflict) showSaveFailure();
  }

  function showReadOnly(message: string): void {
    const actions = doc.reviewLocked ? [] : message !== ENCODING_NOTICE ? [{ label: "Save As…", run: async () => { await saveNow(true); return false; } }]
      : doc.autosaveHeld && doc.dirty ? [{ label: "Save a copy…", run: async () => {
        const copy = await simplemd.saveCopy(currentText(), pane.documentId);
        if (copy) toast(`Saved ${copy}`);
        return false;
      } }] : [];
    showBanner(message, actions);
  }

  let savedBeatTimer: number | undefined;
  function flashSavedBeat(): void {
    clearTimeout(savedBeatTimer);
    dirtyEl.textContent = "Saved";
    dirtyEl.hidden = false;
    savedBeatTimer = window.setTimeout(() => {
      savedBeatTimer = undefined;
      dirtyEl.textContent = "Edited";
      dirtyEl.hidden = !doc.dirty;
    }, 1200);
  }
  function showSaveFailure(): void {
    if (!doc.saveFailure) return;
    const stalled = doc.saveFailure.retryAt === Infinity;
    showBanner(`Couldn’t save “${doc.meta.name}”. ${doc.saveFailure.message}`, [
      { label: "Retry", run: async () => { await saveNow(false); return false; } },
      { label: stalled ? "Save a copy…" : "Save As…", run: async () => {
        if (stalled) {
          const copy = await simplemd.saveCopy(currentText(), pane.documentId);
          if (copy) toast(`Saved ${copy}`);
        } else await saveNow(true);
        return false;
      } },
    ], true);
  }

  function saveNow(forceDialog: boolean, automatic = false): Promise<void> {
    clearTimeout(pane.autosaveTimer);
    const id = pane.documentId, state = doc;
    const save = async () => {
      if (disposed || state !== doc || !doc.hasDoc || id !== pane.documentId || transitioning || reviewLocked() ||
          !forceDialog && (isReadOnly() || doc.diskConflict)) return;
      if (!await settledEdits(state) || disposed || state !== doc || id !== pane.documentId || transitioning || reviewLocked() ||
          !forceDialog && (isReadOnly() || doc.diskConflict)) return;
      const text = currentText();
      if (automatic && (!doc.firstAutosave.allowed || doc.autosaveHeld || !doc.meta.path ||
          (doc.saveFailure?.retryAt ?? 0) > Date.now())) return;
      if (!forceDialog && doc.meta.path && text === doc.savedText) {
        if (!automatic) flashSavedBeat();
        return;
      }
      doc.autosaveStarted = undefined;
      try {
        const result = await simplemd.save(text, forceDialog, id);
        if (!result || disposed || state !== doc) return;
        onSaved(result);
        if (forceDialog) toast(`Saved ${result.name}`);
        else if (!automatic) flashSavedBeat();
      } catch (error) {
        saveError(error, state);
        if (state === doc && !disposed) scheduleAutosave();
      }
    };
    doc.saveQueue = doc.saveQueue.then(save, save);
    return doc.saveQueue;
  }

  function scheduleAutosave(): void {
    clearTimeout(pane.autosaveTimer);
    const now = Date.now();
    if (!doc.dirty) doc.autosaveStarted = undefined;
    else doc.autosaveStarted ??= now;
    if (transitioning || !settings.autosave || !doc.firstAutosave.allowed || doc.autosaveHeld ||
        !doc.meta.path || !doc.dirty || doc.diskConflict || isReadOnly()) return;
    const retryAt = doc.saveFailure?.retryAt ?? 0;
    if (retryAt === Infinity) return;
    const wait = Math.max(0, retryAt - now, Math.min(900, (doc.autosaveStarted ?? now) + 5000 - now));
    pane.autosaveTimer = window.setTimeout(() => void saveNow(false, true), wait);
  }

  function applyDiskText(text: string, acceptedRevision?: RevisionId): void {
    const before = currentText();
    if (text !== before) {
      doc.reloadOriginal = before;
      if (!pane.editor) {
        doc.pendingReloads ??= [before];
        doc.pendingReloads.push(text);
      }
      retainedReadBlocks = [];
      doc.lastGoodBlocks = null;
      doc.mdx = undefined;
      anchors = {};
      syncAnchor = { kind: "start" };
      readRestoreAnchor = undefined;
    }
    doc.firstAutosave.baseline(text);
    doc.savedText = text;
    doc.readText = text;
    doc.dirty = false;
    doc.autosaveHeld = false;
    doc.autosaveStarted = undefined;
    doc.saveFailure = undefined;
    changedText(text, acceptedRevision);
    simplemd.setDirty(false, pane.documentId, doc.revisionId);
    pane.editor?.setText(text, true);
    if (pane.view === "read") {
      const shouldStickTail = diskFollowMode && diskFollowAtTail;
      void renderRead(text, !shouldStickTail).then(() => {
        if (shouldStickTail && !disposed && pane.view === "read") readScroll.scrollTop = readScroll.scrollHeight;
        updateTaskProgress();
        scheduleReadMetrics();
      });
    } else if (pane.mode === "split" || isMdx()) void renderPreview();
    updateChrome();
  }

  function onFollow(update: FollowUpdate): void {
    if (disposed || doc.readOnlyReason !== FOLLOW_NOTICE || update.revisionId < doc.revisionId) return;
    const top = readScroll.scrollTop;
    const tail = followTail = pane.mountedReadText === doc.readText ? atTail() : followTail;
    const hold = !tail && !readRestoreAnchor && update.blocks ? holdReadingPosition(docEl, readScroll) : undefined;
    const changed = update.text !== doc.readText;
    doc.readOnlyReason = update.done ? undefined : FOLLOW_NOTICE;
    doc.dirty = update.done && !!update.text;
    if (changed) {
      ++pane.readRenderSeq;
      pane.readPending = null;
      doc.readText = update.text;
      changedText(update.text, update.revisionId);
    }
    if (update.blocks) {
      mountBlocks(docEl, acceptRender({ blocks: update.blocks, title: doc.meta.name, mdx: update.mdx }, update.text));
      pane.mountedReadText = update.text;
      if (tail) readScroll.scrollTop = readScroll.scrollHeight;
      else if (readRestoreAnchor) restoreRenderedAnchor(docEl, readScroll, readRestoreAnchor);
      else if (!hold?.()) readScroll.scrollTop = top;
      if (root.dataset.firstReadable === undefined && hasVisibleText(docEl, readScroll, true)) {
        root.dataset.firstReadable = "";
        simplemd.perfMarker(pane.documentId, "first-readable");
        options.changed();
      }
      if (update.done) finishRead(pane.documentId);
    } else if (update.done) {
      if (changed) void renderRead(update.text, false);
      else mountBlocks(docEl, [], "patch");
    }
    if (update.done) updateChrome();
  }

  async function runEditorHistory(action: "undo" | "redo"): Promise<void> {
    if (transitioning || reviewLocked()) return;
    const readOnly = isReadOnly();
    if (readOnly && (doc.reloadOriginal === undefined ||
        (action === "undo" ? currentText() !== doc.savedText : currentText() !== doc.reloadOriginal))) return;
    const editor = pane.editor ?? (doc.pendingReloads ? await ensureEditor() : null);
    if (!editor || disposed || pane.editor !== editor || transitioning || reviewLocked()) return;
    // This one transaction can retrieve the old text even when the disk version is read-only.
    if (readOnly) editor.setEditable(true);
    try { editor[action](); }
    finally { if (readOnly) editor.setEditable(false); }
  }

  function onDiskChanged(change: DiskChange, id: DocumentId): void {
    if (disposed || id !== pane.documentId) return;
    if (change.kind === "permissions") {
      if (pendingDisk?.kind === "text") { onDiskChanged({ ...pendingDisk, readOnlyReason: change.readOnlyReason }, id); return; }
      doc.readOnlyReason = change.readOnlyReason;
      updateEditorEditability();
      if (change.readOnlyReason && !doc.unavailableReason) showReadOnly(change.readOnlyReason);
      else if (!doc.diskConflict) { hideBanner(); scheduleAutosave(); }
      updateChrome();
      return;
    }
    if (change.kind === "unavailable") {
      pendingDisk = change;
      closeComparison?.();
      const seq = ++doc.diskSeq;
      doc.unavailableReason = change.message;
      doc.readOnlyReason = change.readOnlyReason;
      updateEditorEditability();
      doc.diskConflict = true;
      clearTimeout(pane.autosaveTimer);
      setDirty(true);
      const recover = async (saveAs: boolean) => {
        try {
          if (!await settledEdits(doc) || disposed || id !== pane.documentId || seq !== doc.diskSeq) return false;
          const result = await simplemd.save(currentText(), saveAs, id, !saveAs);
          if (result && id === pane.documentId && seq === doc.diskSeq) onSaved(result);
        } catch { toast("Couldn’t save this file. Your text is still here."); }
        return false;
      };
      showBanner(change.message + " Your text is still here.", [
        { label: "Recreate file", run: () => recover(false) },
        { label: "Save As…", run: () => recover(true) },
      ], true);
      updateChrome();
      return;
    }
    pendingDisk = change;
    const { text, readOnlyReason: reason } = change;
    closeComparison?.();
    const seq = ++doc.diskSeq;
    const saveCopy = { label: "Save mine as…", run: async () => {
      const copy = await simplemd.saveCopy(currentText(), id);
      if (copy && id === pane.documentId && seq === doc.diskSeq) toast(`Saved ${copy}`);
      return false;
    } };
    if (reason) {
      doc.readOnlyReason = reason;
      doc.diskConflict = true;
      clearTimeout(pane.autosaveTimer);
      pane.editor?.setEditable(false);
      const reload = async (automatic = false) => {
        if (!await settledEdits(doc) || disposed || id !== pane.documentId || seq !== doc.diskSeq) return;
        const accepted = change.changeId === undefined ? await simplemd.acceptDisk(text, id, automatic, doc.revisionId)
          : await simplemd.acceptDisk(change.changeId, id, automatic, doc.revisionId);
        if (!accepted || disposed || id !== pane.documentId || seq !== doc.diskSeq) return;
        pendingDisk = undefined;
        doc.unavailableReason = undefined;
        doc.diskConflict = false;
        applyDiskText(text, typeof accepted === "number" ? accepted : undefined);
        showReadOnly(reason);
      };
      if (doc.dirty || change.message) showBanner(change.message ? `${reason} ${change.message}` : reason, [
        { label: "Use disk version", run: () => reload() }, saveCopy,
      ], true);
      else void reload(true).catch(() => toast("Couldn’t reload this file."));
      updateChrome();
      return;
    }
    const observedText = currentText();
    clearTimeout(pane.autosaveTimer);
    doc.diskConflict = true;
    const merge = !change.message && !doc.reviewLocked ? threeWayMerge(doc.savedText, observedText, text) : null;
    const canMerge = !!(merge?.clean && merge.localChanges > 0 && merge.diskChanges > 0);
    const applyMerge = async () => {
      if (!canMerge || !merge || !await settledEdits(doc) || disposed || id !== pane.documentId || seq !== doc.diskSeq) return false;
      const before = currentText();
      const fresh = threeWayMerge(doc.savedText, before, text);
      if (!fresh.clean) { offerChoice(); return false; }
      const accepted = await simplemd.acceptDisk(text, id, false);
      if (accepted === false || disposed || id !== pane.documentId || seq !== doc.diskSeq) return false;
      closeComparison?.();
      pendingDisk = undefined;
      doc.unavailableReason = undefined;
      doc.diskConflict = false;
      doc.readOnlyReason = undefined;
      updateEditorEditability();
      hideBanner();
      doc.savedText = text;
      doc.readText = fresh.merged;
      doc.reloadOriginal = before;
      if (!pane.editor) {
        doc.pendingReloads ??= [before];
        doc.pendingReloads.push(fresh.merged);
      }
      changedText(fresh.merged);
      pane.editor?.setText(fresh.merged, true);
      setDirty(fresh.merged !== doc.savedText);
      if (pane.view === "read") void renderRead(fresh.merged, true);
      else if (pane.mode === "split" || isMdx()) void renderPreview();
      updateChrome();
      toast("Merged non-overlapping changes. Undo restores your version.");
      void refreshChanges().then(refreshHead);
      return true;
    };
    // The comparison offers the same answers as the banner behind it.
    const choices: ConflictChoice[] = [];
    if (canMerge) choices.push({ label: "Merge non-overlapping changes", variant: "merge", run: applyMerge });
    choices.push({ label: "Use disk version", run: () => accept(true) });
    if (!doc.reviewLocked) choices.push({ label: "Keep mine", run: () => accept(false) });
    choices.push(saveCopy);
    const offerChoice = () => showBanner(change.message ?? "This file changed on disk. You also have unsaved edits.", [
      { label: "View incoming changes", run: () => { closeComparison = showConflictComparison(currentText(), text, choices); return false; } },
      ...choices,
    ], true);
    const accept = async (reload: boolean, automatic = false) => {
      if (!await settledEdits(doc) || disposed || id !== pane.documentId || seq !== doc.diskSeq) return false;
      const before = currentText();
      const accepted = await simplemd.acceptDisk(text, id, automatic, reload ? doc.revisionId : undefined);
      if (accepted === false || disposed || id !== pane.documentId || seq !== doc.diskSeq) return false;
      if (reload && currentText() !== before) {
        offerChoice();
        return false;
      }
      closeComparison?.();
      pendingDisk = undefined;
      doc.unavailableReason = undefined;
      doc.diskConflict = false;
      doc.readOnlyReason = undefined;
      updateEditorEditability();
      hideBanner();
      if (reload) {
        applyDiskText(text, typeof accepted === "number" ? accepted : undefined);
        if (!automatic && !doc.reviewLocked && text !== before) toast("Undo restores your version.");
        void refreshChanges().then(refreshHead);
      }
      else {
        doc.savedText = text;
        setDirty(currentText() !== doc.savedText);
        scheduleAutosave();
      }
      return true;
    };
    const reportFailed = () => {
      if (!disposed && id === pane.documentId && seq === doc.diskSeq) offerChoice();
    };
    if (!change.message && (text === observedText || observedText === doc.savedText)) void accept(true, true)
      .then(done => { if (!done && currentText() !== observedText) reportFailed(); }, reportFailed);
    // The disk is back to the text these edits started from, so there is nothing to choose between.
    else if (!change.message && text === doc.savedText) void accept(false).then(done => { if (!done) reportFailed(); }, reportFailed);
    else offerChoice();
  }

  function reportUninsertedImages(markdown: string): void {
    const paths = markdown.split("\n").map(line => line.slice(4, -1));
    toast(`Saved without a link. ${paths.join(", ")}`);
  }

  async function insertImages(files: File[], dropped: boolean): Promise<string | null> {
    if (transitioning || isReadOnly()) return null;
    const id = pane.documentId;
    if (!doc.meta.path) {
      await saveNow(false);
      if (id !== pane.documentId || disposed || transitioning || isReadOnly()) return null;
      if (!doc.meta.path) { toast("Image not inserted. The file was not saved."); return null; }
    }
    const owner = pane, filePath = doc.meta.path;
    const canWrite = () => !disposed && owner === pane && doc.meta.path === filePath && !isReadOnly();
    const lines: string[] = [];
    try {
      for (const file of files) {
        if (!canWrite()) break;
        let rel = dropped ? await simplemd.insertDroppedImage(file, id) : undefined;
        if (rel === undefined) {
          const ext = file.type.split("/")[1]!.replace("jpeg", "jpg").replace("svg+xml", "svg");
          const bytes = new Uint8Array(await file.arrayBuffer());
          if (!canWrite()) break;
          rel = await simplemd.saveImage(bytes, ext, id);
        }
        if (rel) lines.push(`![](${rel})`);
      }
    } catch {
      toast(lines.length ? "Couldn’t add all images." : "Couldn’t add images.");
    }
    if (!lines.length) return null;
    const markdown = lines.join("\n");
    if (owner === pane && doc.meta.path !== filePath) {
      reportUninsertedImages(markdown);
      return null;
    }
    return markdown;
  }

  // Only generated task inputs can edit the source. Their order includes relocated footnotes.
  async function toggleTask(item: HTMLElement): Promise<void> {
    if (!doc.hasDoc || pane.view !== "read" || transitioning || isReadOnly() || doc.mdx?.error) return;
    const source = pane.mountedReadText;
    if (source === null || source !== doc.readText || pane.readWork || pane.readPending) return;
    const boxes = docEl.querySelectorAll(".task-list-item-checkbox");
    const box = item.querySelector<HTMLInputElement>(".task-list-item-checkbox");
    const index = Array.prototype.indexOf.call(boxes, box);
    const restoreFocus = box === document.activeElement;
    if (index < 0 || !box) return;
    const id = pane.documentId;
    const matchesMountedSource = () => id === pane.documentId && !transitioning && pane.view === "read"
      && !isReadOnly() && source === pane.mountedReadText && source === doc.readText && !pane.readWork && !pane.readPending && docEl.contains(item);
    const { toggleTaskAt } = await import("./tasks.js");
    if (!matchesMountedSource()) return;
    const ed = await ensureEditor();
    if (!ed || !matchesMountedSource()) return;
    const next = toggleTaskAt(source, index, doc.mdx?.ranges);
    if (next === null) {
      toast("Couldn’t find that task in the source.");
      return;
    }
    doc.readText = next;
    changedText(next);
    // Flip immediately before awaiting IPC renderRead so the checkbox feels instantaneous.
    if (box.isConnected) box.checked = !box.checked;
    // Keep a live editor in sync so currentText() and a later showEdit() don't clobber the flip.
    pane.editor?.setText(next, true);
    setDirty(doc.readText !== doc.savedText);
    await renderRead(doc.readText, true);
    if (disposed || id !== pane.documentId) return;
    if (restoreFocus && options.active() && pane.view === "read" && document.activeElement === document.body) {
      docEl.querySelectorAll<HTMLInputElement>(".task-list-item-checkbox")[index]?.focus({ preventScroll: true });
    }
    scheduleAutosave();
  }

  // Back/forward through notes opened by sibling links, staying in the current view.
  async function navigate(direction: "back" | "forward"): Promise<void> {
    const from = direction === "back" ? navBack : navForward;
    if (!doc.meta.path || !from.length) {
      toast(direction === "back" ? "Nothing to go back to." : "Nothing to go forward to.");
      return;
    }
    if (navigating || transitioning) return;
    const target = from.at(-1)!;
    if (target.path === doc.meta.path) {
      const to = direction === "back" ? navForward : navBack;
      to.push({ path: doc.meta.path, logicalPath: doc.meta.logicalPath, anchor: visibleAnchor() });
      from.pop();
      if (pane.view === "read") { readRestoreAnchor = target.anchor.kind === "start" ? undefined : target.anchor; restoreRenderedAnchor(docEl, readScroll, target.anchor); }
      else pane.editor?.restoreAnchor(target.anchor);
      syncAnchor = target.anchor;
      resyncPreview(); updateChrome();
      return;
    }
    const navigation = { target, direction };
    navigating = navigation;
    try {
      await simplemd.openPath(target.path, pane.view === "read" ? "read" : "edit", true, pane.documentId, target.logicalPath);
    } finally {
      if (navigating === navigation) navigating = null;
    }
  }


  function runFormat(kind: FormatKind): void {
    if (pane.view === "edit" && !transitioning) pane.editor?.format(kind);
  }

  async function findInView(): Promise<void> {
    readRestoreAnchor = undefined;
    const id = pane.documentId;
    const selected = (pane.view === "edit" ? pane.editor?.selection() : window.getSelection()?.toString()) ?? "";
    const singleLine = selected && !/[\r\n]/.test(selected) && selected.length <= 200 ? selected : "";
    const text = singleLine || await simplemd.readFindText();
    if (disposed || pane.documentId !== id) return;
    if (pane.view === "edit") pane.editor?.find(text);
    else openReadFind(docEl, () => readScroll.focus({ preventScroll: true }), text, id);
  }

  function openOutline(): void {
    const items: PickerItem[] = [];
    const previous = document.activeElement;
    if (pane.view === "edit" && pane.mode !== "split" && pane.editor) {
      const headings = pane.editor.headings();
      const caret = pane.editor.sourceSelection().from;
      const current = Math.max(0, headings.findLastIndex(h => h.pos <= caret));
      headings.forEach((h, index) => {
        items.push({ label: h.text, depth: h.level - 1, current: index === current, run: () => pane.editor?.goTo(h.pos) });
      });
    } else {
      const headings = renderedHeadings(pane.view === "read" ? docEl : previewEl);
      const top = (pane.view === "read" ? readScroll : previewScroll).getBoundingClientRect().top;
      const current = Math.max(0, headings.findLastIndex(heading => heading.getBoundingClientRect().top <= top + 17));
      items.push(...headings.map<PickerItem>((heading, index) => ({
        label: heading.textContent?.trim() || "Untitled heading", depth: Number(heading.tagName[1]) - 1, current: index === current,
        copy: () => copyHeading(heading),
        run: (_otherPane, keyboard) => navigateRenderedTarget(heading, !!keyboard, true),
      })));
    }
    if (!items.length) {
      toast("No headings in this file.");
      return;
    }
    openPicker("Go to heading…", items, () => restorePickerFocus(previous));
  }

  function restorePickerFocus(previous: Element | null): void {
    if (previous instanceof HTMLElement && previous !== document.body && previous.isConnected) {
      previous.focus({ preventScroll: true });
      if (document.activeElement === previous) return;
    }
    if (pane.view === "edit") pane.editor?.focus();
    else readScroll.focus({ preventScroll: true });
  }

  async function openPalette(): Promise<void> {
    const previous = document.activeElement;
    const owner = pane;
    const id = pane.documentId;
    const available = await simplemd.menuCommands();
    if (disposed || owner !== pane || id !== pane.documentId) return;
    const inTable = pane.view === "edit" && !!pane.editor?.inTable();
    const items: PickerItem[] = available.filter(item => item.enabled && (!commandDefinition(item.id)?.table || inTable)).flatMap(item => {
      const definition = commandDefinition(item.id);
      return definition ? [{ label: item.label ?? (mac ? definition.macLabel ?? definition.label : definition.label), hint: shortcutHint(commandAccelerator(definition, mac), mac), keys: true, run: () => void simplemd.invokeMenu(item.id) }] : [];
    });
    const set = (patch: Partial<Settings>) => () => void simplemd.setSettings(patch);
    items.push(
      { label: "Close Other Tabs", run: () => simplemd.command("close-other-tabs", id) },
      { label: settings.tabStyle === "sidebar" ? "Close Tabs Below" : "Close Tabs to the Right", run: () => simplemd.command("close-tabs-below", id) },
      { label: "Reading font: System", run: set({ readingFontFamily: "system-ui" }) },
      { label: "Reading font: Charter", run: set({ readingFontFamily: "Charter" }) },
      { label: "Width: Narrow", run: set({ contentWidth: 48 }) },
      { label: "Width: Normal", run: set({ contentWidth: 58 }) },
      { label: "Width: Wide", run: set({ contentWidth: 100 }) },
    );
    items.push(...(options.folder?.() ?? []));
    const recentLabels = fileLabels(settings.recents);
    items.push(...settings.recents.map((p, i): PickerItem => ({ label: recentLabels[i]!, hint: `Recent · ${p}`, run: () => void simplemd.openPath(p) })));
    const tabs = options.tabs();
    items.unshift(...tabs.map(tab => ({ label: tabLabel(tab, tabs), hint: `Tab · ${tab.path ?? "Untitled"}`, run: () => void simplemd.activateTab(tab.id) })));
    // The editor keeps Tab for itself, so the palette is the keyboard's way to the banner. These sit
    // below the tabs, where Return on an empty search cannot pick one.
    const answers = container.querySelectorAll<HTMLButtonElement>("[data-element=banner]:not([hidden]) button, #banner:not([hidden]) button");
    items.splice(tabs.length, 0, ...[...answers].map(button => ({ label: button.textContent ?? "", hint: "This file", run: () => button.click() })));
    if (pane.view === "edit" && pane.editor) {
      items.push(...pane.editor.headings().map(heading => ({ label: heading.text, hint: "Heading", run: () => pane.editor?.goTo(heading.pos) })));
    } else {
      for (const heading of renderedHeadings(docEl)) {
        items.push({ label: heading.textContent ?? "", hint: "Heading", run: (_otherPane, keyboard) => navigateRenderedTarget(heading, !!keyboard, true) });
      }
    }
    openPicker("Search commands, tabs, recent files and headings…", items, () => {
      if (disposed || owner !== pane || id !== pane.documentId || !options.active()) return;
      restorePickerFocus(previous);
    });
  }

  async function editorPanel(command: "find-replace" | "go-to-line"): Promise<void> {
    const id = pane.documentId;
    if (pane.view === "read") {
      await showEdit();
      await new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())));
    }
    if (id !== pane.documentId || disposed || transitioning || pane.view !== "edit" || command === "find-replace" && isReadOnly()) return;
    if (command === "find-replace") pane.editor?.replace(); else pane.editor?.goToLine();
  }
  async function pickImage(): Promise<string | null> {
    const id = pane.documentId;
    if (!doc.meta.path) await saveNow(false);
    if (disposed || id !== pane.documentId || transitioning || isReadOnly()) return null;
    if (!doc.meta.path) { toast("Image not inserted. The file was not saved."); return null; }
    const link = await simplemd.pickImage(id);
    // The caret goes between the brackets, where the description of the image is typed.
    return link ? `![](${link})` : null;
  }
  async function copyAs(command: "copy-markdown" | "copy-html" | "copy-formatted"): Promise<void> {
    const id = pane.documentId, revision = doc.revisionId;
    const text = currentText();
    const selection = window.getSelection();
    const scope = pane.view === "read" ? docEl : pane.mode === "split" ? previewEl : undefined;
    const renderedRange = scope && selectedReadRange(scope, selection);
    if (command !== "copy-markdown" && scope && renderedRange) {
      return copyRenderedClipboard(command, cloneReadSelection(scope, renderedRange), true);
    }
    const sourceSelection = pane.view === "edit" && !renderedRange ? pane.editor?.sourceSelection() : undefined;
    const source = scope && (pane.view === "read" || renderedRange) ? selectedSource(scope, text, selection)
      : sourceSelection && sourceSelection.from !== sourceSelection.to ? text.slice(sourceSelection.from, sourceSelection.to) : text;
    if (command === "copy-markdown") { await simplemd.writeClipboard(source); return; }
    const fragment = document.createDocumentFragment();
    const blocks = await simplemd.renderClipboard(source, id, revision);
    if (disposed || id !== pane.documentId || revision !== doc.revisionId) return;
    // Use the document renderer's sanitized author-HTML path, including inert MDX.
    for (const block of blocks) {
      const node = document.createElement("div");
      mountRenderedHtml(node, block, settings.remoteImages, pane.documentId);
      fragment.append(node);
    }
    await copyRenderedClipboard(command, fragment, false);
  }

  async function copyRenderedClipboard(command: "copy-html" | "copy-formatted", fragment: DocumentFragment, selected: boolean): Promise<void> {
    const holder = document.createElement("div");
    holder.append(fragment);
    for (const wrapper of holder.querySelectorAll("smd-table-scroll")) wrapper.replaceWith(...wrapper.childNodes);
    for (const status of holder.querySelectorAll("[data-reader-image-status], [data-reader-math-status]")) status.remove();
    for (const image of holder.querySelectorAll<HTMLImageElement>("img[data-reader-image-error]")) {
      image.hidden = false;
      delete image.dataset.readerImageError;
    }
    for (const image of holder.querySelectorAll("img[data-read-image-view]")) {
      for (const attribute of ["data-read-image-view", "tabindex", "role", "aria-label"]) image.removeAttribute(attribute);
    }
    for (const link of holder.querySelectorAll("a[aria-keyshortcuts='Alt+Enter']")) link.removeAttribute("aria-keyshortcuts");
    for (const table of holder.querySelectorAll("table[data-copy-table]")) {
      table.removeAttribute("data-copy-table");
      table.removeAttribute("tabindex");
    }
    stripClipboardFileUrls(holder);
    const html = holder.innerHTML;
    if (command === "copy-html") await simplemd.writeClipboard(html);
    else {
      for (const line of holder.querySelectorAll("br")) line.replaceWith(document.createTextNode("\n"));
      for (const image of holder.querySelectorAll("img")) image.replaceWith(document.createTextNode(image.alt));
      // Keep actual boundary whitespace. The structural separators added below are only for between selected text.
      const end = selected ? document.createTreeWalker(holder, NodeFilter.SHOW_TEXT).lastChild() : null;
      for (const cell of holder.querySelectorAll("td,th")) cell.append(document.createTextNode("\t"));
      for (const block of holder.querySelectorAll("p,h1,h2,h3,h4,h5,h6,li,blockquote,pre,tr,hr")) block.append(document.createTextNode("\n"));
      if (end) {
        const plain = document.createRange();
        plain.setStart(holder, 0);
        plain.setEnd(end, end.textContent?.length ?? 0);
        await simplemd.writeClipboard(plain.toString(), html);
      } else await simplemd.writeClipboard(holder.textContent?.trim() ?? "", html);
    }
  }

  function reviewLockChanged(locked: boolean): void {
    const buttonFocused = !locked && document.activeElement === $("unlock-review");
    const unlocked = !locked && doc.reviewLocked;
    doc.reviewLocked = locked;
    doc.reviewLockPending = undefined;
    const readOnly = isReadOnly();
    if (locked) pane.editor?.cancelInsertions();
    updateEditorEditability();
    tasksLocked = readOnly || !!doc.mdx?.error;
    for (const box of docEl.querySelectorAll<HTMLInputElement>(".task-list-item-checkbox")) box.disabled = tasksLocked;
    updateChrome();
    if (unlocked && pendingDisk) onDiskChanged(pendingDisk, pane.documentId);
    else if (doc.readOnlyReason && !doc.diskConflict) showReadOnly(doc.readOnlyReason);
    if (buttonFocused) restorePickerFocus(null);
    scheduleAutosave();
  }

  async function toggleReviewLock(): Promise<void> {
    if (!doc.meta.path || transitioning || doc.reviewLockPending) return;
    const state = doc, id = pane.documentId;
    const locked = !state.reviewLocked;
    if (locked && pane.editor?.hasPendingImage()) { toast("Wait for the image to finish inserting."); return; }
    if (locked && (state.dirty || state.diskConflict)) { toast("Save your changes before locking this tab."); return; }
    const request = Symbol();
    state.reviewLockPending = request;
    updateEditorEditability();
    let next = !!state.reviewLocked;
    try {
      if (await settledEdits(state) && await simplemd.setReviewLocked(id, locked, state.revisionId)) next = locked;
      else {
        if (!disposed && state === doc) toast("Couldn’t change the review lock. Try again when the file is up to date.");
      }
    } catch {
      if (!disposed && state === doc) toast("Couldn’t change the review lock.");
    } finally {
      if (state.reviewLockPending === request) {
        state.reviewLockPending = undefined;
        if (!disposed && state === doc) reviewLockChanged(next);
        else state.reviewLocked = next;
      }
    }
  }

  async function jumpToLine(line: number, keepMode = false): Promise<void> {
    const owner = pane;
    if (!keepMode && !doc.readOnlyReason && (pane.mode !== "source" || pane.view !== "edit" || !pane.editor)) {
      if (pane.mode !== "source") setMode("source");
      if (pane.view === "read" || !pane.editor) await showEdit();
      await afterFrame();
      await afterFrame();
    }
    if (disposed || pane !== owner) return;
    if (pane.view === "edit" && pane.editor) pane.editor.goToSourceLine(line);
    else {
      await pane.readWork;
      if (disposed || pane !== owner) return;
      readRestoreAnchor = { kind: "line", line: Math.max(0, line - 1), offset: 0 };
      restoreRenderedAnchor(docEl, readScroll, readRestoreAnchor);
    }
  }

  let checkingLinks: DocumentState | undefined;
  async function checkLinks(): Promise<void> {
    const state = doc, id = pane.documentId, revision = state.revisionId;
    if (!state.hasDoc || checkingLinks === state || state.readOnlyReason === ENCODING_NOTICE || state.readOnlyReason === FOLLOW_NOTICE) return;
    const current = () => !disposed && doc === state && options.active() && state.revisionId === revision;
    const previous = document.activeElement;
    checkingLinks = state;
    try {
      if (!await settledEdits(state) || !current()) return;
      const { issues, incomplete } = await simplemd.checkLocalLinks(id, revision);
      if (!current()) return;
      if (incomplete) toast("Link check incomplete.");
      else if (!issues.length) toast("No broken local links.");
      if (issues.length) openPicker("Filter broken local links…", issues.map(({ target, line, kind }) => ({
        label: target,
        hint: `Line ${line} · ${kind === "target" ? "Missing or blocked target" : "Missing fragment"}`,
        run: () => { if (current()) void jumpToLine(line); },
      })), () => { if (current()) restorePickerFocus(previous); });
    } catch {
      if (current()) toast("Couldn’t check local links.");
    } finally {
      if (checkingLinks === state) checkingLinks = undefined;
    }
  }

  function handleCommand(cmd: Command): void {
    if (reviewLocked() && reviewMutation(cmd)) {
      toast("Tab is locked for review. Click Unlock to edit.");
      return;
    }
    // Any command means the reader has moved on from the last outline jump.
    for (const rail of outlines.values()) rail.release();
    if (transitioning && ["toggle-edit", "undo", "redo", "save-as", "format-bold", "format-italic", "format-code", "format-link", "format-strike"].includes(cmd)) return;
    // Writing commands stay together for the files-tabs integration.
    if (cmd.startsWith("block-")) {
      if (!transitioning && !isReadOnly() && pane.view === "edit") pane.editor?.block(cmd.slice(6) as BlockCommand);
      return;
    }
    if (cmd.startsWith("table-")) {
      if (!transitioning && !isReadOnly() && pane.view === "edit") pane.editor?.table(cmd.slice(6) as TableCommand);
      return;
    }
    switch (cmd) {
      case "toggle-review-lock": void toggleReviewLock(); return;
      case "check-local-links": void checkLinks(); return;
      case "toggle-task":
        if (pane.view === "edit") { if (!transitioning && !isReadOnly()) pane.editor?.block("toggle-task"); }
        else {
          const selection = window.getSelection();
          const tasks = [...docEl.querySelectorAll<HTMLElement>(".task-list-item")];
          const focused = document.activeElement?.closest<HTMLElement>(".task-list-item");
          const selected = selection?.rangeCount && !selection.isCollapsed ? tasks.find(task => [...task.childNodes].some(node => !(node instanceof Element && (node.tagName === "UL" || node.tagName === "OL")) && selection.getRangeAt(0).intersectsNode(node))) : undefined;
          const task = focused && docEl.contains(focused) ? focused : selected;
          if (task) void toggleTask(task);
        }
        return;
      case "find-replace":
      case "go-to-line":
        void editorPanel(cmd); return;
      case "fold": case "unfold": case "fold-all": case "unfold-all":
        if (!transitioning && pane.view === "edit") pane.editor?.fold(cmd);
        return;
      case "insert-image":
        if (!transitioning && !isReadOnly() && pane.view === "edit") void pane.editor?.insertAsync(pickImage, 2, true).catch(() => toast("Couldn’t add the image."));
        return;
      case "copy-markdown": case "copy-html": case "copy-formatted":
        void copyAs(cmd).catch(() => toast("Couldn’t copy the selection.")); return;
      case "paste-markdown":
        if (!transitioning && !isReadOnly() && pane.view === "edit") void pane.editor?.insertAsync(() => simplemd.pasteMarkdown(pane.documentId)).catch(() => toast("Couldn’t paste as Markdown."));
        return;
      case "mark-seen": void markSeen(); return;
      case "toggle-head-changes": void toggleHeadChanges().catch(error => {
        console.warn("simplemd: HEAD comparison unavailable", error);
        toast("Couldn’t compare with the last commit.");
      }); return;
      case "next-change": navigateChange(1); return;
      case "previous-change": navigateChange(-1); return;
      case "follow-tail": toggleFollowTail(); return;
      case "open-tasks": openTasks(); return;
      case "save":
        if (isReadOnly()) toast("This file is read only.");
        else if (doc.diskConflict) toast("Choose which version to keep before saving.");
        else if (transitioning) toast("Try saving again once the file finishes changing.");
        else void saveNow(false);
        break;
      case "save-as":
        void saveNow(true);
        break;
      case "toggle-edit":
        void (pane.view === "read" ? showEdit() : showRead());
        break;
      case "mode-read":
        void showRead();
        break;
      case "mode-live":
      case "mode-split":
      case "mode-source":
        selectMode(cmd === "mode-live" ? "live" : cmd === "mode-split" ? "split" : "source");
        break;
      case "use-selection-find":
        void simplemd.writeFindText(pane.view === "edit" ? pane.editor?.selection() ?? "" : window.getSelection()?.toString() ?? "");
        break;
      case "find-next":
      case "find-previous":
        if (pane.view === "edit") pane.editor?.findNext(cmd === "find-previous");
        else { readRestoreAnchor = undefined; moveReadFind(docEl, cmd === "find-previous", pane.documentId); }
        break;
      case "find":
        findInView();
        break;
      case "preferences":
        closeOverlays();
        simplemd.command("preferences");
        break;
      case "palette":
        openPalette();
        break;
      case "outline":
        openOutline();
        break;
      case "nav-back":
        void navigate("back");
        break;
      case "nav-forward":
        void navigate("forward");
        break;
      case "undo":
        if (document.activeElement?.matches(".task-list-item-checkbox") || !inputHistory("undo")) void runEditorHistory("undo");
        break;
      case "redo":
        if (document.activeElement?.matches(".task-list-item-checkbox") || !inputHistory("redo")) void runEditorHistory("redo");
        break;
      case "export-pdf":
        void runExport(simplemd.exportPdf, "Exporting PDF…", "Exported PDF.");
        break;
      case "export-html":
        void runExport(simplemd.exportHtml, "Exporting HTML…", "Exported HTML.");
        break;
      case "print":
        void runExport(simplemd.print, "Preparing to print…");
        break;
      case "format-bold":
        runFormat("bold");
        break;
      case "format-italic":
        runFormat("italic");
        break;
      case "format-code":
        runFormat("code");
        break;
      case "format-strike":
        runFormat("strike");
        break;
      case "format-link":
        runFormat("link");
        break;
      default:
        simplemd.command(cmd, pane.documentId);
    }
  }

  function recordHeadingDeparture(anchor: SourceAnchor): void {
    if (!doc.meta.path) return;
    navBack.push({ path: doc.meta.path, logicalPath: doc.meta.logicalPath, anchor });
    navForward.length = 0;
  }

  function navigateRenderedTarget(target: Element, keyboard: boolean, history: boolean): void {
    if (history) recordHeadingDeparture(visibleAnchor());
    for (const rail of outlines.values()) rail.release();
    readRestoreAnchor = undefined;
    scrollDriver = "preview";
    for (let ancestor = target.parentElement; ancestor && ancestor !== container; ancestor = ancestor.parentElement) {
      if (ancestor instanceof HTMLDetailsElement && !ancestor.open) ancestor.open = true;
    }
    target.scrollIntoView({ block: "start", inline: "nearest" });
    if (keyboard && target instanceof HTMLElement) {
      if (!target.hasAttribute("tabindex") && target.tabIndex < 0) target.tabIndex = -1;
      target.focus({ preventScroll: true });
    }
    if (history) updateChrome();
  }

  function resolveFragment(href: string, keyboard = false): (() => void) | null {
    if (pane.view === "edit" && pane.mode !== "split" && pane.editor) {
      const editor = pane.editor;
      const rawSlug = (() => { try { return decodeURIComponent(href.slice(1)); } catch { return href.slice(1); } })().toLowerCase();
      if (rawSlug) {
        const seen = new Map<string, number>();
        for (const heading of editor.headings()) {
          const base = heading.text.trim().toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, "").replace(/\s+/g, "-");
          const count = seen.get(base) ?? 0;
          seen.set(base, count + 1);
          const slug = count === 0 ? base : `${base}-${count}`;
          if (slug === rawSlug) return () => editor.goTo(heading.pos);
        }
      }
      const scope = document.createElement("div");
      for (const block of doc.lastGoodBlocks ?? []) {
        const element = document.createElement("div");
        element.dataset.sourceStart = String(block.sourceRange[0]);
        mountRenderedHtml(element, block, settings.remoteImages, pane.documentId);
        scope.append(element);
      }
      updateFragments(scope);
      const target = fragmentTarget(scope, href)?.closest<HTMLElement>("[data-source-start]");
      if (!target) return null;
      const line = Number(target.dataset.sourceStart);
      return () => editor.goToSourceLine(line + 1);
    }
    const scope = pane.view === "read" ? docEl : previewEl;
    const target = fragmentTarget(scope, href);
    return target ? () => navigateRenderedTarget(target, keyboard, false) : null;
  }

  async function navigateLink(href: string, newTab = false, keyboard = false): Promise<void> {
    if (href.startsWith("#")) {
      const jump = resolveFragment(href, keyboard && !newTab);
      if (!jump) { toast("Couldn’t find that heading."); return; }
      if (!newTab) recordHeadingDeparture(visibleAnchor());
      readRestoreAnchor = undefined;
      jump(); updateChrome(); return;
    }
    const id = pane.documentId;
    const from = !newTab && href.includes("#") && doc.meta.path ? { documentId: id, anchor: visibleAnchor() } : undefined;
    linkOrigin = from;
    navigatingLink = !newTab;
    try {
      const opened = await simplemd.openLink(href, pane.view === "read" ? "read" : "edit", newTab, id, keyboard && !newTab);
      if (!opened && !/^(https?:|mailto:)/i.test(href)) toast("No local document found for this link.");
    } finally {
      if (linkOrigin === from) linkOrigin = undefined;
      navigatingLink = false;
    }
  }

  /** A file from the folder list. It replaces this one the way a link to it would, so Back returns. */
  async function openSibling(file: string, newTab: boolean): Promise<void> {
    if (transitioning || navigating || navigatingLink) return;
    navigatingLink = !newTab;
    try { await simplemd.openPath(file, pane.view === "read" ? "read" : "edit", !newTab, pane.documentId); }
    finally { navigatingLink = false; }
  }

  function headingLink(heading: Element | null): string | undefined {
    if (!heading?.id.startsWith(FRAGMENT_PREFIX) || !(docEl.contains(heading) || previewEl.contains(heading)) || heading.classList.contains("sr-only")) return;
    return "#" + heading.id.slice(FRAGMENT_PREFIX.length).replace(/[%#\s]/g, character => encodeURIComponent(character));
  }

  function copyHeading(heading: Element | null): void {
    const link = headingLink(heading);
    if (link === undefined) return;
    void simplemd.writeClipboard(link).then(
      () => toast("Copied heading link."),
      () => toast("Couldn’t copy the heading link."),
    );
  }

  let closeImageView: (() => void) | undefined;
  function readImageTarget(target: Element | null): HTMLImageElement | undefined {
    const image = target instanceof HTMLImageElement ? target : target?.closest("a[href]")?.querySelector("img");
    return image?.naturalWidth && (docEl.contains(image) || previewEl.contains(image)) ? image : undefined;
  }
  function openImageView(image: HTMLImageElement): void {
    closeImageView?.();
    closeImageView = showReadImage(image, docEl.contains(image) ? readScroll : previewScroll);
  }

  function readTableTarget(target: Element | null): HTMLTableElement | undefined {
    const table = target?.closest<HTMLTableElement>("table[data-copy-table]")
      ?? target?.closest("smd-table-scroll")?.querySelector<HTMLTableElement>(":scope > table[data-copy-table]");
    return table && (docEl.contains(table) || previewEl.contains(table)) ? table : undefined;
  }
  function copyTable(table: HTMLTableElement): void {
    void simplemd.writeClipboard(renderedTableTSV(table)).then(
      () => toast("Copied table as TSV."),
      () => toast("Couldn’t copy the table."),
    );
  }

  const headingSelector = "h1,h2,h3,h4,h5,h6";
  let contextHeading: string | undefined;
  let contextImage: HTMLImageElement | undefined;
  let contextTable: HTMLTableElement | undefined;
  container.addEventListener("contextmenu", event => {
    const target = event.target instanceof Element ? event.target : null;
    contextHeading = headingLink(target?.closest(headingSelector) ?? null);
    contextImage = readImageTarget(target);
    contextTable = readTableTarget(target);
  });

  function flashCopied(button: HTMLButtonElement, label = "Copied"): void {
    const previous = button.dataset.originalLabel ?? button.textContent ?? "";
    button.dataset.originalLabel = previous;
    button.textContent = label;
    button.dataset.copied = "true";
    const prior = Number(button.dataset.copiedTimer);
    if (prior) clearTimeout(prior);
    button.dataset.copiedTimer = String(window.setTimeout(() => {
      if (button.isConnected) {
        button.textContent = button.dataset.originalLabel ?? previous;
        delete button.dataset.copied;
        delete button.dataset.copiedTimer;
      }
    }, 1400));
  }

  container.addEventListener("click", (e) => {
    const target = e.target as HTMLElement;
    if (target instanceof HTMLImageElement && target.hasAttribute("data-read-image-view")) { openImageView(target); return; }
    const sectionBtn = target.closest<HTMLButtonElement>(".copy-section");
    if (sectionBtn) {
      const block = sectionBtn.closest<HTMLElement>("[data-source-start]");
      const start = block ? Number(block.dataset.sourceStart) : NaN;
      const section = Number.isFinite(start) ? extractSectionMarkdown(currentText(), start) : null;
      if (section !== null) {
        void simplemd.writeClipboard(section).then(
          () => {
            sectionBtn.dataset.copied = "true";
            const prior = Number(sectionBtn.dataset.copiedTimer);
            if (prior) clearTimeout(prior);
            sectionBtn.dataset.copiedTimer = String(window.setTimeout(() => {
              if (sectionBtn.isConnected) { delete sectionBtn.dataset.copied; delete sectionBtn.dataset.copiedTimer; }
            }, 1400));
            toast("Copied section.");
          },
          () => toast("Couldn’t copy that section."),
        );
      } else toast("Couldn’t find that section in the source.");
      return;
    }
    const tableCopy = target.closest<HTMLButtonElement>(".table-copy-btn");
    if (tableCopy) {
      const table = readTableTarget(tableCopy);
      if (table) {
        void simplemd.writeClipboard(renderedTableTSV(table)).then(
          () => { flashCopied(tableCopy, "Copied"); toast("Copied table as TSV."); },
          () => toast("Couldn’t copy the table."),
        );
      }
      return;
    }
    const diagramCopy = target.closest<HTMLButtonElement>(".diagram-copy");
    if (diagramCopy) {
      const svg = diagramCopy.closest(".diagram")?.querySelector<SVGSVGElement>("svg");
      if (svg) {
        void simplemd.writeClipboard(serializeSvg(svg)).then(
          () => { flashCopied(diagramCopy, "Copied"); toast("Copied diagram SVG."); },
          () => toast("Couldn’t copy the diagram."),
        );
      }
      return;
    }
    const removalBtn = target.closest<HTMLButtonElement>(".change-removal > button");
    if (removalBtn) {
      e.preventDefault();
      closeRemovalPopover?.();
      const canRestore = !isReadOnly() && !transitioning;
      const block = removalBtn.closest<HTMLElement>("[data-source-start]");
      const line = block ? Number(block.dataset.sourceStart) : NaN;
      closeRemovalPopover = openRemovalPopover(removalBtn, {
        copy: text => {
          return simplemd.writeClipboard(text).then(
            () => { toast("Copied deleted text."); return true; },
            () => { toast("Couldn’t copy deleted text."); return false; },
          );
        },
        restore: canRestore && Number.isFinite(line) ? (deleted => {
          const lines = currentText().split("\n");
          const at = Math.max(0, Math.min(lines.length, line));
          lines.splice(at, 0, deleted);
          const restored = lines.join("\n");
          doc.readText = restored;
          changedText(restored);
          pane.editor?.setText(restored, true);
          setDirty(restored !== doc.savedText);
          if (pane.view === "read") void renderRead(restored, true);
          else if (pane.mode === "split" || isMdx()) void renderPreview();
          updateChrome();
          scheduleAutosave();
          toast("Restored deleted text. Undo reverts it.");
        }) : undefined,
      });
      return;
    }
    const headingBtn = target.closest<HTMLButtonElement>(".copy-heading");
    if (headingBtn) {
      const link = headingLink(target.closest(headingSelector));
      if (link !== undefined) {
        void simplemd.writeClipboard(link).then(
          () => { flashCopied(headingBtn, "✓"); toast("Copied heading link."); },
          () => toast("Couldn’t copy the heading link."),
        );
      }
      return;
    }
    const failure = target.closest<HTMLButtonElement>(".copy-render-source");
    if (failure?.dataset.renderSource !== undefined) {
      void simplemd.writeClipboard(failure.dataset.renderSource).then(
        () => { flashCopied(failure); toast("Copied source."); },
        () => toast("Couldn’t copy the source."),
      );
      return;
    }
    const wrap = target.closest<HTMLButtonElement>(".wrap-code");
    if (wrap) {
      const block = wrap.closest<HTMLElement>(".code-block");
      if (block) {
        const next = block.dataset.wrapped !== "true";
        if (next) block.dataset.wrapped = "true";
        else delete block.dataset.wrapped;
        wrap.setAttribute("aria-pressed", String(next));
      }
      return;
    }
    const copy = target.closest<HTMLButtonElement>(".copy-code");
    if (copy) {
      const code = copy.closest(".code-block")?.querySelector("pre")?.textContent ?? "";
      void simplemd.writeClipboard(code.replace(/\n$/, "")).then(
        () => { flashCopied(copy); toast("Copied code."); },
        () => toast("Couldn’t copy the code."),
      );
      return;
    }
    const checkbox = target.closest<HTMLInputElement>("input.task-list-item-checkbox");
    if (checkbox && pane.view === "read" && docEl.contains(checkbox) && !checkbox.disabled) {
      e.preventDefault();
      const taskItem = checkbox.closest<HTMLElement>(".task-list-item");
      if (taskItem) void toggleTask(taskItem);
      return;
    }
    const a = target.closest("a");
    if (a && transitioning) {
      e.preventDefault();
      return;
    }
    if (!a || e.defaultPrevented) return;
    const href = a.getAttribute("href") ?? "";
    // The page itself must never navigate, including to a fragment.
    e.preventDefault();
    if (e.button !== 0 || e.shiftKey || e.altKey) return;
    void navigateLink(href, e.metaKey || e.ctrlKey, e.detail === 0 && document.activeElement === a);
  });

  container.addEventListener("keydown", (e) => {
    if (isPickerOpen() || isFindOpen() || e.defaultPrevented || e.isComposing) return;
    const mod = e.metaKey || e.ctrlKey;
    const target = e.target instanceof Element ? e.target : null;
    if (mod && e.shiftKey && !e.altKey && e.key.toLowerCase() === "c") {
      const table = readTableTarget(target);
      if (table) { e.preventDefault(); copyTable(table); return; }
    }
    if (!mod && !e.shiftKey && ((e.key === "Enter" && e.altKey && target?.matches("a[aria-keyshortcuts='Alt+Enter']"))
      || (["Enter", " "].includes(e.key) && !e.altKey && target?.hasAttribute("data-read-image-view")))) {
      const image = readImageTarget(target);
      if (image) { e.preventDefault(); openImageView(image); return; }
    }
    if (matchesAccelerator(e, "toggle-edit", mac)) {
      e.preventDefault();
      void (pane.view === "read" ? showEdit() : showRead());
    } else if (pane.view === "edit" && e.key === "Escape") {
      e.preventDefault();
      if (pane.editor?.collapseSelection()) return;
      void showRead();
    }
  });

  docEl.addEventListener("dblclick", event => {
    if (pane.view !== "read" || transitioning || isReadOnly()) return;
    const target = event.target instanceof Element ? event.target : null;
    if (!target || target.closest("a, button, input, summary, img, pre, .code-block-actions, .change-removal")) return;
    const block = target.closest<HTMLElement>("[data-source-start]");
    const start = block ? Number(block.dataset.sourceStart) : NaN;
    void showEdit().then(() => {
      if (Number.isFinite(start) && pane.view === "edit") pane.editor?.goToSourceLine(start + 1);
    });
  });

  modesEl.addEventListener("click", (e) => {
    const mode = (e.target as HTMLElement).closest<HTMLButtonElement>("button")?.dataset.mode;
    if (mode === "read" || mode === "live" || mode === "split" || mode === "source") selectMode(mode);
  });
  modesEl.addEventListener("keydown", e => {
    const modes: ViewMode[] = ["read", "live", "split", "source"];
    const index = modes.indexOf(pane.view === "read" ? "read" : pane.mode);
    const next = e.key === "Home" ? modes[0] : e.key === "End" ? modes[3]
      : ["ArrowRight", "ArrowDown"].includes(e.key) ? modes[(index + 1) % modes.length]
      : ["ArrowLeft", "ArrowUp"].includes(e.key) ? modes[(index + modes.length - 1) % modes.length] : undefined;
    if (next) { e.preventDefault(); selectMode(next, true); modesEl.querySelector<HTMLButtonElement>(`[data-mode="${next}"]`)?.focus(); }
  });
  for (const button of container.querySelectorAll<HTMLButtonElement>(".layout-controls button")) {
    button.addEventListener("click", () => {
      const command = button.dataset.command;
      if (command === "split-panes" || command === "stack-panes" || command === "toggle-tab-sidebar") simplemd.command(command);
    });
  }
  modeMenu.addEventListener("change", () => {
    const mode = modeMenu.value;
    if (mode === "read" || mode === "live" || mode === "split" || mode === "source") selectMode(mode);
  });
  function selectMode(mode: ViewMode, keepModeFocus = false): void {
    if (mode === "read") void showRead();
    else {
      setMode(mode);
      if (pane.view === "read") void showEdit(false, undefined, keepModeFocus);
      else if (!keepModeFocus) pane.editor?.focus();
    }
  }
  $("unlock-review").addEventListener("click", () => void toggleReviewLock());
  $("heading-picker").addEventListener("click", openOutline);
  $("nav-back").addEventListener("click", () => void navigate("back"));
  for (const [id, delta] of [["reading-smaller", -2], ["reading-larger", 2]] as const) {
    $(id).addEventListener("click", () => { if (settings.readingStyle !== "github") void simplemd.setSettings({ readingFontSize: Math.max(10, Math.min(40, settings.readingFontSize + delta)) }); });
  }
  $("reader-settings").addEventListener("click", () => { closeReaderOptions(); handleCommand("preferences"); });
  const readerOptions = $<HTMLDetailsElement>("reader-options");
  const readerMenu = container.querySelector<HTMLElement>(".reader-options-menu")!;
  function closeReaderOptions(keyboard = false): void {
    if (!readerOptions.open) return;
    if (!keyboard) exitChrome(readerMenu, "panel", "top right");
    readerOptions.open = false;
    readerOptions.querySelector("summary")!.focus({ preventScroll: true });
  }
  // Scope global listeners to this pane's lifetime.
  let readerEvents: AbortController | undefined;
  function bindReaderOptions(): void {
    readerEvents?.abort();
    readerEvents = new AbortController();
    const { signal } = readerEvents;
    window.addEventListener("focus", updateVisibleDwell, { signal });
    window.addEventListener("blur", () => { visibleSince = undefined; }, { signal });
    document.addEventListener("visibilitychange", updateVisibleDwell, { signal });
    document.addEventListener("pointerdown", event => {
      if (readerOptions.open && event.target instanceof Node && !readerOptions.contains(event.target)) closeReaderOptions();
    }, { capture: true, signal: readerEvents.signal });
    document.addEventListener("keydown", event => {
      if (event.key !== "Escape" || !readerOptions.open) return;
      event.preventDefault(); event.stopImmediatePropagation(); closeReaderOptions(true);
    }, { capture: true, signal: readerEvents.signal });
  }
  readerOptions.addEventListener("toggle", () => {
    if (readerOptions.open) enterPanel(readerMenu, "top right");
  });
  readerOptions.querySelector("summary")!.addEventListener("click", () => {
    if (readerOptions.open) exitChrome(readerMenu, "panel", "top right");
  });
  editBtn.addEventListener("click", () => void showEdit());
  $("mark-seen").addEventListener("click", () => void markSeen());
  $("next-change").addEventListener("click", () => navigateChange(1));
  $("previous-change").addEventListener("click", () => navigateChange(-1));

  function setMode(mode: EditMode): void {
    const anchor = visibleAnchor();
    anchors[modeKey()] = anchor;
    anchors[mode] = anchor;
    syncAnchor = anchor;
    scrollDriver = "editor";
    pane.mode = mode;
    simplemd.paneMode(pane.paneId, mode);
    pane.editor?.setMode(mode);
    if (pane.view === "edit") pane.editor?.restoreAnchor(anchor);
    ++pane.previewRenderSeq;
    if (mode === "split") void renderPreview();
    updateChrome();
  }
  function suspend(): DormantDocument {
    closeReadFootnote(); closeSplitFootnote();
    closeImageView?.(); closeImageView = undefined;
    closeRemovalPopover?.(); closeRemovalPopover = undefined;
    cancelAnimationFrame(readMetricsFrame); readMetricsFrame = 0;
    suspendedAnchor = doc.readOnlyReason === FOLLOW_NOTICE && atTail() ? { kind: "end" } : visibleAnchor();
    anchors[modeKey()] = suspendedAnchor;
    activeChanged(false);
    readerEvents?.abort();
    readerOptions.open = false;
    closeComparison?.();
    invalidateExport();
    const activeQuery = pane.editor?.searchQuery();
    if (activeQuery) void simplemd.writeFindText(activeQuery);
    doc.readText = currentText();
    // A clean buffer that was still taking a disk change keeps it pending for its return, without holding the tab open.
    if (pendingDisk?.kind === "text" && !pendingDisk.message && !doc.unavailableReason && doc.readText === doc.savedText) doc.diskConflict = false;
    if (settings.autosave && doc.firstAutosave.allowed && !doc.autosaveHeld && !doc.saveFailure &&
        doc.dirty && doc.meta.path && !doc.diskConflict && !isReadOnly()) {
      const retained = doc;
      const id = pane.documentId;
      const text = retained.readText;
      const save = async () => {
        if (!await settledEdits(retained) || retained.readText !== text) return;
        const result = await simplemd.save(text, false, id);
        if (!result) return;
        retained.savedText = result.text;
        retained.unavailableReason = result.unavailableReason;
        retained.dirty = !!result.unavailableReason || retained.readText !== result.text;
        options.changed();
      };
      retained.saveQueue = retained.saveQueue.then(save, save).catch(error => saveError(error, retained));
    }
    const blocks = doc.lastGoodBlocks ?? retainedReadBlocks;
    const anchor = anchors.read ?? suspendedAnchor;
    const read = readTabBlocks(blocks, anchor, pane.mountedReadText === doc.readText && doc.lastGoodBlocks !== null && !doc.mdx?.error);
    const snapshot: DormantDocument = {
      state: doc, editor: pane.editor?.snapshot() ?? retainedEditor,
      view: pane.view, mode: pane.mode,
      anchors: { ...anchors },
      readBlocks: read.blocks, readComplete: read.complete, readPath: doc.meta.path, readRevision: doc.revisionId,
      back: [...navBack], forward: [...navForward], disk: pendingDisk, seenOnReturn,
    };
    disposed = true;
    counter.destroy();
    document.removeEventListener("selectionchange", selectionChanged);
    window.removeEventListener("focus", refreshHead);
    window.removeEventListener("focus", retryImages);
    window.removeEventListener("online", retryImages);
    stopReaderFocus();
    clearOutlines();
    cancelAnimationFrame(layoutFrame);
    layoutObserver.disconnect();
    clearTimeout(changeTimer); ++changeSequence;
    simplemd.releaseView(pane.documentId);
    if (!doc.mdx?.error) doc.lastGoodBlocks = null;
    ++pane.readRenderSeq; ++pane.previewRenderSeq; ++pane.viewSeq;
    clearTimeout(pane.previewTimer); clearTimeout(pane.autosaveTimer);
    pane.readPending = null; pane.previewPending = false;
    dropEditor();
    destroyDiagrams(docEl); destroyDiagrams(previewEl);
    docEl.replaceChildren(); previewEl.replaceChildren();
    blockEls.delete(docEl); blockEls.delete(previewEl);
    return snapshot;
  }
  return {
    async contextMenu(context: import("../shared/native-context.js").NativeContext) {
      const id = pane.documentId;
      const heading = contextHeading, image = contextImage, table = contextTable;
      contextHeading = contextImage = contextTable = undefined;
      const request = async () => {
        const result = await simplemd.contextMenu(context, id, heading, !!image, !!table);
        if (disposed || pane.documentId !== id) return null;
        if (result?.kind === "copy-table" && table?.isConnected) { copyTable(table); return null; }
        if (result?.kind === "view-image" && image?.isConnected) { openImageView(image); return null; }
        if (result?.kind === "fragment") { await navigateLink(result.href); return null; }
        return result;
      };
      if (context.editable && pane.editor) await pane.editor.contextMenu(context, request);
      else await request();
    },
    activeChanged,
    reviewLockChanged,
    async navigate(target: import("../shared/types.js").DocumentLocation) {
      const owner = pane, id = pane.documentId;
      const current = () => !disposed && pane === owner;
      const from = linkOrigin?.documentId === id ? linkOrigin.anchor : undefined;
      if (target.kind === "start") return;
      if (target.kind === "line") return jumpToLine(target.line, reviewLocked());
      if (target.kind === "heading") {
        // An already-open target may still be switching from Source to Read.
        await (pane.view === "read" ? pane.readWork : pane.previewWork);
        if (!current()) return;
        const scope = pane.view === "read" ? docEl : previewEl;
        if (!fragmentTarget(scope, "#" + encodeURIComponent(target.heading)) || (pane.view === "edit" && pane.mode !== "split")) {
          const revision = doc.revisionId;
          if (!await settledEdits(doc) || !current() || doc.revisionId !== revision) return;
          const rendered = await simplemd.renderBlocks(currentText(), id, revision);
          if (!current() || doc.revisionId !== revision) return;
          doc.lastGoodBlocks = rendered.blocks;
          if (pane.view === "read") { ++pane.readRenderSeq; mountBlocks(docEl, rendered.blocks); }
          else if (pane.mode === "split") mountBlocks(previewEl, rendered.blocks);
        }
        const jump = resolveFragment("#" + encodeURIComponent(target.heading), target.focus === true && options.active());
        if (!jump) { toast("Couldn’t find that heading."); return; }
        if (from) recordHeadingDeparture(from);
        readRestoreAnchor = undefined;
        jump();
        if (from) updateChrome();
      }
    },
    load: onDoc, openSibling, suspend, settings: applySettings, command: handleCommand, saved: onSaved, diskChanged: onDiskChanged, follow: onFollow,
    refreshHeadLive() {
      if (!disposed && highlights.kind === "head") void refreshChanges();
    },
    focus(showIndicator = true) {
      if (pane.view === "edit") pane.editor?.focus();
      else if (showIndicator) focusReader(readScroll);
      else readScroll.focus({ preventScroll: true });
    },
    readPosition() { return pane.view === "read" ? visibleAnchor() : anchors.read; },
    get documentId() { return pane.documentId; },
    get meta() { return { ...doc.meta, dirty: doc.dirty }; },
    transition(busy: boolean) {
      transitioning = busy;
      editPane.inert = busy; readPane.inert = busy;
      updateEditorEditability();
      if (busy) clearTimeout(pane.autosaveTimer);
      else {
        scheduleAutosave();
        if (pane.view === "edit" && options.active() && !document.activeElement?.closest("#tabs, #folder-files")) {
          pane.editor?.focus();
          if (pane.editor) simplemd.perfMarker(pane.documentId, "ready-for-input");
        }
      }
    },
    flush() { return { revisionId: doc.revisionId, dirty: doc.dirty, text: currentText(), documentId: pane.documentId, conflict: doc.diskConflict, unavailable: !!doc.unavailableReason, pendingImage: pane.editor?.hasPendingImage() }; },
  };
}
export type PaneController = ReturnType<typeof createPane>;
