import type { RenderedBlock, RenderedBlocks } from "../shared/render-core.js";
import { blockDelta, type BlockDelta } from "../shared/block-delta.js";
import { renderBlocks } from "./markdown.js";

// Identity keys only need to differ from each other and from content keys, which are 64
// characters or longer. One counter serves every document this thread renders.
let sequence = 0;
// A document has far fewer than 2^26 lines, so a range packs into one exact number.
const place = (start: number, end: number) => start * 0x8000000 + end;

function sameItems(a: RenderedBlock["itemRanges"], b: RenderedBlock["itemRanges"]): boolean {
  if (a === b) return true;
  if (!a || !b || a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i]![0] !== b[i]![0] || a[i]![1] !== b[i]![1]) return false;
  return true;
}

export class IncrementalBlocks {
  private previous: { text: string; lines?: string[]; blocks: RenderedBlock[] } | undefined;

  seed(text: string, result: RenderedBlocks): void { this.previous = { text, blocks: result.blocks }; }

  identify(text: string, result: RenderedBlocks): RenderedBlocks {
    const previous = this.previous;
    // The first render keeps its content keys. A document opened from a stream or from the
    // disk cache already shows blocks under those keys, so its first edit moves nothing.
    if (!previous) {
      this.previous = { text, blocks: result.blocks };
      return result;
    }
    const candidates = new Map<number, RenderedBlock[]>();
    let after: string[] | undefined;
    if (previous.text === text) {
      for (const block of previous.blocks) {
        const range = place(block.sourceRange[0], block.sourceRange[1]);
        const list = candidates.get(range);
        if (list) list.push(block);
        else candidates.set(range, [block]);
      }
      after = previous.lines;
    } else {
      const before = previous.lines ?? previous.text.split(/\r\n|[\r\n]/);
      after = text.split(/\r\n|[\r\n]/);
      let prefix = 0;
      while (prefix < before.length && prefix < after.length && before[prefix] === after[prefix]) prefix++;
      let suffix = 0;
      while (suffix < before.length - prefix && suffix < after.length - prefix && before[before.length - suffix - 1] === after[after.length - suffix - 1]) suffix++;
      const shift = after.length - before.length;
      for (const block of previous.blocks) {
        const [start, end] = block.sourceRange;
        const from = end <= prefix || start < before.length - suffix ? start : start + shift;
        const to = end <= prefix ? end : end + shift;
        if (to < from) continue;
        const range = place(from, to);
        const list = candidates.get(range);
        if (list) list.push(block);
        else candidates.set(range, [block]);
      }
    }
    const taken = new Map<number, number>();
    const blocks = result.blocks.map(block => {
      const range = place(block.sourceRange[0], block.sourceRange[1]);
      const index = taken.get(range) ?? 0;
      const old = candidates.get(range)?.[index];
      if (old) taken.set(range, index + 1);
      // The error block keeps its own key. It still uses up the block it replaces.
      if (block.key.startsWith("mdx-error")) return block;
      if (!old) return { ...block, key: `b${++sequence}` };
      // An untouched block stays the same object, so later comparisons are by identity.
      if (old.fingerprint !== undefined && old.fingerprint === block.fingerprint && old.sourceRange[0] === block.sourceRange[0] && old.sourceRange[1] === block.sourceRange[1] && sameItems(old.itemRanges, block.itemRanges)) return old;
      return { ...block, key: old.key };
    });
    this.previous = { text, lines: after, blocks };
    return { ...result, blocks };
  }

  async render(text: string, filePath: string | null, mdx?: boolean): Promise<{ result: RenderedBlocks; delta: BlockDelta }> {
    const old = this.previous?.blocks ?? [];
    const result = this.identify(text, await renderBlocks(text, filePath, true, mdx));
    return { result, delta: blockDelta(old, result) };
  }
}
