import type { RenderedBlock } from "./render-core.js";
import { isRenderedBlock } from "./render-tree.js";

export type BlockUpdate =
  | { kind: "replace" | "append" | "patch"; blocks: RenderedBlock[] }
  /** `complete` is set only when the stream ran to its end, not when it was replaced or released. */
  | { kind: "done"; complete?: boolean };

export function isBlockUpdate(value: unknown): value is BlockUpdate {
  return typeof value === "object" && value !== null && "kind" in value &&
    (value.kind === "done" || (["replace", "append", "patch"].includes(String(value.kind)) &&
      "blocks" in value && Array.isArray(value.blocks) && value.blocks.every(isRenderedBlock)));
}

export function applyBlockUpdate(current: RenderedBlock[], update: BlockUpdate): RenderedBlock[] {
  if (update.kind === "done") return current;
  if (update.kind === "replace") return update.blocks;
  return new BlockAccumulator(current.slice()).apply(update);
}

/** Owns the supplied list. Callers that also publish it must pass a copy. */
export class BlockAccumulator {
  private positions: Map<string, number> | undefined;

  constructor(public blocks: RenderedBlock[]) {}

  apply(update: BlockUpdate): RenderedBlock[] {
    if (update.kind === "replace") {
      this.blocks = update.blocks.slice();
      this.positions = undefined;
    } else if (update.kind === "append") {
      for (const block of update.blocks) {
        this.positions?.set(block.key, this.blocks.length);
        this.blocks.push(block);
      }
    } else if (update.kind === "patch") {
      this.positions ??= new Map(this.blocks.map((block, index) => [block.key, index]));
      for (const block of update.blocks) {
        const index = this.positions.get(block.key);
        if (index !== undefined) this.blocks[index] = block;
      }
    }
    return this.blocks;
  }
}

export const STREAM_PREFIX_THRESHOLD = 256 * 1024;

/** A complete leading ATX heading is independent of later blocks, unless it uses references or HTML. */
export function streamPrefix(text: string, filePath: string | null): string | undefined {
  if (text.length <= STREAM_PREFIX_THRESHOLD || /\.mdx$/i.test(filePath ?? "")) return undefined;
  const sample = text.slice(0, 8192);
  const usesDocumentContext = /\[|</;
  const heading = /^\uFEFF? {0,3}#[ \t]+([^\r\n]+)(?:\r\n|[\r\n])/.exec(sample);
  if (!heading || usesDocumentContext.test(heading[1]!) || !/[^\s#]/.test(heading[1]!)) return undefined;
  // A single-line prose block bounded by blank lines cannot continue a list,
  // fence or table. Allow local inline links whose destination is complete.
  let end = heading[0].length;
  const paragraph = /^[ \t]*(?:\r\n|[\r\n])([\p{L}][^\r\n]*)(?:\r\n|[\r\n])(?=[ \t]*(?:\r\n|[\r\n]))/u;
  for (;;) {
    const next = paragraph.exec(sample.slice(end));
    if (!next || usesDocumentContext.test(next[1]!.replace(/\[[\p{L}\p{N} _-]+\]\(#[\w-]+\)/gu, ""))) return sample.slice(0, end);
    end += next[0].length;
  }
}
