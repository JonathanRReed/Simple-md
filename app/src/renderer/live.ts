import { inlineMath } from "../shared/github-math.js";
import { advanceLiveContext, referenceContext, referenceDestination } from "./reference-context.js";
import { containRenderedTables } from "./table-scroll.js";
import { cellSourceOffset, tableFragment } from "./tables.js";
import { getMdxRanges, isInMdxRange, setMdxRanges } from "./mdx-syntax.js";
import { type RenderedHtml } from "../shared/render-tree.js";
import { mountRenderedHtml, updateFragments } from "./author-html.js";
import { foldEffect, unfoldEffect, foldedRanges, syntaxTree } from "@codemirror/language";
import { displayMath, expandRegion, imageHtmlRegions, codeHtmlRegions, liveTree, mapRegion, mathLines, mergeRegions, type Region } from "./live-regions.js";
import { type EditorState, type Extension, type Range, StateEffect, StateField } from "@codemirror/state";
import { Decoration, type DecorationSet, EditorView, ViewPlugin, WidgetType } from "@codemirror/view";
import type { SyntaxNode, Tree } from "@lezer/common";
import type { DocumentId } from "../shared/types.js";
import { livePreviewOff } from "../shared/live-preview.js";
import { metadataEnd, metadataField } from "./metadata.js";
import { destroyDiagrams, renderDiagrams } from "./diagrams.js";
import { liveBlockCache as blockCache, rememberLiveBlock } from "./live-block-cache.js";

/** Live Preview hides markdown syntax away from the cursor and renders heavy blocks in place. */
export interface LiveHost {
  documentId?: DocumentId;
  renderFragment(text: string): Promise<RenderedHtml>;
  remoteImages?(): boolean;
  baseUrl(): string | null;
  openLink(href: string): void;
  onViewImage?(image: HTMLImageElement): void;
}


const disposed = new WeakSet<HTMLElement>();
// Per image element: the latest source being loaded, and the text to show if it failed and the caret has left.
const imageEdits = new WeakMap<HTMLElement, { sequence: number; failed: string | null }>();

export const clearLiveCache = () => blockCache.clear();

const mathOptions = { throwOnError: false, trust: false, strict: "ignore", maxSize: 20, maxExpand: 1000 } as const;

/** The source offset under a click in rendered fenced code: one rendered line is one source line. */
export function fenceOffset(source: string, rendered: string, at: number): number | null {
  // A click below the last line of code belongs to that line, not to the closing fence.
  if (at >= rendered.length && rendered.endsWith("\n")) at = rendered.length - 1;
  const lines = source.split("\n"), shown = rendered.slice(0, at).split("\n");
  const index = shown.length, line = lines[index], text = rendered.split("\n")[index - 1];
  // Line 0 is the opening fence. The last line is the closing fence when the block has one.
  if (line === undefined || text === undefined || !line.endsWith(text)) return null;
  let offset = 0;
  for (let i = 0; i < index; i++) offset += lines[i]!.length + 1;
  // A fence in a list or a quote has a prefix on every source line that the rendered code does not.
  return offset + line.length - text.length + shown.at(-1)!.length;
}

function fenceClick(el: HTMLElement, source: string, event: MouseEvent): { offset: number; top: number } | null {
  const code = el.querySelector("pre > code");
  const caret = code && document.caretRangeFromPoint(event.clientX, event.clientY);
  if (!code || !caret || !code.contains(caret.startContainer)) return null;
  const before = document.createRange();
  before.setStart(code, 0); before.setEnd(caret.startContainer, caret.startOffset);
  const offset = fenceOffset(source, code.textContent ?? "", before.toString().length);
  if (offset === null) return null;
  // Where the clicked line starts on screen. A collapsed range at the start of a line can have no box.
  const box = caret.getClientRects()[0], height = parseFloat(getComputedStyle(code).lineHeight) || 20;
  return { offset, top: box && box.height ? box.top : event.clientY - height / 2 };
}

class RenderedBlock extends WidgetType {
  readonly base: string | null;
  constructor(
    readonly source: string,
    readonly kind: string,
    readonly host: LiveHost,
    readonly references = "",
    /** An image whose source is on screen for editing. The picture stays up while the source changes. */
    readonly editing = false,
  ) {
    super();
    this.base = host.baseUrl();
  }

  eq(other: RenderedBlock): boolean {
    return other.base === this.base && other.kind === this.kind && other.source === this.source && other.references === this.references && other.editing === this.editing;
  }

