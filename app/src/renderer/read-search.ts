import type { RegexFindReply, RegexFindRequest } from "./read-find-worker.js";

export interface ReadMatch {
  range: Range;
  block: Element;
  offset: number;
}

const blockSelector = "address, article, aside, blockquote, dd, details, div, dl, dt, figcaption, figure, footer, h1, h2, h3, h4, h5, h6, header, li, main, nav, p, pre, section, summary, td, th";
const hiddenSelector = "[hidden], [data-reader-image-status], [data-reader-math-status], script, style, button, svg, .katex-mathml";
const whitespace = /[\t\n\f\r ]+/g;
const literal = (query: string, caseSensitive: boolean) => new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), caseSensitive ? "gu" : "giu");

/** Find literal text across inline nodes, without selecting or rewriting the document. */
export function readSearchRanges(root: HTMLElement, query: string): Range[] {
  return readSearchMatches(root, query).map(match => match.range);
}

type ReadGroup = { block: Element; offset: number; nodes: Text[]; pre: boolean };
type AncestorFrame = { pre: Element | null; block: Element; owner: Element; nearestOwner: Element };

const REGEX_WORKER_IDLE_MS = 10_000;
let regexWorker: Worker | null = null;
let regexWorkerIdle: ReturnType<typeof setTimeout> | undefined;
let regexWorkerBusy = false;

function killRegexWorker(): void {
  clearTimeout(regexWorkerIdle);
  regexWorkerIdle = undefined;
  regexWorkerBusy = false;
  regexWorker?.terminate();
  regexWorker = null;
}

function acquireRegexWorker(): Worker {
  clearTimeout(regexWorkerIdle);
  regexWorkerIdle = undefined;
  if (regexWorker && regexWorkerBusy) killRegexWorker();
  if (!regexWorker) regexWorker = new Worker(new URL("./read-find-worker.js", location.href));
  regexWorkerBusy = true;
  return regexWorker;
}

function releaseRegexWorker(worker: Worker): void {
  if (worker !== regexWorker) return;
  regexWorkerBusy = false;
  worker.onmessage = null;
  worker.onerror = null;
  clearTimeout(regexWorkerIdle);
  regexWorkerIdle = setTimeout(killRegexWorker, REGEX_WORKER_IDLE_MS);
}

function* readGroups(root: HTMLElement, bounded = false): Generator<ReadGroup | null> {
  let group: ReadGroup | undefined;
  let budget = 2_000_000, visited = 0;
  let previousBlock: Element | null = null;
  const offsets = new Map<Element, number>();
  const rootPre = root.closest("pre");
  const rootBlock = rootPre ?? root.closest(blockSelector) ?? root;
  const rootNearestOwner = root.closest("[data-block-key]") ?? root;
  const rootOwner = rootBlock.closest("[data-block-key]") ?? root;
  const frames: AncestorFrame[] = [{ pre: rootPre, block: rootBlock, owner: rootOwner, nearestOwner: rootNearestOwner }];
  let current = frames[0]!;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  for (let node = walker.firstChild(); node;) {
    if (bounded) {
      budget -= node instanceof Text ? node.length + 16 : 16;
      if (budget < 0) throw new Error("File is too large for regex Find.");
      if (++visited % 128 === 0) yield null;
    }
    const hidden = node instanceof Element && node.matches(hiddenSelector);
    let isPre = false;
    let isBlock = false;
    if (!hidden) {
      if (node instanceof Element) {
        isPre = node.localName === "pre";
        isBlock = isPre || node.matches(blockSelector);
        if (isBlock || node.matches("br, hr")) previousBlock = null;
      } else if (node instanceof Text && node.length) {
        const { pre, block, owner } = current;
        const offset = offsets.get(owner) ?? 0;
        if (!group || block !== previousBlock) {
          if (group) yield group;
          group = { block: owner, offset, nodes: [], pre: !!pre };
          previousBlock = block;
        }
        group.nodes.push(node);
        offsets.set(owner, offset + node.length);
      }
    }
    // Visit each rejected element once, but skip its subtree.
    let next: Node | null = null;
    if (!hidden) {
      next = walker.firstChild();
      if (next && node instanceof Element) {
        const nearestOwner = node.hasAttribute("data-block-key") ? node : current.nearestOwner;
        const pre = isPre ? node : current.pre;
        const block = pre ?? (isBlock ? node : current.block);
        const owner = isPre || (!current.pre && isBlock) ? nearestOwner : current.owner;
        current = { pre, block, owner, nearestOwner };
        frames.push(current);
      }
    }
    while (!next && walker.currentNode !== root) {
      next = walker.nextSibling();
      if (!next) {
        walker.parentNode();
        if (walker.currentNode !== root) {
          frames.pop();
          current = frames[frames.length - 1]!;
        }
      }
    }
    node = next;
  }
  if (group) yield group;
}

function normalizeGroup({ nodes, pre }: ReadGroup) {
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
  return { text, collapsed };
}

