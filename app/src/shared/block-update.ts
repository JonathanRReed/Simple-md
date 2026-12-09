import type { RenderedBlock } from "./render-core.js";
import { isRenderedBlock } from "./render-tree.js";
import { frontmatterBounds, isFrontmatterFence } from "./frontmatter-fence.js";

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

/** The full render replaces this preview once it has the document's references and block boundaries. */
export function streamPrefix(text: string, filePath: string | null): string | undefined {
  if (text.length <= STREAM_PREFIX_THRESHOLD || /\.mdx$/i.test(filePath ?? "")) return undefined;
  const limit = 8192;
  let end = limit;
  const sample = text.slice(0, limit);
  if (isFrontmatterFence(sample.split(/[\r\n]/, 1)[0]!.replace(/^\uFEFF/, ""))) {
    // A clipped YAML block would render as prose. Look past the sample only when needed.
    const local = frontmatterBounds(sample);
    if (!local || local.end === limit) {
      const full = frontmatterBounds(text);
      if (full && full.end >= limit) {
        if (full.end > 4 * limit) return "";
        end = full.end + limit;
      }
    }
  }
  return text.slice(0, end).replace(/[\uD800-\uDBFF]$/, "");
}