  /**
   * Keep an image's element when the caret enters or leaves its source and while the source is typed in.
   * A new address replaces the picture only once it has loaded. One that fails is shown as missing when
   * the caret leaves, so a half-typed address never blanks the picture and moves the text below it.
   */
  updateDOM(dom: HTMLElement, view: EditorView, from?: WidgetType): boolean {
    if (this.kind !== "image" || !(from instanceof RenderedBlock) || from.kind !== "image" || from.base !== this.base || disposed.has(dom)) return false;
    const state = imageEdits.get(dom) ?? { sequence: 0, failed: null };
    imageEdits.set(dom, state);
    const settle = () => {
      if (this.editing || state.failed === null) return;
      dom.textContent = state.failed; dom.className = "cm-image-missing";
      state.failed = null;
      view.requestMeasure();
    };
    if (from.source === this.source && from.references === this.references) { settle(); return true; }
    // Only the image being typed in keeps its element across a change of source. Any other pair is two different images.
    if (!this.editing || !from.editing) return false;
    const sequence = ++state.sequence, key = this.key();
    const current = () => !disposed.has(dom) && imageEdits.get(dom)?.sequence === sequence;
    void this.host.renderFragment(this.source + (this.references ? "\n\n" + this.references : "")).then(html => {
      if (!current()) return;
      const holder = document.createElement("span");
      mountRenderedHtml(holder, html, this.host.remoteImages?.() ?? true, this.host.documentId);
      const next = holder.querySelector("img"), shown = dom.querySelector("img");
      const fail = () => { if (current()) { state.failed = next?.alt || "Image not found"; settle(); } };
      if (!next?.getAttribute("src")) { state.failed = next?.alt || "Image"; settle(); return; }
      const done = () => {
        if (!current()) return;
        state.failed = null;
        rememberLiveBlock(key, html, this.estimatedHeight);
        view.requestMeasure();
      };
      if (shown && shown.getAttribute("src") === next.getAttribute("src")) { shown.alt = next.alt; if (next.title) shown.title = next.title; else shown.removeAttribute("title"); done(); return; }
      next.className = "cm-image";
      next.addEventListener("load", () => { if (current()) { dom.className = "cm-image"; dom.replaceChildren(next); done(); } }, { once: true });
      next.addEventListener("error", fail, { once: true });
    }).catch(() => { if (current()) { state.failed = "Image not found"; settle(); } });
    return true;
  }

  get estimatedHeight(): number {
    return blockCache.get(this.key())?.height ?? Math.max(48, this.source.split("\n").length * 26);
  }

  private key(): string {
    return `${this.base}\0${this.kind}\0${this.source}\0${this.references}`;
  }

  toDOM(view: EditorView): HTMLElement {
    const el = document.createElement(this.kind === "image" || this.kind === "html-inline" ? "span" : "div");
    el.className = this.kind === "image" ? "cm-image" : `cm-rendered cm-rendered-${this.kind} prose`;
    const key = this.key();
    const show = (html: RenderedHtml) => {
      // A later edit of this image's source owns the element now.
      if (disposed.has(el) || imageEdits.get(el)?.sequence) return;
      destroyDiagrams(el);
      mountRenderedHtml(el, html, this.host.remoteImages?.() ?? true, this.host.documentId);
      if (this.kind === "table") containRenderedTables(el, true);
      updateFragments(el);
      if (this.kind === "html-inline" && el.firstElementChild?.tagName === "P" && el.children.length === 1) {
        el.replaceChildren(...el.firstElementChild.childNodes);
      }
      if (this.kind === "image") {
        const image = el.querySelector("img");
        if (image?.getAttribute("src")) {
          image.className = "cm-image";
          image.loading = "lazy";
          image.addEventListener("load", () => { if (!disposed.has(el)) view.requestMeasure(); }, { once: true });
          image.addEventListener("error", () => {
            if (disposed.has(el)) return;
            el.textContent = image.alt || "Image not found";
            el.className = "cm-image-missing";
            view.requestMeasure();
          }, { once: true });
          el.replaceChildren(image);
        } else {
          el.textContent = image?.alt || "Image";
          el.className = "cm-image-missing";
        }
      }
      if (this.kind.startsWith("html")) for (const image of el.querySelectorAll("img")) {
        image.addEventListener("load", () => { if (!disposed.has(el)) view.requestMeasure(); });
      }
      el.style.minHeight = "";
      const prior = blockCache.get(key);
      if (prior?.html !== html) rememberLiveBlock(key, html, prior?.height ?? this.estimatedHeight);
      view.requestMeasure();
      void renderDiagrams(el).then(() => {
        if (disposed.has(el)) return;
        view.requestMeasure({ key: el,
          read: () => disposed.has(el) ? null : el.offsetHeight,
          write: height => {
            if (height === null || disposed.has(el)) return;
            const current = blockCache.get(key);
            if (current?.html === html) current.height = height;
          },
        });
      });
    };
    const cached = blockCache.get(key);
    if (cached) {
      show(cached.html);
    } else {
      el.style.minHeight = `${this.estimatedHeight}px`;
      const fragment = this.kind === "table" ? tableFragment(this.source) : this.source;
      void this.host.renderFragment(fragment + (this.references ? "\n\n" + this.references : "")).then(show).catch(() => {
        if (disposed.has(el)) return;
        el.textContent = this.source;
        el.style.minHeight = "";
        view.requestMeasure();
      });
    }
    let pointerDown: { x: number; y: number } | null = null;
    el.addEventListener("mousedown", (e) => {
      if (!(e instanceof MouseEvent) || e.button !== 0) { pointerDown = null; return; }
      const target = e.target as HTMLElement;
      if (target.closest("a, button") || target.matches("smd-table-scroll")) { pointerDown = null; return; }
      pointerDown = { x: e.clientX, y: e.clientY };
    });
    el.addEventListener("click", (e) => {
      if (!(e instanceof MouseEvent)) return;
      const target = e.target as HTMLElement;
      if (target.closest("button") || target.matches("smd-table-scroll")) return;
      const image = target instanceof HTMLImageElement ? target : target.closest<HTMLImageElement>("img");
      if (image && this.host.onViewImage && (e.altKey || (image.hasAttribute("data-live-image-view") && !target.closest("a")))) {
        if (pointerDown && Math.hypot(e.clientX - pointerDown.x, e.clientY - pointerDown.y) > 4) { pointerDown = null; return; }
        pointerDown = null;
        e.preventDefault();
        e.stopPropagation();
        this.host.onViewImage(image);
        return;
      }
      if (target.closest("a")) return;
      if (pointerDown && Math.hypot(e.clientX - pointerDown.x, e.clientY - pointerDown.y) > 4) { pointerDown = null; return; }
      pointerDown = null;
      const sel = window.getSelection();
      if (sel && !sel.isCollapsed && sel.anchorNode && el.contains(sel.anchorNode)) return;
      e.preventDefault();
      let anchor = view.posAtDOM(el);
      const cell = target.closest<HTMLTableCellElement>("td, th");
      if (this.kind === "table" && cell && cell.closest("table") === el.querySelector("table")) {
        const row = cell.parentElement;
        if (row instanceof HTMLTableRowElement) anchor += cellSourceOffset(this.source, row.rowIndex, cell.cellIndex);
      }
      const code = this.kind === "fence" ? fenceClick(el, this.source, e) : null;
      if (code) {
        // The source lines replace the rendered block. Scroll so the clicked line stays under the pointer.
        anchor += code.offset;
        const margin = Math.max(0, code.top - view.scrollDOM.getBoundingClientRect().top);
        view.dispatch({ selection: { anchor }, effects: EditorView.scrollIntoView(anchor, { y: "start", yMargin: margin }) });
      } else view.dispatch({ selection: { anchor }, scrollIntoView: true });
      view.focus();
    });
    return el;
  }

