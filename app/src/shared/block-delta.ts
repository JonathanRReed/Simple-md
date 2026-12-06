import type { RenderedBlock, RenderedBlocks } from "./render-core.js";
import { isRenderedBlock } from "./render-tree.js";
import { isMdxResult } from "./mdx-result.js";

type Placement = Pick<RenderedBlock, "key" | "sourceRange" | "itemRanges">;

/**
 * The new block list is the first `head` retained blocks as they are, then `order`, then the
 * last `tail` retained blocks with every source line moved by `shift`. An unchanged render is
 * therefore a few numbers, and one edit names only the blocks around it.
 */
export interface BlockDelta {
  title: string;
  /** How many blocks the receiver must hold. `headKey` and `tailKey` name the blocks at the two seams. */
  base: number;
  head: number;
  headKey?: string;
  order: Placement[];
  tail: number;
  tailKey?: string;
  shift: number;
  changed: RenderedBlock[];
  /** The receiver's blocks are not the ones this delta was made from. It starts from none. */
  reset?: boolean;
  mdx?: RenderedBlocks["mdx"];
}

// The fingerprint hashes the HTML, the content tree and the URL context together.
function sameContent(before: RenderedBlock, block: RenderedBlock): boolean {
  if (before === block) return true;
  if (before.fingerprint !== block.fingerprint) return false;
  if (block.fingerprint !== undefined) return true;
  return before.html === block.html && JSON.stringify(before.urls) === JSON.stringify(block.urls) && JSON.stringify(before.content) === JSON.stringify(block.content);
}

function samePlace(before: Placement, block: Placement, shift: number): boolean {
  if (before.sourceRange[0] + shift !== block.sourceRange[0] || before.sourceRange[1] + shift !== block.sourceRange[1]) return false;
  const a = before.itemRanges, b = block.itemRanges;
  if (a === b) return true;
  if (!a || !b || a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i]![0] + shift !== b[i]![0] || a[i]![1] + shift !== b[i]![1]) return false;
  return true;
}

const placement = ({ key, sourceRange, itemRanges }: RenderedBlock): Placement => ({ key, sourceRange, ...(itemRanges ? { itemRanges } : {}) });

export function blockDelta(previous: RenderedBlock[], result: RenderedBlocks): BlockDelta {
  const next = result.blocks;
  const limit = Math.min(previous.length, next.length);
  const kept = (before: RenderedBlock, block: RenderedBlock, shift: number) => before.key === block.key && sameContent(before, block) && samePlace(before, block, shift);
  let head = 0;
  while (head < limit && kept(previous[head]!, next[head]!, 0)) head++;
  let tail = 0;
  let shift = 0;
  if (head < limit) {
    shift = next.at(-1)!.sourceRange[0] - previous.at(-1)!.sourceRange[0];
    while (tail < limit - head && kept(previous[previous.length - 1 - tail]!, next[next.length - 1 - tail]!, shift)) tail++;
    if (!tail) shift = 0;
  }
  // A block between the two kept runs may have moved there, but only from between them.
  const between = new Map<string, RenderedBlock>();
  for (let i = head; i < previous.length - tail; i++) between.set(previous[i]!.key, previous[i]!);
  const order: Placement[] = [];
  const changed: RenderedBlock[] = [];
  for (let i = head; i < next.length - tail; i++) {
    const block = next[i]!;
    order.push(placement(block));
    const before = between.get(block.key);
    if (!before || !sameContent(before, block)) changed.push(block);
  }
  return {
    title: result.title, base: previous.length,
    head, ...(head ? { headKey: previous[head - 1]!.key } : {}),
    order,
    tail, ...(tail ? { tailKey: previous[previous.length - tail]!.key } : {}),
    shift, changed,
    ...(result.mdx ? { mdx: result.mdx } : {}),
  };
}

/** For a receiver whose blocks came from elsewhere: it keeps the HTML of every block it already has. */
export function resyncDelta(known: { key: string; fingerprint?: string }[], result: RenderedBlocks): BlockDelta {
  const fingerprints = new Map(known.map(block => [block.key, block.fingerprint]));
  return {
    title: result.title, base: known.length, head: 0, tail: 0, shift: 0,
    order: result.blocks.map(placement),
    changed: result.blocks.filter(block => block.fingerprint === undefined || fingerprints.get(block.key) !== block.fingerprint),
    ...(result.mdx ? { mdx: result.mdx } : {}),
  };
}

