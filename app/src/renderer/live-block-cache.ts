import { ByteCache, CacheBudget } from "../shared/byte-cache.js";
import type { RenderedHtml } from "../shared/render-tree.js";

const MAX_BYTES = 4 * 1024 * 1024;
// Preserve the previous entry limit for small widgets as well as bounding large fragments.
const MIN_ENTRY_BYTES = Math.ceil(MAX_BYTES / 200);
export const liveBlockCache = new ByteCache<{ html: RenderedHtml; height: number }>(new CacheBudget(MAX_BYTES));

export function rememberLiveBlock(key: string, html: RenderedHtml, height: number): void {
  const textBytes = 2 * (key.length + html.html.length);
  if (textBytes > MAX_BYTES) { liveBlockCache.delete(key); return; }
  const contentBytes = html.content ? 2 * JSON.stringify(html.content).length : 0;
  liveBlockCache.set(key, { html, height }, Math.max(MIN_ENTRY_BYTES, textBytes + contentBytes));
}
