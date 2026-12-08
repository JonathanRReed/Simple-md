export type SourceAnchor = { kind: "start" } | { kind: "end" } | {
  kind: "line";
  line: number;
  offset: number;
  block?: { key: string; fraction: number };
};
const clamp = (value: number) => Math.max(0, Math.min(1, value));
const blocks = (root: HTMLElement) => [...root.querySelectorAll<HTMLElement>(":scope > [data-source-start]")];

/** Rendered blocks and deletion marks are flow boxes ordered by their bottom edge. */
export function firstBlockPast(nodes: ArrayLike<Element>, top: number): number {
  let lo = 0, hi = nodes.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if (nodes[mid]!.getBoundingClientRect().bottom > top) hi = mid;
    else lo = mid + 1;
  }
  return lo;
}

export function blockAnchor(root: HTMLElement, scroller: HTMLElement): SourceAnchor {
  if (scroller.scrollTop <= 1) return { kind: "start" };
  if (scroller.scrollTop >= scroller.scrollHeight - scroller.clientHeight - 1) return { kind: "end" };
  const top = scroller.getBoundingClientRect().top;
  const nodes = root.children as HTMLCollectionOf<HTMLElement>;
  const node = nodes[firstBlockPast(nodes, top)] ?? nodes[nodes.length - 1];
  if (!node) return { kind: "start" };
  const rect = node.getBoundingClientRect();
  const fraction = clamp((top - rect.top) / Math.max(1, rect.height));
  const start = Number(node.dataset.sourceStart), end = Number(node.dataset.sourceEnd);
  const position = start + fraction * Math.max(1, end - start);
  return { kind: "line", line: Math.floor(position), offset: position % 1, block: { key: node.dataset.blockKey ?? "", fraction } };
}

export function restoreBlockAnchor(root: HTMLElement, scroller: HTMLElement, anchor: SourceAnchor, mounted?: ReadonlyMap<string, HTMLElement>): void {
  if (anchor.kind === "start") { scroller.scrollTop = 0; return; }
  if (anchor.kind === "end") { scroller.scrollTop = scroller.scrollHeight; return; }
  const key = anchor.block?.key;
  let retained = key ? mounted?.get(key) : undefined;
  let node = retained;
  if (!node) {
    const nodes = blocks(root);
    if (key && !mounted) retained = nodes.find(block => block.dataset.blockKey === key);
    let preceding: HTMLElement | undefined;
    node = retained ?? nodes.find(block => {
      if (Number(block.dataset.sourceStart) > anchor.line) return false;
      preceding = block;
      return Number(block.dataset.sourceEnd) > anchor.line;
    }) ?? preceding ?? nodes[0];
  }
  if (!node) return;
  const start = Number(node.dataset.sourceStart), end = Number(node.dataset.sourceEnd);
  const fraction = retained ? anchor.block!.fraction : clamp((anchor.line + anchor.offset - start) / Math.max(1, end - start));
  const rect = node.getBoundingClientRect();
  scroller.scrollTop += rect.top - scroller.getBoundingClientRect().top + fraction * rect.height;
}