export function applyBlockDelta(previous: RenderedBlock[], delta: BlockDelta): RenderedBlocks {
  if (delta.reset) previous = [];
  const { head, tail, shift } = delta;
  const tailStart = previous.length - tail;
  if (delta.base !== previous.length || head + tail > previous.length ||
      (head > 0 && previous[head - 1]!.key !== delta.headKey) || (tail > 0 && previous[tailStart]!.key !== delta.tailKey)) {
    throw new Error("Render delta does not match the retained blocks");
  }
  const blocks = previous.slice(0, head);
  if (delta.order.length) {
    const retained = new Map<string, RenderedBlock>();
    for (let i = head; i < tailStart; i++) retained.set(previous[i]!.key, previous[i]!);
    for (const block of delta.changed) retained.set(block.key, block);
    // Keys stay unique across the whole list, not only inside the part that was sent.
    const used = new Set<string>();
    for (let i = 0; i < head; i++) used.add(previous[i]!.key);
    for (let i = tailStart; i < previous.length; i++) used.add(previous[i]!.key);
    for (const place of delta.order) {
      const block = retained.get(place.key);
      if (!block || used.has(place.key)) throw new Error("Missing retained render block");
      used.add(place.key);
      blocks.push(samePlace(block, place, 0) ? block : { ...block, sourceRange: place.sourceRange, itemRanges: place.itemRanges });
    }
  }
  for (let i = tailStart; i < previous.length; i++) {
    const block = previous[i]!;
    if (!shift) { blocks.push(block); continue; }
    if (block.sourceRange[0] + shift < 0) throw new Error("Render delta does not match the retained blocks");
    blocks.push({
      ...block, sourceRange: [block.sourceRange[0] + shift, block.sourceRange[1] + shift],
      ...(block.itemRanges ? { itemRanges: block.itemRanges.map(([start, end]): [number, number] => [start + shift, end + shift]) } : {}),
    });
  }
  return { title: delta.title, blocks, ...(delta.mdx ? { mdx: delta.mdx } : {}) };
}

const isCount = (value: unknown): value is number => typeof value === "number" && Number.isSafeInteger(value) && value >= 0;

export function isBlockDelta(value: unknown): value is BlockDelta {
  if (typeof value !== "object" || value === null || !("title" in value) || typeof value.title !== "string" ||
      !("changed" in value) || !Array.isArray(value.changed) || !value.changed.every(isRenderedBlock) ||
      !("order" in value) || !Array.isArray(value.order) || ("mdx" in value && value.mdx !== undefined && !isMdxResult(value.mdx)) ||
      !("base" in value) || !isCount(value.base) || !("head" in value) || !isCount(value.head) || !("tail" in value) || !isCount(value.tail) ||
      value.head + value.tail > value.base || !("shift" in value) || typeof value.shift !== "number" || !Number.isSafeInteger(value.shift) ||
      (value.head > 0) !== ("headKey" in value && typeof value.headKey === "string") || (value.tail > 0) !== ("tailKey" in value && typeof value.tailKey === "string") ||
      ("reset" in value && value.reset !== undefined && typeof value.reset !== "boolean")) return false;
  const keys = new Set<string>();
  return value.order.every(item => {
    if (typeof item !== "object" || item === null || !("key" in item) || typeof item.key !== "string" || keys.has(item.key) ||
        !("sourceRange" in item) || !Array.isArray(item.sourceRange) || item.sourceRange.length !== 2 ||
        !item.sourceRange.every((line: unknown) => typeof line === "number" && Number.isSafeInteger(line) && line >= 0) || item.sourceRange[0] > item.sourceRange[1]) return false;
    if ("itemRanges" in item && item.itemRanges !== undefined && (!Array.isArray(item.itemRanges) || !item.itemRanges.every((range: unknown) => Array.isArray(range) && range.length === 2 && range.every((line: unknown) => typeof line === "number" && Number.isSafeInteger(line) && line >= 0) && range[0] <= range[1]))) return false;
    keys.add(item.key);
    return true;
  });
}
