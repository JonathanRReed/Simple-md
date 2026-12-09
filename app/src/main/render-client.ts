import { MAX_LINK_CHECK_CHARS, isLinkCheckResult, type LinkCheckResult } from "../shared/link-check-result.js";
import { isProseCounts, type ProseCounts } from "../shared/prose-count-result.js";
import type { SourceSelection } from "../renderer/source-edit.js";
import { isBlockChanges, type BlockChanges } from "../shared/change-highlights.js";
import { cacheBudget } from "./cache-budget.js";
import { applyBlockDelta, isBlockDelta } from "../shared/block-delta.js";
import { BlockAccumulator, isBlockUpdate, STREAM_PREFIX_THRESHOLD, streamPrefix, type BlockUpdate } from "../shared/block-update.js";
import { isRenderedBlock, isRenderedHtml, type RenderedHtml } from "../shared/render-tree.js";
import { isMdxResult } from "../shared/mdx-result.js";
import type { MdxResult } from "../shared/render-core.js";
import { perfMark } from "./perf.js";
import { StreamOwners, type StreamOwner } from "./stream-owners.js";
import { Worker } from "node:worker_threads";
import type { RenderedBlocks } from "./markdown.js";
import type { RenderCommand, RenderRequest, RenderResponse } from "./render-worker.js";

type Pending = {
  request: RenderRequest;
  resolve: (response: RenderResponse | null) => void;
  reject: (error: Error) => void;
};

const MAX_PREFETCH_BYTES = 256 * 1024;

function isResponse(value: unknown): value is RenderResponse {
  if (typeof value !== "object" || value === null || !("id" in value) ||
      typeof value.id !== "number" || !Number.isSafeInteger(value.id) || !("kind" in value)) return false;
  if (value.kind === "warmup" || value.kind === "release") return true;
  if (value.kind === "error") return "message" in value && typeof value.message === "string";
  if (!("value" in value)) return false;
  if (value.kind === "check-links") return isLinkCheckResult(value.value);
  if (value.kind === "counts") return isProseCounts(value.value);
  if (value.kind === "changes") return isBlockChanges(value.value);
  if (value.kind === "blocks-delta") return isBlockDelta(value.value) && "generation" in value && typeof value.generation === "number" && Number.isSafeInteger(value.generation);
  if (value.kind === "stream-next") return isBlockUpdate(value.value);
  if (value.kind === "mdx-ranges") return isMdxResult(value.value);
  if (value.kind === "fragment") return isRenderedHtml(value.value);
  if (value.kind !== "blocks" || typeof value.value !== "object" || value.value === null) return false;
  const result = value.value;
  return "title" in result && typeof result.title === "string" && "blocks" in result && Array.isArray(result.blocks) &&
    result.blocks.every(isRenderedBlock) && (!("mdx" in result) || result.mdx === undefined || isMdxResult(result.mdx));
}

export class RenderClient {
  private worker: Worker | undefined;
  private deferredSource: { stream: number; text: string } | undefined;
  private completion: { stream: number; accumulator: BlockAccumulator; done: (blocks: RenderedBlocks["blocks"]) => void } | undefined;
  private streamFilePath: string | null | undefined;
  private readonly owners = new StreamOwners();
  private retained = new BlockAccumulator([]);
  private retainedPath: string | null | undefined;
  // Set while the retained blocks are exactly the worker's last reply, so it can send only what changed since.
  private retainedGeneration: number | undefined;
  private sequence = 0;
  private active: Pending | undefined;
  private foreground: Pending[] = [];
  private speculative: Pending | undefined;
  private counts: Pending | undefined;
  private timer: NodeJS.Timeout | undefined;
  private disposed = false;
  private termination: Promise<void> = Promise.resolve();

  constructor(
    private readonly workerUrl = new URL("./render-worker.mjs", import.meta.url),
    private readonly timeoutMs = 30_000,
  ) {}

  async renderBlocks(text: string, filePath: string | null, mdx = /\.mdx$/i.test(filePath ?? ""), refreshUrls = false): Promise<RenderedBlocks> {
    const response = await this.request({ kind: "blocks", text, filePath, mdx, refreshUrls });
    if (response?.kind !== "blocks") throw new Error("Invalid block render response");
    return response.value;
  }

  async renderFollowBlocks(text: string, mdx: boolean): Promise<RenderedBlocks> {
    const response = await this.request({ kind: "follow-blocks", text, mdx });
    if (response?.kind !== "blocks") throw new Error("Invalid follow render response");
    return response.value;
  }

