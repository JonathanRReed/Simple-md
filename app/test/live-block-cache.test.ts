import { expect, test } from "bun:test";
import { liveBlockCache, rememberLiveBlock } from "../src/renderer/live-block-cache";

test("large Live fragments have a byte budget and an oversized widget cannot evict its neighbors", () => {
  const key = (i: number) => `${i}${"x".repeat(20_000)}`;
  const render = (i: number) => ({ html: `<pre>${i}${"y".repeat(100_000)}</pre>`, urls: {} });
  try {
    for (let i = 0; i < 200; i++) rememberLiveBlock(key(i), render(i), i + 20);
    let retained = 0, beforeBytes = 0, afterBytes = 0;
    for (let i = 0; i < 200; i++) {
      const id = key(i);
      beforeBytes += 2 * (id.length + render(i).html.length);
      const entry = liveBlockCache.get(id);
      if (entry) { retained++; afterBytes += 2 * (id.length + entry.html.html.length); }
    }
    expect(retained).toBe(17);
    expect(afterBytes).toBeLessThanOrEqual(4 * 1024 * 1024);
    expect(liveBlockCache.get(key(199))?.height).toBe(219);
    rememberLiveBlock("oversized", { html: "x".repeat(3 * 1024 * 1024), urls: {} }, 0);
    expect(liveBlockCache.get("oversized")).toBeUndefined();
    expect(liveBlockCache.size).toBe(retained);
    console.log(`Live fragment cache source and HTML bytes: ${beforeBytes} before, ${afterBytes} after`);
  } finally { liveBlockCache.clear(); }
});
