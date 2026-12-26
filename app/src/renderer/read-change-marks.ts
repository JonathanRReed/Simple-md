import type { WordEdit } from "../shared/change-highlights.js";

export interface RemovalMarkOptions {
  previous?: boolean;
  block?: boolean;
}

export interface RemovalPopoverOptions {
  copy(text: string): Promise<boolean>;
  restore?(text: string): void;
}

const INLINE_DELETION_MAX = 240;

function inlineDeletionExcerpt(text: string): string {
  const collapsed = text.replace(/\s+/g, " ").trim();
  if (collapsed.length <= INLINE_DELETION_MAX) return collapsed;
  return collapsed.slice(0, INLINE_DELETION_MAX - 1).trimEnd() + "…";
}

export function removalMark(text: string, previousOrOptions: boolean | RemovalMarkOptions = false): HTMLElement {
  const previous = typeof previousOrOptions === "boolean" ? previousOrOptions : !!previousOrOptions.previous;
  const block = typeof previousOrOptions === "object" && !!previousOrOptions.block;
  const marker = document.createElement("span");
  marker.className = block ? "change-removal change-removal-block" : "change-removal";
  marker.contentEditable = "false";
  const button = document.createElement("button");
  button.type = "button";
  button.setAttribute("aria-label", (previous ? "Previous text: " : "Deleted: ") + text);
  button.dataset.deleted = text;
  button.addEventListener("keydown", event => {
    if (event.key === "Escape") { button.dataset.dismissed = ""; event.stopPropagation(); }
  });
  const reset = () => { delete button.dataset.dismissed; };
  button.addEventListener("blur", reset);
  button.addEventListener("pointerleave", reset);
  const del = document.createElement("del");
  del.className = "change-inline-del";
  del.setAttribute("aria-hidden", "true");
  del.textContent = inlineDeletionExcerpt(text);
  marker.append(button, del);
  return marker;
}

let activePopoverClose: (() => void) | null = null;

export function openRemovalPopover(button: HTMLButtonElement, options: RemovalPopoverOptions): () => void {
  activePopoverClose?.();

  const deleted = button.dataset.deleted ?? "";
  const popover = document.createElement("div");
  popover.className = "change-popover";
  popover.setAttribute("role", "dialog");
  popover.setAttribute("aria-label", "Deleted text");
  popover.style.position = "fixed";
  popover.style.zIndex = "60";

  const body = document.createElement("div");
  body.className = "change-popover-text";
  body.tabIndex = 0;
  body.style.userSelect = "text";
  body.textContent = deleted;

  const actions = document.createElement("div");
  actions.className = "change-popover-actions";

  let copyTimer: number | undefined;
  const copyBtn = document.createElement("button");
  copyBtn.type = "button";
  copyBtn.className = "change-popover-copy";
  copyBtn.textContent = "Copy";
  let copyAttempt = 0;
  copyBtn.addEventListener("click", async () => {
    const attempt = ++copyAttempt;
    clearTimeout(copyTimer);
    copyBtn.textContent = "Copy";
    if (!await options.copy(deleted) || attempt !== copyAttempt || !copyBtn.isConnected) return;
    copyBtn.textContent = "Copied";
    copyTimer = window.setTimeout(() => {
      if (copyBtn.isConnected) copyBtn.textContent = "Copy";
    }, 1500);
  });
  actions.append(copyBtn);

  let restoreBtn: HTMLButtonElement | null = null;
  if (options.restore) {
    restoreBtn = document.createElement("button");
    restoreBtn.type = "button";
    restoreBtn.className = "change-popover-restore";
    restoreBtn.textContent = "Restore";
    const restoreFn = options.restore;
    restoreBtn.addEventListener("click", () => {
      close(true);
      restoreFn(deleted);
    });
    actions.append(restoreBtn);
  }

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "change-popover-close";
  closeBtn.setAttribute("aria-label", "Close");
  closeBtn.textContent = "×";
  closeBtn.addEventListener("click", () => close(true));
  actions.append(closeBtn);

  popover.append(body, actions);
  document.body.append(popover);

  const anchor = button.getBoundingClientRect();
  const rect = popover.getBoundingClientRect();
  const width = rect.width || 240;
  const height = rect.height || 80;
  const left = Math.max(8, Math.min(anchor.left, window.innerWidth - width - 8));
  const fitsBelow = anchor.bottom + height + 8 <= window.innerHeight;
  const top = Math.max(8, fitsBelow ? anchor.bottom + 6 : anchor.top - height - 6);
  popover.style.left = `${left}px`;
  popover.style.top = `${top}px`;

  button.dataset.dismissed = "";
  button.setAttribute("aria-expanded", "true");

  const events = new AbortController();
  const { signal } = events;
  let closed = false;

  const close = (restoreFocus = false) => {
    if (closed) return;
    closed = true;
    clearTimeout(copyTimer);
    events.abort();
    popover.remove();
    button.removeAttribute("aria-expanded");
    if (activePopoverClose === closeFn) activePopoverClose = null;
    if (restoreFocus && button.isConnected) button.focus({ preventScroll: true });
  };
  const closeFn = () => close(false);
  activePopoverClose = closeFn;

  const onOutside = (event: Event) => {
    const target = event.target;
    if (target instanceof Node && (popover.contains(target) || button.contains(target))) return;
    close(false);
  };
  document.addEventListener("pointerdown", onOutside, { capture: true, signal });
  document.addEventListener("click", onOutside, { capture: true, signal });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close(true);
    }
  }, { capture: true, signal });
  document.addEventListener("scroll", event => {
    if (event.target instanceof Node && popover.contains(event.target)) return;
    close(false);
  }, { capture: true, signal });
  window.addEventListener("resize", () => close(false), { signal });

  copyBtn.focus({ preventScroll: true });
  return closeFn;
}