  /**
   * `complete` receives the final highlighted blocks once the stream runs to its end. It is
   * never called for a stream that was replaced or released, or for a document that streams
   * a prefix first: those open faster from the prefix than from a full cached render.
   *
   * `owner` is read when the stream exists. The returned stream number is the owner's own: the
   * worker's number is never handed out, because a restarted worker uses the same numbers again.
   * A stream whose owner is not known yet can be continued by nobody until `adoptStream` names one.
   */
  async startBlocks(text: string, filePath: string | null, complete?: (blocks: RenderedBlocks["blocks"]) => void, owner?: () => StreamOwner | undefined): Promise<RenderedBlocks> {
    const prefix = streamPrefix(text, filePath);
    const response = await this.request({ kind: "stream-start", text: prefix ?? text, filePath });
    if (response?.kind !== "blocks") throw new Error("Invalid stream response");
    this.deferredSource = prefix !== undefined && response.value.stream !== undefined ? { stream: response.value.stream, text } : undefined;
    this.completion = complete && text.length <= STREAM_PREFIX_THRESHOLD && response.value.stream !== undefined ? { stream: response.value.stream, accumulator: this.retained, done: complete } : undefined;
    if (response.value.stream === undefined) { this.owners.reset(); this.forgetEndedStream(); return response.value; }
    this.streamFilePath = filePath;
    return { ...response.value, stream: this.owners.open(response.value.stream, owner?.()) };
  }

  /** Continues a stream for the owner that opened it. Anyone else is refused before the stream is touched. */
  async nextBlocks(token: number, owner?: StreamOwner): Promise<BlockUpdate> {
    const stream = this.owners.claim(token, owner);
    this.forgetEndedStream();
    if (stream === undefined) return { kind: "done" };
    const text = this.deferredSource?.stream === stream ? this.deferredSource.text : undefined;
    if (text !== undefined) this.deferredSource = undefined;
    const response = await this.request({ kind: "stream-next", stream, ...(text !== undefined ? { text } : {}) });
    if (response?.kind !== "stream-next") throw new Error("Invalid stream update");
    const completion = this.completion;
    if (completion?.stream === stream && response.value.kind === "done") {
      this.completion = undefined;
      if (response.value.complete) completion.done(completion.accumulator.blocks);
    }
    if (response.value.kind === "done") {
      this.owners.finish(stream);
      this.forgetEndedStream();
    }
    return response.value;
  }

  /** Binds a stream that was started without an owner. See `StreamOwners.adopt`. */
  adoptStream(token: number, owner: StreamOwner): boolean { return this.owners.adopt(token, owner); }

  /** Ends a stream that was started for a document nobody opened. */
  abandonStream(token: number): void {
    this.owners.abandon(token);
    this.forgetEndedStream();
  }

  /** Ends the stream of a document that closed or moved to another window. */
  releaseStream(documentId: number): void {
    this.owners.release(documentId);
    this.forgetEndedStream();
  }

  // The source held back for a stream and its completion callback go when the stream can no longer be continued.
  private forgetEndedStream(): void {
    const live = this.owners.stream;
    if (live === undefined) this.streamFilePath = undefined;
    if (this.deferredSource && this.deferredSource.stream !== live) this.deferredSource = undefined;
    if (this.completion && this.completion.stream !== live) this.completion = undefined;
  }

  async renderFragment(text: string, baseDir: string | undefined): Promise<RenderedHtml> {
    const response = await this.request({ kind: "fragment", text, baseDir });
    if (response?.kind !== "fragment") throw new Error("Invalid fragment render response");
    return response.value;
  }

  async mdxRanges(text: string): Promise<MdxResult> {
    const response = await this.request({ kind: "mdx-ranges", text });
    if (response?.kind !== "mdx-ranges") throw new Error("Invalid MDX ranges response");
    return response.value;
  }

  async checkLinks(text: string, filePath: string | null, mdx: boolean, logicalPath?: string): Promise<LinkCheckResult> {
    if (text.length > MAX_LINK_CHECK_CHARS) return { issues: [], incomplete: true };
    const response = await this.request({ kind: "check-links", text, filePath, mdx, logicalPath });
    if (response?.kind !== "check-links") throw new Error("Invalid link check response");
    return response.value;
  }

