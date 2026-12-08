import { perfMark } from "./perf.js";
import { hash } from "node:crypto";
import { anchorMatches } from "../shared/anchor-matches.js";
import { ByteCache } from "../shared/byte-cache.js";
import { cacheBudget } from "./cache-budget.js";
import { MAX_CHANGE_BYTES, CHANGE_SIZE_NOTE } from "../shared/change-highlights.js";
import type { BlockChanges } from "../shared/change-highlights.js";
import type { RenderedBlock } from "../shared/render-core.js";
import { renderBlocks } from "./markdown.js";

perfMark("block-changes-module-loaded");

type SourceBlock = Pick<RenderedBlock, "sourceRange" | "fingerprint">;

function fingerprints(text: string, blocks: SourceBlock[]): string[] {
  const lines = text.replace(/^\uFEFF/, "").split(/\r\n|[\r\n]/);
  return blocks.map(block => hash("sha256", lines.slice(...block.sourceRange).join("\n") + "\0" + (block.fingerprint ?? ""), "hex"));
}

export function diffSourceBlocks(before: string, old: SourceBlock[], after: string, current: SourceBlock[]): BlockChanges {
  const anchors = [...anchorMatches(fingerprints(before, old), fingerprints(after, current)), { old: old.length, current: current.length }];
  const result: BlockChanges = { changed: [], deleted: [] };
  let previousOld = -1, previousCurrent = -1;
  for (const anchor of anchors) {
    const removed = anchor.old - previousOld - 1;
    const added = anchor.current - previousCurrent - 1;
    for (let i = previousCurrent + 1; i < anchor.current; i++) result.changed.push(current[i]!.sourceRange);
    if (removed > added) result.deleted.push(current[anchor.current]?.sourceRange[0] ?? current.at(-1)?.sourceRange[1] ?? 0);
    previousOld = anchor.old;
    previousCurrent = anchor.current;
  }
  return result;
}

function listFingerprints(text: string, blocks: RenderedBlock[]): Map<string, string | undefined> {
  const lines = text.replace(/^\uFEFF/, "").split(/\r\n|[\r\n]/);
  return new Map(blocks.filter(block => block.itemRanges?.length).map(block => [lines.slice(...block.sourceRange).join("\n"), block.fingerprint]));
}
function changeBlocks(blocks: RenderedBlock[], text: string, previous?: Map<string, string | undefined>): SourceBlock[] {
  const lines = text.replace(/^\uFEFF/, "").split(/\r\n|[\r\n]/);
  return blocks.flatMap(block => {
    if (!block.itemRanges?.length) return [{ sourceRange: block.sourceRange, fingerprint: block.fingerprint }];
    const source = lines.slice(...block.sourceRange).join("\n");
    // Reference definitions can change rendered links without changing any list source.
    const fingerprint = previous?.has(source) && previous.get(source) !== block.fingerprint ? block.fingerprint : undefined;
    return Array.from({ length: block.sourceRange[1] - block.sourceRange[0] }, (_, index) => ({ sourceRange: [block.sourceRange[0] + index, block.sourceRange[0] + index + 1] satisfies [number, number], fingerprint: lines[block.sourceRange[0] + index]?.trim() ? fingerprint : undefined }));
  });
}

// The worker's own core and the same mode as a preview render. The current text has usually just
// been rendered, so its side of the comparison is the last result and costs nothing.
export class BlockChangeCalculator {
  private readonly baselines = new ByteCache<{ text: string; blocks: SourceBlock[]; lists: Map<string, string | undefined> }>(cacheBudget);
  constructor(private readonly render = renderBlocks) {}
  async calculate(before: string, after: string, filePath: string | null, baselineKey = ""): Promise<BlockChanges> {
    if (Buffer.byteLength(before) > MAX_CHANGE_BYTES || Buffer.byteLength(after) > MAX_CHANGE_BYTES) return { changed: [], deleted: [], note: CHANGE_SIZE_NOTE };
    if (before === after) return { changed: [], deleted: [] };
    const key = `${baselineKey}\0${filePath}`;
    let old = baselineKey ? this.baselines.get(key) : undefined;
    if (!old || old.text !== before) {
      const rendered = await this.render(before, filePath);
      old = { text: before, blocks: changeBlocks(rendered.blocks, before), lists: listFingerprints(before, rendered.blocks) };
      if (baselineKey) this.baselines.set(key, old, 2 * Buffer.byteLength(before) + 2 * Buffer.byteLength(JSON.stringify([old.blocks, [...old.lists]])));
    }
    const current = await this.render(after, filePath);
    return diffSourceBlocks(before, old.blocks, after, changeBlocks(current.blocks, after, old.lists));
  }
}
const calculator = new BlockChangeCalculator();
export const calculateBlockChanges = (before: string, after: string, filePath: string | null, baselineKey = "") => calculator.calculate(before, after, filePath, baselineKey);