  destroy(dom: HTMLElement): void {
    disposed.add(dom);
    destroyDiagrams(dom);
  }

  ignoreEvent(): boolean {
    return true;
  }
}

class AlertTitleWidget extends WidgetType {
  constructor(readonly kind: string) {
    super();
  }
  eq(other: AlertTitleWidget): boolean {
    return other.kind === this.kind;
  }
  toDOM(): HTMLElement {
    const el = document.createElement("span");
    el.className = "cm-alert-title";
    el.textContent = this.kind;
    return el;
  }
}

class BulletWidget extends WidgetType {
  eq(): boolean {
    return true;
  }
  toDOM(): HTMLElement {
    const el = document.createElement("span");
    el.className = "cm-bullet";
    el.textContent = "•";
    return el;
  }
}

class CheckboxWidget extends WidgetType {
  constructor(
    readonly checked: boolean,
    readonly readOnly: boolean,
  ) {
    super();
  }
  eq(other: CheckboxWidget): boolean {
    return other.checked === this.checked && other.readOnly === this.readOnly;
  }
  toDOM(view: EditorView): HTMLElement {
    const box = document.createElement("input");
    box.type = "checkbox";
    box.className = "cm-task";
    box.checked = this.checked;
    box.disabled = this.readOnly;
    box.setAttribute("aria-label", this.checked ? "Completed task" : "Open task");
    box.addEventListener("mousedown", (e) => e.preventDefault());
    box.addEventListener("click", (e) => {
      e.preventDefault();
      if (view.state.readOnly) return;
      const at = view.posAtDOM(box);
      view.dispatch({ changes: { from: at + 1, to: at + 2, insert: this.checked ? " " : "x" } });
    });
    return box;
  }
  ignoreEvent(): boolean {
    return true;
  }
}

class RuleWidget extends WidgetType {
  eq(): boolean {
    return true;
  }
  toDOM(): HTMLElement {
    return document.createElement("hr");
  }
}

class InlineMathWidget extends WidgetType {
  constructor(readonly tex: string) {
    super();
  }
  eq(other: InlineMathWidget): boolean {
    return other.tex === this.tex;
  }
  toDOM(view: EditorView): HTMLElement {
    const el = document.createElement("span");
    el.className = "cm-math-inline";
    el.textContent = `$${this.tex}$`;
    void import("katex").then(({ default: katex }) => {
      if (!el.isConnected) return;
      el.innerHTML = katex.renderToString(this.tex, { ...mathOptions, displayMode: false });
      view.requestMeasure();
    }).catch(() => {});
    return el;
  }
}

const hide = Decoration.replace({});
const lineDeco = (cls: string, attrs?: Record<string, string>) => Decoration.line({ class: cls, attributes: attrs });