  async proseCounts(documentId: number, revision: number, text: string, selection: SourceSelection | undefined, mdx: boolean, selectedText?: string): Promise<ProseCounts | null> {
    const response = await this.request({ kind: "counts", documentId, revision, text, selection, mdx, selectedText });
    if (response === null) return null;
    if (response.kind !== "counts") throw new Error("Invalid prose count response");
    return response.value;
  }

  async changes(before: string, text: string, filePath: string | null, baselineKey = ""): Promise<BlockChanges> {
    const response = await this.request({ kind: "changes", before, text, filePath, baselineKey });
    if (response?.kind !== "changes") throw new Error("Invalid changes response");
    return response.value;
  }

  async warmUp(): Promise<void> {
    const response = await this.request({ kind: "warmup" });
    if (response?.kind !== "warmup") throw new Error("Invalid worker warmup response");
  }

  /** Releases what main and the worker retain for a closed document. A missing worker has nothing to release. */
  async release(filePath: string | null): Promise<void> {
    if (!this.worker) return;
    const response = await this.request({ kind: "release", filePath });
    if (response?.kind !== "release") throw new Error("Invalid release response");
  }

  async prefetchBlocks(text: string, filePath: string | null): Promise<RenderedBlocks | null> {
    if (Buffer.byteLength(text) > MAX_PREFETCH_BYTES || this.foreground.length) return null;
    const response = await this.request({ kind: "blocks", text, filePath }, true);
    if (response === null) return null;
    if (response.kind !== "blocks") throw new Error("Invalid prefetch response");
    return response.value;
  }

  dispose(): Promise<void> {
    this.disposed = true;
    this.fail(new Error("Renderer disposed"));
    return this.termination;
  }

  private request(request: RenderCommand, speculative = false): Promise<RenderResponse | null> {
    if (this.disposed) return Promise.reject(new Error("Renderer disposed"));
    return new Promise((resolve, reject) => {
      const pending: Pending = { request: { ...request, id: ++this.sequence }, resolve, reject };
      if (request.kind === "counts") {
        this.counts?.resolve(null);
        this.counts = pending;
      } else if (speculative) {
        this.speculative?.resolve(null);
        this.speculative = pending;
      } else {
        this.foreground.push(pending);
      }
      perfMark("worker-queue", { requestId: pending.request.id, command: request.kind });
      this.dispatch();
    });
  }

  private dispatch(): void {
    if (this.active) return;
    // A new open or edit can overtake enrichment between worker batches.
    const interactive = this.foreground.findIndex(item => item.request.kind !== "stream-next");
    const pending = (interactive > 0 ? this.foreground.splice(interactive, 1)[0] : this.foreground.shift()) ?? this.speculative ?? this.counts;
    if (!pending) {
      this.worker?.unref();
      return;
    }
    if (pending === this.counts) this.counts = undefined;
    if (pending === this.speculative) this.speculative = undefined;
    this.active = pending;
    try {
      if (!this.worker) {
        const owner = cacheBudget.claimOwner();
        let worker: Worker;
        try { worker = new Worker(this.workerUrl, { workerData: { cacheBudget: owner.data } }); }
        catch (error) { owner.release(); throw error; }
        worker.once("exit", owner.release);
        this.worker = worker;
        worker.on("message", (response: unknown) => {
          if (worker !== this.worker || !this.active) return;
          if (!isResponse(response) || response.id !== this.active.request.id) {
            this.fail(new Error("Render worker returned an invalid response"));
            return;
          }
          let validResponse: RenderResponse = response;
          if (validResponse.kind === "blocks-delta") {
            try {
              const result = applyBlockDelta(this.retained.blocks, validResponse.value);
              this.retained = new BlockAccumulator(result.blocks);
              this.retainedGeneration = validResponse.generation;
              if (this.active.request.kind === "blocks") this.retainedPath = this.active.request.filePath;
              validResponse = { id: validResponse.id, kind: "blocks", value: result };
            } catch (error) {
              this.fail(error instanceof Error ? error : new Error(String(error)));
              return;
            }
          }
          if (this.active.request.kind === "stream-start" && validResponse.kind === "blocks") {
            this.retained = new BlockAccumulator(validResponse.value.blocks.slice());
            this.retainedPath = this.active.request.filePath;
            this.retainedGeneration = undefined;
          }
          // Requests run in order, so no reply for this document can still be pending here.
          if (this.active.request.kind === "release" && validResponse.kind === "release") {
            if (this.streamFilePath === this.active.request.filePath) {
              this.owners.reset();
              this.forgetEndedStream();
            }
            if (this.retainedPath === this.active.request.filePath) {
              this.retained = new BlockAccumulator([]);
              this.retainedPath = undefined;
              this.retainedGeneration = undefined;
            }
          }
          if (this.active.request.kind === "stream-next" && validResponse.kind === "stream-next" && validResponse.value.kind !== "done") {
            const completion = this.completion?.stream === this.active.request.stream ? this.completion.accumulator : undefined;
            const retained = this.retainedPath === this.streamFilePath && this.retainedGeneration === undefined ? this.retained : undefined;
            retained?.apply(validResponse.value);
            if (completion !== retained) completion?.apply(validResponse.value);
          }
          clearTimeout(this.timer);
          const active = this.active;
          this.active = undefined;
          if (validResponse.kind === "error") active.reject(new Error(validResponse.message));
          else active.resolve(validResponse);
          this.dispatch();
        });
        worker.on("error", (error) => {
          if (worker === this.worker) this.fail(error instanceof Error ? error : new Error(String(error)));
        });
        worker.on("exit", (code) => {
          if (worker === this.worker) this.fail(new Error(`Render worker exited with code ${code}`));
        });
      }
      this.worker.ref();
      this.timer = setTimeout(() => this.fail(new Error("Render worker request timed out")), this.timeoutMs);
      perfMark("worker-dispatch", { requestId: pending.request.id });
      this.worker.postMessage(pending.request.kind !== "blocks" ? pending.request
        : this.retainedGeneration !== undefined ? { ...pending.request, generation: this.retainedGeneration }
        : { ...pending.request, known: this.retained.blocks.map(({ key, fingerprint }) => ({ key, fingerprint })) });
    } catch (error) {
      this.fail(error instanceof Error ? error : new Error(String(error)));
    }
  }

