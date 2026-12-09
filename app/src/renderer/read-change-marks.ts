import type { WordEdit } from "../shared/change-highlights.js";

export function removalMark(text: string, previous = false): HTMLElement {
  const marker = document.createElement("span");
  marker.className = "change-removal";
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
  marker.append(button);
  return marker;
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
    const marker = removalMark(deleted, !!removed);
    marker.classList.add("change-removal-block");
    root.prepend(marker);
    nodes.push(marker);
  }
  // A new render can replace a block's contents while keeping its wrapper.
  painted.set(root, { firstChild: root.firstChild, source, edits, removed, nodes, precise });
  return precise;
}
