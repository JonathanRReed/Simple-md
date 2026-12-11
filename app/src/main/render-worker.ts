import { cacheBudget } from "./cache-budget.js";
import type { ProseCounts } from "../shared/prose-count-result.js";
import type { SourceSelection } from "../renderer/source-edit.js";
import type { BlockChanges } from "../shared/change-highlights.js";
import { IncrementalBlocks } from "./incremental-blocks.js";
import { resyncDelta, type BlockDelta } from "../shared/block-delta.js";
import { BlockStreams } from "./block-stream.js";
import type { BlockUpdate } from "../shared/block-update.js";
import { type RenderedHtml } from "../shared/render-tree.js";
import type { MdxResult } from "../shared/render-core.js";
import { perfMark } from "./perf.js";
import path from "node:path";
import { invalidateUrlContext } from "./document-urls.js";
import { parentPort } from "node:worker_threads";
import { cachedMdxRanges, releaseDocument, renderBlocks, renderFragment, type RenderedBlocks } from "./markdown.js";

export type RenderCommand =
  | { kind: "counts"; documentId: number; revision: number; text: string; selection?: SourceSelection; mdx: boolean; selectedText?: string }
  | { kind: "changes"; before: string; text: string; filePath: string | null; baselineKey: string }
  // `generation` names the reply the sender last applied. Without it, `known` lists the blocks it holds.
  | { kind: "blocks"; text: string; filePath: string | null; mdx?: boolean; refreshUrls?: boolean; generation?: number; known?: { key: string; fingerprint?: string }[] }
  | { kind: "follow-blocks"; text: string; mdx: boolean; streamId?: string | number; done?: boolean }
  | { kind: "fragment"; text: string; baseDir: string | undefined }
  | { kind: "mdx-ranges"; text: string }
  | { kind: "stream-start"; text: string; filePath: string | null }
  | { kind: "stream-next"; stream: number; text?: string }
  | { kind: "release"; filePath: string | null }
  | { kind: "warmup" };

export type RenderRequest = RenderCommand & { id: number };

export type RenderResponse =
  | { id: number; kind: "counts"; value: ProseCounts }
  | { id: number; kind: "changes"; value: BlockChanges }
  | { id: number; kind: "blocks"; value: RenderedBlocks }
  | { id: number; kind: "blocks-delta"; value: BlockDelta; generation: number }
  | { id: number; kind: "fragment"; value: RenderedHtml }
  | { id: number; kind: "mdx-ranges"; value: MdxResult }
  | { id: number; kind: "stream-next"; value: BlockUpdate }
  | { id: number; kind: "release" }
  | { id: number; kind: "warmup" }
  | { id: number; kind: "error"; message: string };

let countProse: ReturnType<typeof import("../shared/prose-count.js").createProseCountCache> | undefined;
const port = parentPort;
if (!port) throw new Error("The render worker requires a parent port");

let incremental: { filePath: string | null; mdx: boolean; blocks: IncrementalBlocks; generation?: number } | undefined;
let generations = 0;
const activeFollowKeys = new Set<string>();
const MAX_FOLLOW_STREAMS = 4;
const streams = new BlockStreams((text, filePath, result) => {
  incremental = { filePath, mdx: /\.mdx$/i.test(filePath ?? ""), blocks: new IncrementalBlocks() };
  incremental.blocks.seed(text, result);
});