export function buildLiveDecorations(state: EditorState, host: LiveHost, region?: Region, math?: readonly Region[], existingTree?: Tree | null): DecorationSet {
  const doc = state.doc;
  if (livePreviewOff(doc.length)) return Decoration.none;
  const scope = region ?? { from: 0, to: doc.length };
  const tree = existingTree ?? liveTree(state, scope.to);
  if (!tree) return Decoration.none;

  const references = (source: string) => referenceContext(state, tree, source);
  const out: Range<Decoration>[] = [];
  const sel = state.selection.ranges;
  const touches = (from: number, to: number) => sel.some((r) => r.from <= to && r.to >= from);
  const lineTouches = (from: number, to: number) => touches(doc.lineAt(from).from, doc.lineAt(to).to);
  const fmEnd = metadataEnd(state);
  const blocked: Region[] = getMdxRanges(state).map(({ start, end }) => ({ from: start, to: end })); // ranges where inline scanning must not run

  const linesOf = (from: number, to: number, cb: (lineFrom: number, index: number) => void) => {
    const first = doc.lineAt(from).number;
    const last = Math.min(doc.lineAt(to).number, doc.lineAt(scope.to).number);
    for (let n = Math.max(first, doc.lineAt(scope.from).number); n <= last; n++) cb(doc.line(n).from, n - first);
  };

  if (fmEnd) blocked.push({ from: 0, to: fmEnd });

  for (const range of imageHtmlRegions(state, tree)) {
    const { from, to } = range;
    if (to < scope.from || from > scope.to || from < fmEnd || getMdxRanges(state).some(range => "capitalized" in range && range.capitalized && range.start < to && range.end > from)) continue;
    blocked.push({ from, to });
    if (!touches(from, to)) {
      const standalone = !doc.lineAt(from).text.slice(0, from - doc.lineAt(from).from).trim() &&
        !doc.lineAt(to).text.slice(to - doc.lineAt(to).from).trim();
      out.push(Decoration.replace({ widget: new RenderedBlock(doc.sliceString(from, to), standalone ? "html" : "html-inline", host, references(doc.sliceString(from, to))), block: standalone }).range(from, to));
    }
  }

  const block = (from: number, to: number, kind: string, source: string) => {
    blocked.push({ from, to });
    out.push(Decoration.replace({ widget: new RenderedBlock(source, kind, host, kind === "table" ? references(source) : ""), block: true }).range(from, to));
  };

  const intersects = (ranges: readonly Region[], from: number, to: number): boolean => {
    let lo = 0, hi = ranges.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (ranges[mid]!.to <= from) lo = mid + 1;
      else hi = mid;
    }
    return lo < ranges.length && ranges[lo]!.from < to;
  };
  // Blocks discovered during the walk skip their own children. Only pre-existing
  // ranges can overlap a node visited later in the same walk.
  const beforeWalk = mergeRegions(blocked);
  tree.iterate({
    from: scope.from, to: scope.to,
    enter(ref) {
      const { name, from, to } = ref;
      if (name === "Document") return;
      if (to <= scope.from || from > scope.to) return false;
      if (from < fmEnd || isInMdxRange(state, from)) return false;
      // A parent Markdown node may span JSX. Never replace any part of that node.
      if (intersects(beforeWalk, from, to)) return;
      const node = ref.node;

      switch (name) {
        case "ATXHeading1":
        case "ATXHeading2":
        case "ATXHeading3":
        case "ATXHeading4":
        case "ATXHeading5":
        case "ATXHeading6":
          out.push(lineDeco(`cm-heading cm-h${name.at(-1)}`).range(doc.lineAt(from).from));
          return;
        case "SetextHeading1":
        case "SetextHeading2":
          linesOf(from, to, (lf, i) => out.push(lineDeco(i === 0 ? `cm-heading cm-h${name.at(-1)}` : "cm-setext-rule").range(lf)));
          return;
        case "HeaderMark": {
          if (node.parent?.name.startsWith("ATX") && !lineTouches(from, to)) {
            const lineEnd = doc.lineAt(from).to;
            const ws = /^[ \t]+/.exec(doc.sliceString(to, lineEnd))?.[0].length ?? 0;
            out.push(hide.range(from, Math.min(to + ws, lineEnd)));
          }
          return;
        }
        case "Emphasis":
        case "StrongEmphasis":
        case "Strikethrough":
        case "InlineCode": {
          const cls = { Emphasis: "cm-em", StrongEmphasis: "cm-strong", Strikethrough: "cm-strike", InlineCode: "cm-inline-code" }[name]!;
          out.push(Decoration.mark({ class: cls }).range(from, to));
          return;
        }
        case "EmphasisMark":
        case "StrikethroughMark":
        case "CodeMark": {
          const p = node.parent;
          if (p && p.name !== "FencedCode" && !touches(p.from, p.to)) out.push(hide.range(from, to));
          return;
        }
        case "LinkReference": {
          const label = node.getChild("LinkLabel");
          if (!label) return;
          const match = /^\[\^([^\]\s]+)\]$/.exec(doc.sliceString(label.from, label.to));
          if (match) out.push(Decoration.mark({ class: "cm-footnote-ref", attributes: { "data-footnote": match[1]! } }).range(label.from, label.to));
          return false;
        }
        case "Link": {
          if (node.getChild("Image") && !touches(from, to)) {
            out.push(Decoration.replace({ widget: new RenderedBlock(doc.sliceString(from, to), "html-inline", host, references(doc.sliceString(from, to))) }).range(from, to));
            return false;
          }
          const marks = node.getChildren("LinkMark");
          const url = node.getChild("URL");
          const open = marks[0], close = marks[1];
          if (!open || !close) return;
          let href: string;
          if (marks.length >= 4 && url) {
            const rawHref = doc.sliceString(url.from, url.to);
            href = rawHref.startsWith("<") && rawHref.endsWith(">") ? rawHref.slice(1, -1) : rawHref;
          } else {
            if (marks.length !== 2 || url) return;
            const label = node.getChild("LinkLabel"), text = doc.sliceString(open.to, close.from);
            if (!label && text.startsWith("^") && text.length > 1) {
              // A footnote reference or the label of its note. Lezer has no footnote node.
              out.push(Decoration.mark({ class: "cm-footnote-ref", attributes: { "data-footnote": text.slice(1) } }).range(from, to));
              return false;
            }
            // Brackets are a link only when the document defines the label.
            const defined = referenceDestination(state, tree, label && label.to - label.from > 2 ? doc.sliceString(label.from + 1, label.to - 1) : text);
            if (defined === null) return;
            href = defined;
          }
          // An empty label has nothing to show once its syntax hides, and a mark may not be empty.
          if (touches(from, to) || open.to === close.from) {
            out.push(Decoration.mark({ class: "cm-link-source" }).range(from, to));
            return;
          }
          out.push(hide.range(open.from, open.to));
          out.push(Decoration.mark({ class: "cm-link", attributes: { "data-href": href, "data-markdown-destination": "", title: href } }).range(open.to, close.from));
          out.push(hide.range(close.from, to));
          // Keep going: emphasis and code inside the label are styled like anywhere else.
          return;
        }
        case "Autolink": {
          const url = node.getChild("URL");
          if (!url || url.from === url.to) return false;
          const target = doc.sliceString(url.from, url.to);
          const href = /^[a-z][a-z0-9+.-]*:/i.test(target) ? target : target.includes("@") ? "mailto:" + target : target;
          if (!touches(from, to)) { out.push(hide.range(from, url.from)); out.push(hide.range(url.to, to)); }
          out.push(Decoration.mark({ class: "cm-link", attributes: { "data-href": href, title: href } }).range(url.from, url.to));
          return false;
        }
        case "URL": {
          // A bare URL in prose. Destinations inside links, images and definitions never reach this case as links.
          if (from === to || /^(?:Link|Image|LinkReference|Autolink)$/.test(node.parent?.name ?? "")) return false;
          const target = doc.sliceString(from, to);
          const href = /^[a-z][a-z0-9+.-]*:/i.test(target) ? target : target.includes("@") && !target.startsWith("www.") ? "mailto:" + target : "http://" + target;
          out.push(Decoration.mark({ class: "cm-link", attributes: { "data-href": href, title: href } }).range(from, to));
          return false;
        }
        case "Image": {
          const source = doc.sliceString(from, to);
          if (touches(from, to)) {
            // The source is shown for editing and the picture stays after it, so nothing below moves by a picture's height.
            out.push(Decoration.widget({ widget: new RenderedBlock(source, "image", host, references(source), true), side: 1 }).range(to));
            return;
          }
          out.push(Decoration.replace({ widget: new RenderedBlock(source, "image", host, references(source)) }).range(from, to));
          return false;
        }
        case "Blockquote": {
          const first = doc.sliceString(from, Math.min(to, from + 40));
          const alert = /^>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]/i.exec(first)?.[1]?.toLowerCase();
          linesOf(from, to, (lf) => out.push(lineDeco(alert ? `cm-quote cm-alert cm-alert-${alert}` : "cm-quote").range(lf)));
          if (alert) {
            const line = doc.lineAt(from);
            const at = line.text.search(/\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]/i);
            if (at >= 0 && line.from >= scope.from && line.from <= scope.to && !touches(line.from, line.to)) {
              out.push(Decoration.replace({ widget: new AlertTitleWidget(alert) }).range(line.from + at, line.from + at + alert.length + 3));
            }
          }
          return;
        }
        case "QuoteMark": {
          if (!lineTouches(from, to)) {
            const lineEnd = doc.lineAt(from).to;
            const ws = /^[ \t]+/.exec(doc.sliceString(to, lineEnd))?.[0] ?? "";
            const hideLen = ws.length > 0 && ws.length <= 3 ? ws.length : ws.length > 0 ? 1 : 0;
            out.push(hide.range(from, to + hideLen));
          }
          return;
        }
        case "ListItem": {
          const nested = node.getChild("BulletList") ?? node.getChild("OrderedList");
          const end = nested ? Math.max(from, nested.from - 1) : to;
          const mark = node.getChild("ListMark");
          const indent = mark ? mark.to - doc.lineAt(from).from + 1 : 2;
          linesOf(from, end, (lf) => out.push(lineDeco("cm-li", { style: `--li-indent:${indent}` }).range(lf)));
          return;
        }
        case "ListMark": {
          const item = node.parent;
          const bullet = item?.parent?.name === "BulletList";
          if (!bullet || lineTouches(from, to)) return;
          const task = item?.getChild("Task");
          if (task) {
            const lineEnd = doc.lineAt(from).to;
            const end = task.from <= lineEnd && /^[ \t]+$/.test(doc.sliceString(to, task.from)) ? task.from : Math.min(to + 1, lineEnd);
            out.push(hide.range(from, end));
          } else {
            out.push(Decoration.replace({ widget: new BulletWidget() }).range(from, to));
          }
          return;
        }
        case "TaskMarker": {
          if (lineTouches(from, to)) return;
          const checked = /x/i.test(doc.sliceString(from, to));
          out.push(Decoration.replace({ widget: new CheckboxWidget(checked, state.readOnly) }).range(from, to));
          return;
        }
        case "HorizontalRule": {
          if (!lineTouches(from, to)) out.push(Decoration.replace({ widget: new RuleWidget() }).range(from, to));
          return;
        }
        case "FencedCode": {
          if (!touches(from, to)) {
            block(from, to, "fence", doc.sliceString(from, to));
          } else {
            blocked.push({ from, to });
            const last = doc.lineAt(to).number;
            linesOf(from, to, (lf, i) => {
              const n = doc.lineAt(lf).number;
              out.push(lineDeco(`cm-codeblock${i === 0 ? " cm-codeblock-first" : ""}${n === last ? " cm-codeblock-last" : ""}`).range(lf));
            });
          }
          return false;
        }
        case "Table": {
          if (!touches(from, to)) {
            block(from, to, "table", doc.sliceString(from, to));
          } else {
            blocked.push({ from, to });
            linesOf(from, to, (lf) => out.push(lineDeco("cm-table-source").range(lf)));
          }
          return false;
        }
        case "CodeBlock": {
          // Indented code has no fence to hide and no language. Give its lines the code look.
          blocked.push({ from, to });
          const last = doc.lineAt(to).number;
          linesOf(from, to, (lf, i) => {
            const n = doc.lineAt(lf).number;
            out.push(lineDeco(`cm-codeblock${i === 0 ? " cm-codeblock-first" : ""}${n === last ? " cm-codeblock-last" : ""}`).range(lf));
          });
          return false;
        }
        case "HTMLBlock":
        case "CommentBlock": {
          linesOf(from, to, (lf) => out.push(lineDeco("cm-html").range(lf)));
          blocked.push({ from, to });
          return false;
        }
        default:
          return;
      }
    },
  });

  for (const region of codeHtmlRegions(state, tree)) blocked.push(region);
  for (const range of math ?? displayMath(state, tree, mathLines(state), fmEnd)) {
    if (range.to < scope.from || range.from > scope.to) continue;
    if (touches(range.from, range.to)) {
      linesOf(range.from, range.to, (lf) => out.push(lineDeco("cm-math-source").range(lf)));
      blocked.push(range);
    } else block(range.from, range.to, "math", doc.sliceString(range.from, range.to));
  }

  const inlineBlocked = mergeRegions(blocked);
  for (let n = doc.lineAt(scope.from).number; n <= doc.lineAt(scope.to).number; n++) {
    const line = doc.line(n);
    if (!line.text.includes("$") || intersects(inlineBlocked, line.from, line.from + 1)) continue;
    for (const m of inlineMath(line.text)) {
      const from = line.from + m.from;
      const to = line.from + m.to;
      if (touches(from, to) || isInMdxRange(state, from) || intersects(inlineBlocked, from, to)) continue;
      let inner: SyntaxNode | null = tree.resolveInner(from, 1);
      let code = false;
      while (inner) {
        // Dollar/backtick math intentionally contains a CodeMark at its second character.
        if (["InlineCode", "FencedCode", "CodeBlock", "URL", "HTMLTag", "HTMLBlock"].includes(inner.name)) code = true;
        inner = inner.parent;
      }
      if (code) continue;
      out.push(Decoration.replace({ widget: new InlineMathWidget(m.source) }).range(from, to));
    }
  }

  return Decoration.set(out, true);
}

