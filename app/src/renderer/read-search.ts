/** Find literal text across inline nodes, without selecting or rewriting the document. */
export interface ReadMatch {
  range: Range;
  block: Element;
  offset: number;
}

export function readSearchRanges(root: HTMLElement, query: string): Range[] {
  return readSearchMatches(root, query).map(match => match.range);
}

export function readSearchMatches(root: HTMLElement, query: string): ReadMatch[] {
  if (!query) return [];
  const groups: { block: Element; offset: number; nodes: Text[] }[] = [];
  const offsets = new Map<Element, number>();
  let previousBlock: Element | null = null;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (!(node instanceof Text) || !node.parentElement || node.parentElement.closest("[hidden], script, style, button, svg, .katex-mathml")) continue;
    const block = node.parentElement.closest("p, li, pre, th, td, h1, h2, h3, h4, h5, h6, summary, .block") ?? root;
    const owner = block.closest("[data-block-key]") ?? root;
    const offset = offsets.get(owner) ?? 0;
    if (block !== previousBlock) { groups.push({ block: owner, offset, nodes: [] }); previousBlock = block; }
    groups.at(-1)!.nodes.push(node);
    offsets.set(owner, offset + node.length);
  }
  const ranges: ReadMatch[] = [];
  const pattern = new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "giu");
  for (const { block, offset: blockOffset, nodes } of groups) {
    const text = nodes.map(node => node.data).join("");
    for (const match of text.matchAll(pattern)) {
      const start = match.index, end = start + match[0].length;
      let offset = 0;
      const range = document.createRange();
      for (const node of nodes) {
        const next = offset + node.length;
        if (start >= offset && start < next) range.setStart(node, start - offset);
        if (end > offset && end <= next) { range.setEnd(node, end - offset); break; }
        offset = next;
      }
      ranges.push({ range, block, offset: blockOffset + start });
    }
  }
  return ranges;
}
