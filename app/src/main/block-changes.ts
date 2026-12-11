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

const GAP_TOKEN_RE = /\p{Script=Han}|\p{Script=Hiragana}|\p{Script=Katakana}|(?:(?![\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}])[\p{L}\p{N}_])+/gu;
const MIN_GAP_SIMILARITY = 0.25;
const MAX_GAP_DP = 64;

function normalizeLineEndings(text: string): string {
  return text.replace(/^\uFEFF/, "").replace(/\r\n|\r/g, "\n");
}

function blockFeatures(text: string): Set<string> {
  const sampled = text.length > 2048 ? text.slice(0, 1024) + " " + text.slice(-1024) : text;
  const lower = sampled.toLowerCase();
  const features = new Set<string>();
  for (const match of lower.matchAll(GAP_TOKEN_RE)) {
    features.add("w:" + match[0]);
    if (features.size >= 256) break;
  }
  if (features.size < 16) {
    const compact = lower.replace(/\s+/g, " ").trim();
    for (let i = 0; i + 3 <= compact.length && features.size < 256; i++) {
      features.add("g:" + compact.slice(i, i + 3));
    }
  }
  return features;
}

function featureSimilarity(a: Set<string>, b: Set<string>): number {
  if (!a.size || !b.size) return 0;
  const [small, large] = a.size <= b.size ? [a, b] : [b, a];
  let shared = 0;
  for (const item of small) if (large.has(item)) shared++;
  return (2 * shared) / (a.size + b.size);
}

function pairGapBlocks(oldSources: readonly string[], curSources: readonly string[]): { old: number; current: number }[] {
  const m = oldSources.length, n = curSources.length;
  if (!m || !n) return [];
  if (m === 1 && n === 1) return [{ old: 0, current: 0 }];
  const oldFeatures = oldSources.map(blockFeatures);
  const curFeatures = curSources.map(blockFeatures);
  if (m <= MAX_GAP_DP && n <= MAX_GAP_DP) {
    const stride = n + 1;
    const dp = new Float64Array((m + 1) * stride);
    const choice = new Uint8Array((m + 1) * stride);
    for (let i = m - 1; i >= 0; i--) {
      for (let j = n - 1; j >= 0; j--) {
        let best = dp[(i + 1) * stride + j]!;
        let pick = 0;
        const skipCur = dp[i * stride + j + 1]!;
        if (skipCur > best) { best = skipCur; pick = 1; }
        const sim = featureSimilarity(oldFeatures[i]!, curFeatures[j]!);
        if (sim >= MIN_GAP_SIMILARITY) {
          const matched = sim + dp[(i + 1) * stride + j + 1]!;
          if (matched > best) { best = matched; pick = 2; }
        }
        dp[i * stride + j] = best;
        choice[i * stride + j] = pick;
      }
    }
    const pairs: { old: number; current: number }[] = [];
    for (let i = 0, j = 0; i < m && j < n;) {
      const pick = choice[i * stride + j]!;
      if (pick === 2) { pairs.push({ old: i++, current: j++ }); }
      else if (pick === 0) i++;
      else j++;
    }
    return pairs;
  }
  const pairs: { old: number; current: number }[] = [];
  for (let i = 0, j = 0; i < m && j < n;) {
    let bestSim = 0, bestI = -1, bestJ = -1;
    const endI = Math.min(m, i + 8), endJ = Math.min(n, j + 8);
    for (let oi = i; oi < endI; oi++) {
      for (let cj = j; cj < endJ; cj++) {
        const sim = featureSimilarity(oldFeatures[oi]!, curFeatures[cj]!);
        if (sim > bestSim) { bestSim = sim; bestI = oi; bestJ = cj; }
      }
    }
    if (bestSim >= MIN_GAP_SIMILARITY) {
      pairs.push({ old: bestI, current: bestJ });
      i = bestI + 1;
      j = bestJ + 1;
    } else {
      i++;
      j++;
    }
  }
  return pairs;
}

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
    for (let j = b; j < anchor.current; j++) result.changed.push(current[j]!.sourceRange);
    if (a < anchor.old && b < anchor.current) {
      const oldSources: string[] = [];
      for (let i = a; i < anchor.old; i++) oldSources.push(source(oldLines, old[i]!));
      const curSources: string[] = [];
      for (let j = b; j < anchor.current; j++) curSources.push(source(lines, current[j]!));
      const pairs = pairGapBlocks(oldSources, curSources);
      let oa = a;
      for (const pair of pairs) {
        const oldIdx = a + pair.old, curIdx = b + pair.current;
        const range = current[curIdx]!.sourceRange;
        if (oa < oldIdx) {
          result.deleted.push(range[0]);
          if (removedBudget >= 32) retainRemoval(range[0], oldLines.slice(old[oa]!.sourceRange[0], old[oldIdx - 1]!.sourceRange[1]).join("\n"), true);
        }
        const previous = oldSources[pair.old]!;
        const text = curSources[pair.current]!;
        const edits = compare(previous, text);
        if (edits) {
          (result.words ??= []).push({ range, edits });
          wordMarks += edits.length;
        } else if (previous !== text) retainRemoval(range[0], previous);
        oa = oldIdx + 1;
      }
      a = oa;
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
    if (before === after || normalizeLineEndings(before) === normalizeLineEndings(after)) return { changed: [], deleted: [] };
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