/** Frontmatter is not markdown, so mute it in every mode instead of letting the parser read it as a heading. */
const frontmatterLines = StateField.define<DecorationSet>({
  create: (state) => frontmatterDecorations(state),
  // The boundary object is the same until an edit reaches the block, so typing in the body only maps positions.
  update: (deco, tr) => !tr.docChanged ? deco : tr.state.field(metadataField) === tr.startState.field(metadataField) ? deco.map(tr.changes) : frontmatterDecorations(tr.state),
  provide: (f) => EditorView.decorations.from(f),
});
export const frontmatterExtension: Extension = [metadataField, frontmatterLines];

function frontmatterDecorations(state: EditorState): DecorationSet {
  const end = metadataEnd(state);
  if (!end) return Decoration.none;
  const lines: Range<Decoration>[] = [];
  const last = state.doc.lineAt(Math.max(0, end - 1)).number;
  for (let n = 1; n <= last; n++) lines.push(lineDeco("cm-frontmatter", { spellcheck: "false" }).range(state.doc.line(n).from));
  return Decoration.set(lines);
}

export const setLiveViewport = StateEffect.define<Region>();

/**
 * `initial` is where the editor is about to show its first screen: the viewport a returning tab had,
 * or the one on screen when Live is switched on. Without it the first decorations cover the top of
 * the document, and a view that opens further down paints one frame of raw Markdown.
 */
