import { documentRenderDirectory } from "../shared/url-resolver.js";
import { urlContext } from "./document-urls.js";
import { isRenderedBlock } from "../shared/render-tree.js";
import { perfMark } from "./perf.js";
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import electron from "electron";
import type { RenderedBlock, RenderedBlocks } from "./markdown.js";

interface CacheEntry extends RenderedBlocks {
  version: number;
  path: string;
  mtimeMs: number;
  size: number;
  sourceHash: string;
}

export const RENDER_CACHE_VERSION = 8;
const MAX_ENTRIES = 24;
const MAX_BYTES = 16 * 1024 * 1024;
const sourceHash = (text: string) => {
  perfMark("hash-start");
  const hash = createHash("sha256").update(text).digest("hex");
  perfMark("hash-end");
  return hash;
};

function isEntry(value: unknown): value is CacheEntry {
  return typeof value === "object" && value !== null &&
    "version" in value && value.version === RENDER_CACHE_VERSION &&
    "path" in value && typeof value.path === "string" &&
    "mtimeMs" in value && typeof value.mtimeMs === "number" && Number.isFinite(value.mtimeMs) &&
    "size" in value && typeof value.size === "number" && Number.isFinite(value.size) && value.size >= 0 &&
    "sourceHash" in value && typeof value.sourceHash === "string" && /^[a-f0-9]{64}$/.test(value.sourceHash) &&
    "title" in value && typeof value.title === "string" &&
    "blocks" in value && Array.isArray(value.blocks) && value.blocks.every(isRenderedBlock);
}

/**
 * One file per document, so an open reads only its own entry and a write never
 * rewrites the others. Nothing is held in memory between calls.
 */
export class RenderCache {
  private writes: Promise<void> = Promise.resolve();
  private sequence = 0;
  // Files used by this process, newest last. Older files are ordered by their modification time.
  private readonly recent = new Map<string, number>();

  constructor(private readonly directory: string, private readonly maxBytes = MAX_BYTES, private readonly maxEntries = MAX_ENTRIES) {}

  private name(filePath: string): string {
    return createHash("sha256").update(filePath).digest("hex").slice(0, 32) + ".json";
  }

  private queue(work: () => Promise<void>): void {
    // Cache loss costs one render and must not prevent opening a document.
    this.writes = this.writes.then(work).catch(() => {});
  }

  get(filePath: string, mtimeMs: number, size: number, text: string): RenderedBlocks | null {
    const name = this.name(filePath);
    let entry: unknown;
    try { entry = JSON.parse(fs.readFileSync(path.join(this.directory, name), "utf8")); }
    catch { return null; }
    if (!isEntry(entry) || entry.path !== filePath || entry.mtimeMs !== mtimeMs || entry.size !== size || entry.sourceHash !== sourceHash(text)) return null;
    if (entry.blocks.length) {
      // The worker's actual resolution context travels with each block, including streamed updates.
      const current = urlContext(documentRenderDirectory(filePath), true, true);
      if (entry.blocks.some(({ urls }) => urls.baseUrl !== current.baseUrl || urls.rootUrl !== current.rootUrl ||
        urls.publicUrl !== current.publicUrl || urls.blockUnbasedResources !== current.blockUnbasedResources)) return null;
    }
    this.recent.set(name, ++this.sequence);
    const now = new Date();
    this.queue(() => fs.promises.utimes(path.join(this.directory, name), now, now));
    return { title: entry.title, blocks: entry.blocks };
  }

  set(filePath: string, mtimeMs: number, size: number, title: string, blocks: RenderedBlock[], text: string): void {
    const entry: CacheEntry = { version: RENDER_CACHE_VERSION, path: filePath, mtimeMs, size, sourceHash: sourceHash(text), title, blocks };
    const json = JSON.stringify(entry);
    const name = this.name(filePath);
    if (Buffer.byteLength(json) > this.maxBytes) {
      this.queue(() => fs.promises.rm(path.join(this.directory, name), { force: true }));
      return;
    }
    const used = ++this.sequence;
    this.queue(async () => {
      await fs.promises.mkdir(this.directory, { recursive: true });
      const temp = path.join(this.directory, `${name}.tmp`);
      await fs.promises.writeFile(temp, json);
      await fs.promises.rename(temp, path.join(this.directory, name));
      this.recent.set(name, used);
      await this.prune();
    });
  }

  private async prune(): Promise<void> {
    const files: { name: string; bytes: number; order: number }[] = [];
    for (const name of await fs.promises.readdir(this.directory)) {
      const file = path.join(this.directory, name);
      if (!name.endsWith(".json")) { if (name.endsWith(".tmp")) await fs.promises.rm(file, { force: true }); continue; }
      const stat = await fs.promises.stat(file).catch(() => null);
      // Files this process has not used sort before every file it has, oldest first.
      if (stat) files.push({ name, bytes: stat.size, order: this.recent.get(name) ?? stat.mtimeMs - Number.MAX_SAFE_INTEGER });
    }
    files.sort((a, b) => b.order - a.order);
    let bytes = 0;
    for (const [index, file] of files.entries()) {
      bytes += file.bytes;
      if (index < this.maxEntries && bytes <= this.maxBytes) continue;
      this.recent.delete(file.name);
      await fs.promises.rm(path.join(this.directory, file.name), { force: true });
    }
  }

  /** Resolves once every queued write has reached the disk. */
  flush(): Promise<void> { return this.writes; }
}

let cache: RenderCache | undefined;
function diskCache(): RenderCache {
  if (cache) return cache;
  const userData = electron.app.getPath("userData");
  // The single-file cache this replaces was rewritten whole on every change.
  void fs.promises.rm(path.join(userData, "render-cache.json"), { force: true }).catch(() => {});
  return cache = new RenderCache(path.join(userData, "render-cache"));
}

export function getCachedRender(filePath: string, mtimeMs: number, size: number, text: string): RenderedBlocks | null {
  return diskCache().get(filePath, mtimeMs, size, text);
}

export function setCachedRender(filePath: string, mtimeMs: number, size: number, title: string, blocks: RenderedBlock[], text: string): void {
  diskCache().set(filePath, mtimeMs, size, title, blocks, text);
}