interface WordPaint {
  firstChild: ChildNode | null;
  source: string;
  edits: readonly WordEdit[] | undefined;
  removed?: string;
  nodes: HTMLElement[];
  precise: boolean;
}
const painted = new WeakMap<HTMLElement, WordPaint>();

/** A rendered word can be marked only if its literal position in the source is unambiguous. */
function projectChanges(root: HTMLElement, source: string, edits: readonly WordEdit[]): { nodes: HTMLElement[]; unmatched: WordEdit[] } {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const candidates: { node: Text; start: number; end: number }[] = [];
  const item = root.matches("li") ? root : null;
  let cursor = 0;
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = (node as Text).data, parent = node.parentElement;
    if (!text.trim() || !parent || parent.closest("button, [hidden], .katex, .change-removal") ||
        item && parent.closest("li") !== item) continue;
    const start = source.indexOf(text, cursor);
    if (start === -1) continue;
    cursor = start + text.length;
    candidates.push({ node: node as Text, start, end: cursor });
  }

  const positions: typeof candidates = [];
  cursor = source.length;
  for (const position of candidates.reverse()) {
    const { node, start } = position;
    const match = cursor < node.length ? -1 : source.lastIndexOf(node.data, cursor - node.length);
    if (match < 0) continue;
    cursor = match;
    if (match === start) positions.push(position);
  }
  positions.reverse();

  const ops: { node: Text; from: number; to: number; removed?: string }[] = [];
  const unmatched: WordEdit[] = [];
  for (const edit of edits) {
    const { from, to, removed } = edit;
    let offset = from;
    const start = ops.length;
    for (const pos of positions) {
      const a = Math.max(from, pos.start), b = Math.min(to, pos.end);
      if (a >= b) continue;
      if (source.slice(offset, a).trim()) break;
      ops.push({ node: pos.node, from: a - pos.start, to: b - pos.start, removed: start === ops.length ? removed : undefined });
      offset = b;
    }
    if (source.slice(offset, to).trim()) { ops.length = start; unmatched.push(edit); continue; }
    if (from === to && removed) {
      const pos = positions.find(pos => from <= pos.end) ?? positions.at(-1);
      if (!pos || from < pos.start && source.slice(from, pos.start).trim() ||
          from > pos.end && source.slice(pos.end, from).trim()) { unmatched.push(edit); continue; }
      const index = Math.max(0, Math.min(from - pos.start, pos.node.length));
      ops.push({ node: pos.node, from: index, to: index, removed });
    }
  }

  const nodes: HTMLElement[] = [];
  for (const { node, from, to, removed } of ops.reverse()) {
    if (from === to) {
      const marker = removalMark(removed!);
      const link = node.parentElement?.closest("a");
      if (link) link.before(marker);
      else node.splitText(from).before(marker);
      nodes.push(marker);
      continue;
    }
    node.splitText(to);
    const changed = node.splitText(from);
    const mark = document.createElement("span");
    mark.className = "change-word";
    changed.replaceWith(mark);
    mark.append(changed);
    nodes.push(mark);
    if (removed) {
      const marker = removalMark(removed);
      (mark.closest("a") ?? mark).before(marker);
      nodes.push(marker);
    }
  }
  return { nodes, unmatched };
}

export function paintReadWords(root: HTMLElement, source: string, edits?: readonly WordEdit[], removed?: string): boolean {
  const previous = painted.get(root);
  if (previous && previous.firstChild === root.firstChild && previous.source === source && previous.removed === removed &&
      (previous.edits === edits || edits?.length === previous.edits?.length &&
        edits?.every((edit, index) => {
          const prior = previous.edits![index]!;
          return prior.from === edit.from && prior.to === edit.to && prior.removed === edit.removed;
        })) &&
      previous.nodes.every(node => root.contains(node))) return previous.precise;
  if (previous) {
    for (const node of previous.nodes) {
      const parent = node.parentNode;
      if (node.classList.contains("change-word")) node.replaceWith(...node.childNodes);
      else node.remove();
      parent?.normalize();
    }
    painted.delete(root);
  }
  if (!edits && !removed) return false;
  const projection = edits && projectChanges(root, source, edits);
  const precise = !!projection && !projection.unmatched.length;
  const nodes = projection?.nodes ?? [];
  const deleted = removed ?? projection?.unmatched.flatMap(edit => edit.removed ? [edit.removed] : []).join("\n");
  if (deleted) {
    const marker = removalMark(deleted, { previous: !!removed, block: true });
    root.prepend(marker);
    nodes.push(marker);
  }
  // A new render can replace a block's contents while keeping its wrapper.
  painted.set(root, { firstChild: root.firstChild, source, edits, removed, nodes, precise });
  return precise;
}