export function liveDecorationField(host: LiveHost, initial?: Region) {
  return StateField.define({
    create(state) {
      const length = state.doc.length;
      const viewport = initial ? { from: Math.min(initial.from, length), to: Math.min(initial.to, length) } : { from: 0, to: Math.min(length, 12_000) };
      const tree = livePreviewOff(length) ? null : liveTree(state, viewport.to);
      const markers = mathLines(state);
      const math = tree ? displayMath(state, tree, markers, metadataEnd(state)) : [];
      const scope = tree ? expandRegion(state, tree, viewport, math) : viewport;
      return { decorations: tree ? buildLiveDecorations(state, host, scope, math, tree) : Decoration.none, tree, markers, math, viewport };
    },
    update(value, tr) {
      const viewportEffect = tr.effects.find(e => e.is(setLiveViewport));
      const viewport = viewportEffect?.value ?? mapRegion(value.viewport, tr.changes);
      const mdxChanged = tr.effects.some(e => e.is(setMdxRanges));
      const markers = tr.docChanged ? mathLines(tr.state, value.markers, tr) : value.markers;
      if (livePreviewOff(tr.state.doc.length)) return { ...value, decorations: Decoration.none, tree: null, viewport, markers, math: [] };
      const tree = tr.docChanged || viewportEffect || syntaxTree(tr.state) !== syntaxTree(tr.startState) ? liveTree(tr.state, viewport.to) : value.tree;
      // Keep mapped decorations while parsing is incomplete so Live never flashes raw Markdown.
      // A missing tree still forces a fresh visible set once parsing catches up.
      if (!tree) return { ...value, decorations: value.decorations.map(tr.changes), tree: null, viewport, markers, math: value.math.map(r => mapRegion(r, tr.changes)) };
      // Before anything asks for the new context: carry the old one across the edit.
      if (tr.docChanged && value.tree) advanceLiveContext(tr.startState, value.tree, tr.state, tree, tr.changes);
      const fmEnd = metadataEnd(tr.state);
      const math = tr.docChanged || mdxChanged || tree !== value.tree ? displayMath(tr.state, tree, markers, fmEnd) : value.math;
      const scope = expandRegion(tr.state, tree, viewport, math);
      const referencesChanged = tr.docChanged && referenceContext(tr.state, tree) !== (value.tree ? referenceContext(tr.startState, value.tree) : "");
      const folds = foldedRanges(tr.state);
      const foldsChanged = folds.size !== foldedRanges(tr.startState).size || tr.effects.some(effect => effect.is(foldEffect) || effect.is(unfoldEffect));
      const full = foldsChanged || referencesChanged || tr.startState.readOnly !== tr.state.readOnly || viewportEffect || mdxChanged || !value.tree || (!tr.docChanged && tree !== value.tree);
      const dirty: Region[] = [];
      const add = (region: Region) => {
        const expanded = expandRegion(tr.state, tree, region, math);
        if (expanded.to >= scope.from && expanded.from <= scope.to) dirty.push(expanded);
      };
      if (full) dirty.push(scope);
      else {
        tr.changes.iterChangedRanges((a, b, c, d) => {
          // Include adjacent lines for setext headings and joining/splitting blocks.
          const oldDoc = tr.startState.doc, doc = tr.state.doc;
          const oldRange = expandRegion(tr.startState, value.tree!, {
            from: oldDoc.line(Math.max(1, oldDoc.lineAt(a).number - 1)).from,
            to: oldDoc.line(Math.min(oldDoc.lines, oldDoc.lineAt(b).number + 1)).to,
          }, value.math);
          let region = { from: Math.min(tr.changes.mapPos(oldRange.from, -1), doc.line(Math.max(1, doc.lineAt(c).number - 1)).from),
            to: Math.max(tr.changes.mapPos(oldRange.to, 1), doc.line(Math.min(doc.lines, doc.lineAt(d).number + 1)).to) };
          const inverse = tr.changes.invertedDesc;
          for (;;) {
            const next = expandRegion(tr.state, tree, region, math);
            const old = expandRegion(tr.startState, value.tree!, mapRegion(next, inverse), value.math);
            const mapped = mapRegion(old, tr.changes);
            const expanded = { from: Math.min(next.from, mapped.from), to: Math.max(next.to, mapped.to) };
            if (expanded.from === region.from && expanded.to === region.to) break;
            region = expanded;
          }
          add(region);
        });
        if (tr.docChanged && fmEnd !== tr.changes.mapPos(metadataEnd(tr.startState), 1)) {
          add({ from: 0, to: Math.max(fmEnd, tr.changes.mapPos(metadataEnd(tr.startState), 1)) });
        }
        if (tr.docChanged) {
          const oldMath = value.math.map(r => mapRegion(r, tr.changes));
          for (const r of oldMath) if (!math.some(m => m.from === r.from && m.to === r.to)) add(r);
          for (const r of math) if (!oldMath.some(m => m.from === r.from && m.to === r.to)) add(r);
        }
        if (tr.selection || tr.docChanged) {
          for (const r of tr.startState.selection.ranges) add(mapRegion(r, tr.changes));
          for (const r of tr.state.selection.ranges) add(r);
        }
      }
      const previousScope = value.tree ? mapRegion(expandRegion(tr.startState, value.tree, value.viewport, value.math), tr.changes) : scope;
      if (scope.from < previousScope.from) add({ from: scope.from, to: previousScope.from });
      if (scope.to > previousScope.to) add({ from: previousScope.to, to: scope.to });
      let decorations = full ? Decoration.none : value.decorations.map(tr.changes);
      // A changed fence can split a previous replacement. Invalidate that entire
      // replacement before filtering it, then expand against the new syntax tree.
      for (let i = 0; i < dirty.length; i++) {
        let region = dirty[i]!;
        for (;;) {
          let from = region.from, to = region.to;
          decorations.between(from, to, (a, b) => { from = Math.min(from, a); to = Math.max(to, b); });
          const expanded = expandRegion(tr.state, tree, { from, to }, math);
          if (expanded.from === region.from && expanded.to === region.to) break;
          region = expanded;
        }
        dirty[i] = region;
      }
      for (const region of mergeRegions(dirty)) {
        const visible = { from: Math.max(scope.from, region.from), to: Math.min(scope.to, region.to) };
        const replacement = buildLiveDecorations(tr.state, host, visible, math, tree);
        const add: Range<Decoration>[] = [];
        for (let cursor = replacement.iter(); cursor.value; cursor.next()) add.push(cursor.value.range(cursor.from, cursor.to));
        decorations = decorations.update({ filterFrom: region.from, filterTo: region.to,
          filter: (from, to) => to < region.from || from > region.to, add, sort: true });
      }
      decorations = decorations.update({ filter: (from, to) => {
        if (from < scope.from || to > scope.to) return false;
        let hidden = false;
        folds.between(from, to, (a, b) => { if (a < to && b > from) hidden = true; });
        return !hidden;
      } });
      return { decorations, tree, markers, math, viewport };
    },
    provide: f => EditorView.decorations.from(f, value => value.decorations),
  });
}