  private fail(error: Error): void {
    clearTimeout(this.timer);
    const worker = this.worker;
    this.worker = undefined;
    this.retained = new BlockAccumulator([]);
    this.retainedPath = undefined;
    this.retainedGeneration = undefined;
    this.deferredSource = undefined;
    this.completion = undefined;
    this.owners.reset();
    this.forgetEndedStream();
    this.active?.reject(error);
    this.active = undefined;
    for (const pending of this.foreground) pending.reject(error);
    this.foreground = [];
    this.counts?.reject(error);
    this.counts = undefined;
    this.speculative?.reject(error);
    this.speculative = undefined;
    if (worker) {
      this.termination = Promise.all([this.termination, worker.terminate()]).then(() => undefined);
      // Request failures may precede shutdown; dispose still observes termination errors.
      void this.termination.catch(() => {});
    }
  }
}

const client = new RenderClient();
export const renderBlocks = (text: string, filePath: string | null, mdx?: boolean, refreshUrls?: boolean) => client.renderBlocks(text, filePath, mdx, refreshUrls);
export const renderFollowBlocks = (text: string, mdx: boolean) => client.renderFollowBlocks(text, mdx);
export const renderFragment = (text: string, baseDir: string | undefined) => client.renderFragment(text, baseDir);
export const disposeRenderer = (): Promise<void> => client.dispose();
export const releaseRender = (filePath: string | null): void => { void client.release(filePath).catch(() => {}); };

export const mdxRanges = (text: string) => client.mdxRanges(text);

export const startBlocks = (text: string, filePath: string | null, owner: () => StreamOwner | undefined, complete?: (blocks: RenderedBlocks["blocks"]) => void) => client.startBlocks(text, filePath, complete, owner);
export const adoptStream = (stream: number, owner: StreamOwner): boolean => client.adoptStream(stream, owner);
export const abandonStream = (stream: number): void => client.abandonStream(stream);
export const nextBlocks = (stream: number, owner: StreamOwner) => client.nextBlocks(stream, owner);
export const releaseStream = (documentId: number): void => client.releaseStream(documentId);

export const blockChanges = (before: string, text: string, filePath: string | null, baselineKey: string) => client.changes(before, text, filePath, baselineKey);

export const checkLinks = (text: string, filePath: string | null, mdx: boolean, logicalPath?: string) => client.checkLinks(text, filePath, mdx, logicalPath);
export const proseCounts = (documentId: number, revision: number, text: string, selection: SourceSelection | undefined, mdx: boolean, selectedText?: string) => client.proseCounts(documentId, revision, text, selection, mdx, selectedText);