function rangeMapper({ block, offset, nodes }: ReadGroup, collapsed: ReturnType<typeof normalizeGroup>["collapsed"]) {
  let chunk = 0, nodeIndex = 0, beforeNode = 0;
  function point(position: number, end: boolean): { node: Text; offset: number; rawOffset: number } {
    while (collapsed[chunk] && collapsed[chunk]!.end <= position) chunk++;
    const rawOffset = position + (collapsed[chunk - 1]?.removed ?? 0);
    while (nodeIndex < nodes.length - 1 && (end ? beforeNode + nodes[nodeIndex]!.length < rawOffset : beforeNode + nodes[nodeIndex]!.length <= rawOffset)) {
      beforeNode += nodes[nodeIndex++]!.length;
    }
    return { node: nodes[nodeIndex]!, offset: rawOffset - beforeNode, rawOffset };
  }
  return (from: number, length: number): ReadMatch => {
    const start = point(from, false);
    const end = point(from + length, true);
    const range = document.createRange();
    range.setStart(start.node, start.offset);
    range.setEnd(end.node, end.offset);
    return { range, block, offset: offset + start.rawOffset };
  };
}

export function readSearchMatches(root: HTMLElement, query: string, caseSensitive = false): ReadMatch[] {
  if (!query) return [];
  const matches: ReadMatch[] = [];
  const prose = literal(query.replace(whitespace, " "), caseSensitive);
  const code = literal(query, caseSensitive);
  for (const group of readGroups(root)) {
    if (!group) continue;
    const { text, collapsed } = normalizeGroup(group);
    const range = rangeMapper(group, collapsed);
    for (const match of text.matchAll(group.pre ? code : prose)) matches.push(range(match.index, match[0].length));
  }
  return matches;
}

/** Budget DOM preparation, worker matching, and highlight creation together. */
export async function readRegexMatches(root: HTMLElement, query: string, caseSensitive: boolean, signal: AbortSignal): Promise<{ matches: ReadMatch[]; highlights: Highlight }> {
  if (query.length > 512) throw new Error("Use a pattern of 512 characters or fewer.");
  const start = performance.now();
  const deadline = start + 750;
  let sliceEnd = start + 8;
  const timeout = () => new Error("Pattern took too long. Try a simpler pattern.");
  function check() {
    signal.throwIfAborted();
    const now = performance.now();
    if (now >= deadline) throw timeout();
    return now;
  }
  async function yieldTask() {
    await new Promise<void>(resolve => setTimeout(resolve, 0));
    sliceEnd = check() + 8;
  }

  const groups: ReadGroup[] = [];
  const normalized: ReturnType<typeof normalizeGroup>[] = [];
  for (const group of readGroups(root, true)) {
    if (check() >= sliceEnd) await yieldTask();
    if (group) {
      groups.push(group);
      normalized.push(normalizeGroup(group));
    }
  }
  const text = normalized.map(group => group.text);
  check();
  const reply = await new Promise<RegexFindReply>((resolve, reject) => {
    const worker = acquireRegexWorker();
    let settled = false;
    const finish = (terminate: boolean) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      signal.removeEventListener("abort", abort);
      if (terminate) {
        if (worker === regexWorker) killRegexWorker();
        else worker.terminate();
      } else {
        releaseRegexWorker(worker);
      }
    };
    const abort = () => { finish(true); reject(signal.reason); };
    const timer = setTimeout(() => { finish(true); reject(timeout()); }, deadline - performance.now());
    worker.onmessage = (event: MessageEvent<RegexFindReply>) => { finish(false); resolve(event.data); };
    worker.onerror = () => { finish(true); reject(new Error("Regex Find could not run.")); };
    signal.addEventListener("abort", abort, { once: true });
    worker.postMessage({ query, caseSensitive, text } satisfies RegexFindRequest);
  });
  check();
  if ("error" in reply) throw new Error(reply.error);
  sliceEnd = performance.now() + 8;
  const mappers = new Map<number, ReturnType<typeof rangeMapper>>();
  const matches: ReadMatch[] = [];
  const highlights = new Highlight();
  for (const [group, from, length] of reply.matches) {
    if (check() >= sliceEnd) await yieldTask();
    let map = mappers.get(group);
    if (!map) {
      map = rangeMapper(groups[group]!, normalized[group]!.collapsed);
      mappers.set(group, map);
    }
    const match = map(from, length);
    matches.push(match);
    highlights.add(match.range);
  }
  check();
  return { matches, highlights };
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
    const pane = scroller.closest(".document-pane");
    const findbar = (pane ?? document).querySelector<HTMLElement>("#findbar:not([hidden])");
    let safeTop = bounds.top;
    if (findbar) {
      const bar = findbar.getBoundingClientRect();
      if (bar.height > 0 && bar.bottom > safeTop && bar.top < bounds.bottom) safeTop = bar.bottom + 8;
    }
    const visibleHeight = Math.max(1, bounds.bottom - safeTop);
    if (rect.top < safeTop || rect.bottom > bounds.bottom) {
      scroller.scrollTop += rect.top - safeTop - visibleHeight / 2;
    }
  }
}