export function liveExtension(host: LiveHost, initial?: Region): Extension {
  const field = liveDecorationField(host, initial);
  // Block replacements must come from a state field. Publish the measured viewport
  // after CodeMirror's update, never dispatch recursively from a view update.
  const viewport = ViewPlugin.fromClass(class {
    frame = 0;
    destroyed = false;
    constructor(readonly view: EditorView) {
      // A new view starts at the top and scrolls to its restored position in its first measure.
      // Publishing the viewport before that would throw away the decorations made for that position.
      if (initial) view.requestMeasure({ read() {}, write: () => this.schedule() });
      else this.schedule();
    }
    update(update: import("@codemirror/view").ViewUpdate) {
      if (update.viewportChanged || syntaxTree(update.state) !== syntaxTree(update.startState)) this.schedule();
    }
    schedule() {
      if (this.destroyed || this.frame) return;
      this.frame = requestAnimationFrame(() => {
        this.frame = 0;
        const { from, to } = this.view.viewport;
        const current = this.view.state.field(field).viewport;
        if (from !== current.from || to !== current.to || syntaxTree(this.view.state) !== this.view.state.field(field).tree) {
          this.view.dispatch({ effects: setLiveViewport.of({ from, to }) });
        }
      });
    }
    destroy() { this.destroyed = true; cancelAnimationFrame(this.frame); }
  });

  const linkClicks = EditorView.domEventHandlers({
    click(event, view) {
      const note = (event.target as HTMLElement).closest<HTMLElement>(".cm-footnote-ref");
      if (note?.dataset.footnote && (event.metaKey || event.ctrlKey)) {
        // Jump between a reference and its note. The note is the line that starts with the label and a colon.
        const marker = `[^${note.dataset.footnote}]`, here = view.state.doc.lineAt(view.posAtDOM(note));
        const isNote = (text: string) => new RegExp(`^ {0,3}${marker.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}:`).test(text);
        const fmEnd = metadataEnd(view.state);
        const tree = syntaxTree(view.state);
        let fence: { char: string; length: number } | null = null;
        for (let n = 1; n <= view.state.doc.lines; n++) {
          const line = view.state.doc.line(n);
          if (line.from < fmEnd) continue;
          if (fence) {
            const close = /^(?: {0,3}>[ \t]?)* {0,3}(`{3,}|~{3,})[ \t]*$/.exec(line.text);
            if (close && close[1]![0] === fence.char && close[1]!.length >= fence.length) fence = null;
            continue;
          }
          const open = /^(?: {0,3}>[ \t]?)* {0,3}(`{3,}|~{3,})/.exec(line.text);
          if (open) {
            const seq = open[1]!;
            if (seq[0] === "~" || !line.text.slice(open[0].length).includes("`")) {
              fence = { char: seq[0]!, length: seq.length };
              continue;
            }
          }
          if (n === here.number || isNote(line.text) === isNote(here.text)) continue;
          let at = line.text.indexOf(marker);
          while (at >= 0) {
            const pos = line.from + at;
            let inCode = false;
            if (pos < tree.length) {
              for (let cur: SyntaxNode | null = tree.resolveInner(pos, 1); cur; cur = cur.parent) {
                if (/^(?:FencedCode|CodeBlock|InlineCode)$/.test(cur.name)) { inCode = true; break; }
              }
            }
            if (!inCode) {
              event.preventDefault();
              view.dispatch({ selection: { anchor: pos + marker.length }, scrollIntoView: true });
              return true;
            }
            at = line.text.indexOf(marker, at + marker.length);
          }
        }
        return false;
      }
      const link = (event.target as HTMLElement).closest<HTMLElement>(".cm-link");
      const href = link?.dataset.href;
      if (!href) return false;
      // Plain clicks place the cursor, which reveals the markup for editing.
      if (!(event.metaKey || event.ctrlKey)) return false;
      event.preventDefault();
      if (link.hasAttribute("data-markdown-destination") && /[\\&]/.test(href)) {
        // Decode once, just as Read does. Keep the parser off the editor's startup path.
        void import("markdown-it").then(({ default: MarkdownIt }) => {
          if (view.dom.isConnected) host.openLink(MarkdownIt().utils.unescapeAll(href));
        });
      } else host.openLink(href);
      return true;
    },
  });

  const theme = EditorView.baseTheme({
    ".cm-footnote-ref": { color: "var(--accent)", fontSize: "0.85em", cursor: "pointer" },
  });
  return [metadataField, field, viewport, linkClicks, theme];
}

export type { SyntaxNode };
