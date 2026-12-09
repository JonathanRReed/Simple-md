import { perfMark } from "./perf.js";
import { hash } from "node:crypto";
import { anchorMatches } from "../shared/anchor-matches.js";
import { ByteCache } from "../shared/byte-cache.js";
import { cacheBudget } from "./cache-budget.js";
import { MAX_CHANGE_BYTES, CHANGE_SIZE_NOTE } from "../shared/change-highlights.js";
import type { BlockChanges } from "../shared/change-highlights.js";
import type { RenderedBlock } from "../shared/render-core.js";
import { renderBlocks } from "./markdown.js";
import { wordChanges } from "./word-changes.js";

perfMark("block-changes-module-loaded");

type SourceBlock = Pick<RenderedBlock, "sourceRange" | "fingerprint">;

export function diffSourceBlocks(before: string, old: SourceBlock[], after: string, current: SourceBlock[]): BlockChanges {
  const oldLines = before.replace(/^\uFEFF/, "").split(/\r\n|[\r\n]/);
  const lines = after.replace(/^\uFEFF/, "").split(/\r\n|[\r\n]/);
  const source = (lines: string[], block: SourceBlock) => lines.slice(...block.sourceRange).join("\n");
  const fingerprints = (lines: string[], blocks: SourceBlock[]) => blocks.map(block =>
    hash("sha256", source(lines, block) + "\0" + (block.fingerprint ?? ""), "hex"));
  const anchors = [...anchorMatches(fingerprints(oldLines, old), fingerprints(lines, current)), { old: old.length, current: current.length }];
  const result: BlockChanges = { changed: [], deleted: [] };
  const budget = { remaining: 512_000 };
  let wordMarks = 0;
  let removedBudget = 32_768;
  const retainRemoval = (line: number, text: string, block?: true) => {
    if (!text.trim() || removedBudget < 32 || (result.removed?.length ?? 0) >= 96) return;
    const limit = Math.min(4096, removedBudget - 1);
    const excerpt = text.length > limit ? text.slice(0, limit).replace(/[\uD800-\uDBFF]$/, "") + "…" : text;
    (result.removed ??= []).push({ line, text: excerpt, ...(block ? { block } : {}) });
    removedBudget -= excerpt.length;
  };
  const compare = (previous: string, text: string) => wordMarks < 512 ? wordChanges(previous, text, budget) : undefined;
  let a = 0, b = 0;
  for (const anchor of anchors) {
    let nextEdits: ReturnType<typeof compare>;
    while (b < anchor.current) {
      const next = current[b]!, range = next.sourceRange;
      result.changed.push(range);
      if (a < anchor.old) {
        const previous = source(oldLines, old[a]!);
        const text = source(lines, next);
        let edits = nextEdits ?? compare(previous, text);
        nextEdits = undefined;
        if (!edits && anchor.current - b > anchor.old - a) {
          nextEdits = compare(previous, source(lines, current[b + 1]!));
          if (nextEdits) { b++; continue; }
        }
        if (!edits && anchor.old - a > anchor.current - b) {
          edits = compare(source(oldLines, old[a + 1]!), text);
          if (edits) {
            result.deleted.push(range[0]);
            retainRemoval(range[0], previous, true);
            a++;
          }
        }
        if (edits) {
          (result.words ??= []).push({ range, edits });
          wordMarks += edits.length;
        } else if (previous !== text) retainRemoval(range[0], previous);
        a++;
      }
      b++;
    }
    if (a < anchor.old) {
      const line = current[anchor.current]?.sourceRange[0] ?? current.at(-1)?.sourceRange[1] ?? 0;
      result.deleted.push(line);
      if (removedBudget >= 32) retainRemoval(line, oldLines.slice(old[a]!.sourceRange[0], old[anchor.old - 1]!.sourceRange[1]).join("\n"), true);
    }
    a = anchor.old + 1;
    b = anchor.current + 1;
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
