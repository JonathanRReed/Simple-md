import type { RenderedBlocks } from "../shared/render-core.js";
import { BlockAccumulator, STREAM_PREFIX_THRESHOLD, streamPrefix, type BlockUpdate } from "../shared/block-update.js";
import { renderBlocks, renderStream } from "./markdown.js";

export class BlockStreams {
  constructor(private readonly onRendered?: (text: string, filePath: string | null, result: RenderedBlocks) => void) {}
  private sequence = 0;
  private active: { id: number; filePath: string | null; updates: AsyncGenerator<BlockUpdate> } | undefined;

  async start(text: string, filePath: string | null): Promise<RenderedBlocks> {
    const id = ++this.sequence;
    const prefix = streamPrefix(text, filePath);
    if (prefix !== undefined) {
      const readable = await renderBlocks(prefix, filePath, false);
      this.active = { id, filePath, updates: this.finish(text, filePath, renderStream(text, filePath), true) };
      return { ...readable, stream: id };
    }

    const work = renderStream(text, filePath);
    const first = await work.plain.next();
    if (first.done) throw new Error("Render stream returned no first batch");
    let readable = first.value;
    if (text.length <= STREAM_PREFIX_THRESHOLD || /\.mdx$/i.test(filePath ?? "")) {
      const blocks = readable.blocks.slice();
      for await (const batch of work.plain) for (const block of batch.blocks) blocks.push(block);
      readable = { ...readable, blocks };
    }
    this.active = { id, filePath, updates: this.finish(text, filePath, work, false, readable) };
    return { ...readable, stream: id };
  }

  /** Drops a stream whose document closed, so its source and blocks can be collected. */
  release(filePath: string | null): void {
    if (this.active?.filePath === filePath) this.active = undefined;
  }

  resume(id: number, text: string): void {
    if (this.active?.id !== id) return;
    const { filePath } = this.active;
    this.active.updates = this.finish(text, filePath, renderStream(text, filePath), true);
  }

  async next(id: number): Promise<BlockUpdate> {
    const active = this.active;
    if (active?.id !== id) return { kind: "done" };
    const result = await active.updates.next();
    if (this.active !== active) return { kind: "done" };
    if (result.done) { this.active = undefined; return { kind: "done", complete: true }; }
    return result.value;
  }

  private async *finish(text: string, filePath: string | null, work: ReturnType<typeof renderStream>, replace: boolean, readable?: RenderedBlocks): AsyncGenerator<BlockUpdate> {
    for await (const batch of work.plain) {
      yield { kind: replace ? "replace" : "append", blocks: batch.blocks };
      replace = false;
    }
    const cached = readable && this.onRendered && text.length <= STREAM_PREFIX_THRESHOLD
      ? new BlockAccumulator(readable.blocks.slice()) : undefined;
    for await (const blocks of work.patches(readable?.mdx ? readable.blocks : [])) {
      const update = { kind: "patch", blocks } as const;
      cached?.apply(update);
      yield update;
    }
    if (cached && readable) this.onRendered?.(text, filePath, { ...readable, blocks: cached.blocks });
  }
}
