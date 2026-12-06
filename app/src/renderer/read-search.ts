export interface ReadMatch {
  range: Range;
  block: Element;
  offset: number;
}

const blockSelector = "address, article, aside, blockquote, dd, details, div, dl, dt, figcaption, figure, footer, h1, h2, h3, h4, h5, h6, header, li, main, nav, p, pre, section, summary, td, th";
const hiddenSelector = "[hidden], [data-reader-image-status], [data-reader-math-status], script, style, button, svg, .katex-mathml";
const whitespace = /[\t\n\f\r ]+/g;
const literal = (query: string) => new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "giu");

/** Find literal text across inline nodes, without selecting or rewriting the document. */
export function readSearchRanges(root: HTMLElement, query: string): Range[] {
  return readSearchMatches(root, query).map(match => match.range);
}

export function readSearchMatches(root: HTMLElement, query: string): ReadMatch[] {
  if (!query) return [];
  const groups: { block: Element; offset: number; nodes: Text[]; pre: boolean }[] = [];
  let previousBlock: Element | null = null;
  const offsets = new Map<Element, number>();
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
    acceptNode: node => node instanceof Element && node.matches(hiddenSelector) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
  });
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (node instanceof Element) {
      if (node.matches(blockSelector) || node.matches("br, hr")) previousBlock = null;
      continue;
    }
    if (!(node instanceof Text) || !node.length) continue;
    const pre = node.parentElement?.closest("pre");
    const block = pre ?? node.parentElement?.closest(blockSelector) ?? root;
    const owner = block.closest("[data-block-key]") ?? root;
    const offset = offsets.get(owner) ?? 0;
    if (block !== previousBlock) {
      groups.push({ block: owner, offset, nodes: [], pre: !!pre });
      previousBlock = block;
    }
    groups.at(-1)!.nodes.push(node);
    offsets.set(owner, offset + node.length);
  }
  const matches: ReadMatch[] = [];
  const prose = literal(query.replace(whitespace, " "));
  const code = literal(query);
  for (const { block, offset, nodes, pre } of groups) {
    const raw = nodes.map(node => node.data).join("");
    const collapsed: { end: number; removed: number }[] = [];
    let removed = 0;
    const text = pre ? raw : raw.replace(whitespace, (space: string, start: number) => {
      if (space.length > 1) {
        const end = start - removed + 1;
        removed += space.length - 1;
        collapsed.push({ end, removed });
      }
      return " ";
    });
    let chunk = 0, nodeIndex = 0, beforeNode = 0;
    function point(position: number, end: boolean): { node: Text; offset: number; rawOffset: number } {
      while (collapsed[chunk] && collapsed[chunk]!.end <= position) chunk++;
      const rawOffset = position + (collapsed[chunk - 1]?.removed ?? 0);
      while (nodeIndex < nodes.length - 1 && (end ? beforeNode + nodes[nodeIndex]!.length < rawOffset : beforeNode + nodes[nodeIndex]!.length <= rawOffset)) {
        beforeNode += nodes[nodeIndex++]!.length;
      }
      return { node: nodes[nodeIndex]!, offset: rawOffset - beforeNode, rawOffset };
    }
    for (const match of text.matchAll(pre ? code : prose)) {
      const start = point(match.index, false);
      const end = point(match.index + match[0].length, true);
      const range = document.createRange();
      range.setStart(start.node, start.offset);
      range.setEnd(end.node, end.offset);
      matches.push({ range, block, offset: offset + start.rawOffset });
    }
  }
  return matches;
}

export function readMatchIndex(matches: ReadMatch[], previous?: ReadMatch): number {
  if (!previous) return -1;
  const { startContainer, startOffset } = previous.range;
  const sameNode = matches.findIndex(match => match.range.startContainer === startContainer && match.range.startOffset === startOffset);
  if (sameNode >= 0) return sameNode;
  const key = previous.block.getAttribute("data-block-key");
  return matches.findIndex(match => match.offset === previous.offset
    && (match.block === previous.block || (key !== null && match.block.getAttribute("data-block-key") === key)));
}

export function revealReadMatch(scope: HTMLElement, range: Range): void {
  let ancestor = range.startContainer.parentElement;
  const regions: HTMLElement[] = [];
  while (ancestor && scope.contains(ancestor)) {
    if (ancestor instanceof HTMLDetailsElement) ancestor.open = true;
    if (ancestor instanceof HTMLElement && ancestor.scrollWidth > ancestor.clientWidth && /^(auto|scroll)$/.test(getComputedStyle(ancestor).overflowX)) regions.push(ancestor);
    ancestor = ancestor.parentElement;
  }
  for (const region of regions) {
    const rect = range.getClientRects()[0];
    if (!rect) continue;
    const left = region.getBoundingClientRect().left + region.clientLeft;
    const right = left + region.clientWidth;
    if (rect.left < left || rect.right > right) region.scrollLeft += rect.left - left - region.clientWidth / 2;
  }
  const scroller = scope.closest<HTMLElement>(".scroller");
  const rect = range.getBoundingClientRect();
  if (scroller) {
    const bounds = scroller.getBoundingClientRect();
    if (rect.top < bounds.top || rect.bottom > bounds.bottom) scroller.scrollTop += rect.top - bounds.top - bounds.height / 2;
  }
}