port.on("message", async (request: RenderRequest) => {
  perfMark("worker-receive", { requestId: request.id });
  try {
    let response: RenderResponse;
    switch (request.kind) {
      case "counts": {
        const prose = await import("../shared/prose-count.js");
        let mdxRanges: import("../shared/mdx-ranges.js").MdxRanges | undefined;
        if (request.mdx) {
          await prose.loadProseMdx();
          mdxRanges = await cachedMdxRanges(request.text);
        }
        countProse ??= prose.createProseCountCache(cacheBudget);
        response = { id: request.id, kind: "counts", value: countProse(request.documentId, request.revision, request.text, request.selection, request.mdx, request.selectedText, mdxRanges) };
        break;
      }
      case "changes": {
        const { calculateBlockChanges } = await import("./block-changes.js");
        response = { id: request.id, kind: "changes", value: await calculateBlockChanges(request.before, request.text, request.filePath, request.baselineKey) };
        break;
      }
      case "stream-start": {
        if (request.filePath) invalidateUrlContext(path.dirname(request.filePath));
        incremental = undefined;
        response = { id: request.id, kind: "blocks", value: await streams.start(request.text, request.filePath) };
        break;
      }
      case "stream-next":
        if (request.text !== undefined) streams.resume(request.stream, request.text);
        response = { id: request.id, kind: "stream-next", value: await streams.next(request.stream) };
        break;
      case "blocks": {
        if (request.refreshUrls && request.filePath) invalidateUrlContext(path.dirname(request.filePath));
        const mdx = request.mdx ?? /\.mdx$/i.test(request.filePath ?? "");
        if (!incremental || incremental.filePath !== request.filePath || incremental.mdx !== mdx) incremental = { filePath: request.filePath, mdx, blocks: new IncrementalBlocks() };
        const { result, delta } = await incremental.blocks.render(request.text, request.filePath, mdx);
        // The delta is against this thread's previous render. It fits a sender that holds exactly
        // that render. Any other sender gets every placement and the blocks it does not list.
        const synced = request.generation !== undefined && request.generation === incremental.generation;
        incremental.generation = ++generations;
        response = { id: request.id, kind: "blocks-delta", generation: incremental.generation, value: synced ? delta : request.known ? resyncDelta(request.known, result) : { ...resyncDelta([], result), reset: true } };
        break;
      }
      case "follow-blocks": {
        // A note rendered between stdin chunks must not change the stream's block keys.
        // Key retention by synthetic stream so ticks reuse retained blocks and dirty-window
        // incremental parsing while keeping filePath=null (no cwd-relative resource access).
        const followKey = request.streamId !== undefined ? `follow:${request.streamId}` : "follow:default";
        activeFollowKeys.delete(followKey);
        activeFollowKeys.add(followKey);
        while (activeFollowKeys.size > MAX_FOLLOW_STREAMS) {
          const evicted = activeFollowKeys.values().next().value!;
          activeFollowKeys.delete(evicted);
          releaseDocument(null, evicted);
        }
        const rendered = await renderBlocks(request.text, null, true, request.mdx, followKey);
        if (request.done) {
          activeFollowKeys.delete(followKey);
          releaseDocument(null, followKey);
        }
        response = { id: request.id, kind: "blocks", value: rendered };
        break;
      }
      case "fragment":
        response = { id: request.id, kind: "fragment", value: await renderFragment(request.text, request.baseDir) };
        break;
      case "mdx-ranges": {
        const ranges = await cachedMdxRanges(request.text);
        response = { id: request.id, kind: "mdx-ranges", value: { ranges: [...ranges], error: ranges.error } };
        break;
      }
      case "release":
        // A closed document must not keep its source, blocks or stream alive in this thread.
        if (incremental?.filePath === request.filePath) incremental = undefined;
        streams.release(request.filePath);
        releaseDocument(request.filePath);
        response = { id: request.id, kind: "release" };
        break;
      case "warmup":
        response = { id: request.id, kind: "warmup" };
        break;
      default: {
        const invalid: never = request;
        throw new Error(`Unknown render request: ${JSON.stringify(invalid)}`);
      }
    }
    perfMark("worker-serialize-start", { requestId: request.id });
    port.postMessage(response);
    perfMark("worker-serialize-end", { requestId: request.id });
  } catch (error) {
    port.postMessage({ id: request.id, kind: "error", message: error instanceof Error ? error.message : String(error) } satisfies RenderResponse);
  }
});
