import { afterEach, describe, expect, setDefaultTimeout, test } from "bun:test";
import fs from "node:fs";
import { createHash } from "node:crypto";
import os from "node:os";
import path from "node:path";
import { RenderCache, RENDER_CACHE_VERSION } from "../src/main/render-cache";
import { renderBlocks } from "../src/main/markdown";

// The first render and the queued file writes can take seconds on a busy machine.
setDefaultTimeout(30_000);
const dirs: string[] = [];
const file = () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-cache-test-"));
  dirs.push(dir);
  return path.join(dir, "render-cache");
};
const entryFile = (target: string, document: string) => path.join(target, createHash("sha256").update(document).digest("hex").slice(0, 32) + ".json");
const blocks = [{ key: "one", html: "<p>Current</p>", urls: {}, sourceRange: [0, 1] as [number, number] }];
afterEach(() => { for (const dir of dirs.splice(0)) fs.rmSync(dir, { recursive: true, force: true }); });

describe("disk render cache", () => {
  test("preserves a balanced author wrapper and its source range on disk", async () => {
    const text = '<details>\n\n# Inside\n\n</details>';
    const rendered = await renderBlocks(text, "/note.md");
    expect(rendered.blocks).toHaveLength(1);
    expect(rendered.blocks[0]!.sourceRange).toEqual([0, 5]);
    expect(rendered.blocks[0]!.content?.kind).toBe("author");
    const target = file();
    const cache = new RenderCache(target);
    cache.set("/note.md", 1, text.length, rendered.title, rendered.blocks, text);
    await cache.flush();
    expect(new RenderCache(target).get("/note.md", 1, text.length, text)).toEqual(rendered);
  });

  test("persists valid entries and checks source, mtime and size", async () => {
    const target = file();
    const cache = new RenderCache(target);
    cache.set("/note.md", 1, 3, "Note", blocks, "old");
    await cache.flush();
    const reopened = new RenderCache(target);
    expect(reopened.get("/note.md", 1, 3, "old")).toEqual({ title: "Note", blocks });
    expect(reopened.get("/note.md", 1, 3, "new")).toBeNull();
    expect(reopened.get("/note.md", 2, 3, "old")).toBeNull();
    expect(reopened.get("/note.md", 1, 4, "old")).toBeNull();
  });

  test("ignores legacy, stale, malformed and invalid block entries", () => {
    const sourceHash = createHash("sha256").update("old").digest("hex");
    const valid = { version: RENDER_CACHE_VERSION, path: "/note.md", mtimeMs: 1, size: 3, sourceHash, title: "Note", blocks };
    for (const data of [
      { ...valid, version: RENDER_CACHE_VERSION - 1 },
      { ...valid, path: "/other.md" },
      { ...valid, blocks: [null] },
      { ...valid, sourceHash: "short" },
      { version: 6, entries: { "/note.md": { mtimeMs: 1, size: 3, sourceHash, title: "Old", blocks } } },
      null,
    ]) {
      const target = file();
      fs.mkdirSync(target);
      fs.writeFileSync(entryFile(target, "/note.md"), JSON.stringify(data));
      expect(new RenderCache(target).get("/note.md", 1, 3, "old")).toBeNull();
    }
    const target = file();
    fs.mkdirSync(target);
    fs.writeFileSync(entryFile(target, "/note.md"), "{");
    expect(new RenderCache(target).get("/note.md", 1, 3, "old")).toBeNull();
    fs.writeFileSync(entryFile(target, "/note.md"), JSON.stringify(valid));
    expect(new RenderCache(target).get("/note.md", 1, 3, "old")).toEqual({ title: "Note", blocks });
  });

  test("caps the directory in bytes and refuses an oversized entry", async () => {
    const target = file();
    const cache = new RenderCache(target, 1000);
    cache.set("/first.md", 1, 1, "Small", blocks, "a");
    cache.set("/huge.md", 1, 1, "Huge", [{ key: "huge", html: "界".repeat(1000), urls: {}, sourceRange: [0, 1] }], "b");
    await cache.flush();
    expect(cache.get("/huge.md", 1, 1, "b")).toBeNull();
    expect(cache.get("/first.md", 1, 1, "a")).not.toBeNull();
    for (let i = 0; i < 10; i++) cache.set(`/unicode-${i}.md`, 1, 1, "Unicode", [{ key: "unicode", html: "界".repeat(80), urls: {}, sourceRange: [0, 1] }], "c");
    await cache.flush();
    const files = fs.readdirSync(target);
    expect(files.every(name => name.endsWith(".json"))).toBe(true);
    expect(files.reduce((bytes, name) => bytes + fs.statSync(path.join(target, name)).size, 0)).toBeLessThanOrEqual(1000);
    expect(cache.get("/unicode-9.md", 1, 1, "c")).not.toBeNull();
    expect(cache.get("/unicode-0.md", 1, 1, "c")).toBeNull();
  });

  test("retains the most recently read entries at the entry limit", async () => {
    const target = file();
    const cache = new RenderCache(target);
    for (let i = 0; i < 24; i++) cache.set(`/note-${i}.md`, 1, 1, "Note", blocks, "a");
    await cache.flush();
    expect(cache.get("/note-0.md", 1, 1, "a")).not.toBeNull();
    cache.set("/note-24.md", 1, 1, "Note", blocks, "a");
    await cache.flush();
    expect(cache.get("/note-0.md", 1, 1, "a")).not.toBeNull();
    expect(cache.get("/note-1.md", 1, 1, "a")).toBeNull();
    expect(fs.readdirSync(target)).toHaveLength(24);
  });

  test("a write touches one entry and leaves the others byte for byte", async () => {
    const target = file();
    const cache = new RenderCache(target);
    cache.set("/a.md", 1, 1, "A", blocks, "a");
    cache.set("/b.md", 1, 1, "B", blocks, "b");
    await cache.flush();
    const before = fs.statSync(entryFile(target, "/a.md"));
    cache.set("/b.md", 2, 1, "B again", blocks, "b");
    await cache.flush();
    const after = fs.statSync(entryFile(target, "/a.md"));
    expect([after.ino, after.mtimeMs, after.size]).toEqual([before.ino, before.mtimeMs, before.size]);
    expect(cache.get("/b.md", 2, 1, "b")?.title).toBe("B again");
    expect(cache.get("/b.md", 1, 1, "b")).toBeNull();
  });

  test("a second process finds the entry the first one wrote", async () => {
    const target = file();
    const text = "# Restart\n\n```ts\nconst kept: number = 1\n```\n";
    const run = async (code: string) => {
      const child = Bun.spawn([process.execPath, "-e", `
        import { RenderCache } from ${JSON.stringify(path.join(import.meta.dir, "../src/main/render-cache.ts"))};
        import { renderBlocks } from ${JSON.stringify(path.join(import.meta.dir, "../src/main/markdown.ts"))};
        const cache = new RenderCache(${JSON.stringify(target)});
        const text = ${JSON.stringify(text)};
        ${code}
      `], { stdout: "pipe", stderr: "pipe" });
      const [exitCode, stdout, stderr] = await Promise.all([child.exited, new Response(child.stdout).text(), new Response(child.stderr).text()]);
      expect(stderr).toBe("");
      expect(exitCode).toBe(0);
      return stdout.trim();
    };
    expect(await run(`
      console.log(cache.get("/restart.md", 5, text.length, text) === null ? "miss" : "hit");
      const rendered = await renderBlocks(text, "/restart.md");
      cache.set("/restart.md", 5, text.length, rendered.title, rendered.blocks, text);
      await cache.flush();
    `)).toBe("miss");
    const second = JSON.parse(await run(`console.log(JSON.stringify(cache.get("/restart.md", 5, text.length, text)));`));
    expect(second.title).toBe("Restart");
    expect(second.blocks.at(-1).html).toContain('class="shiki');
    expect(second).toEqual(JSON.parse(JSON.stringify(await renderBlocks(text, "/restart.md"))));
    expect(await run(`console.log(cache.get("/restart.md", 5, text.length, text + " ") === null ? "miss" : "hit");`)).toBe("miss");
  }, 30_000);
});


test("upgrade discards cached lists without item ranges and persists current ranges", async () => {
  const text = "- One\n- Two\n";
  const rendered = await renderBlocks(text, "/list.md");
  const legacyBlocks = rendered.blocks.map(block => { const copy = { ...block }; delete copy.itemRanges; return copy; });
  const target = file();
  fs.mkdirSync(target);
  fs.writeFileSync(entryFile(target, "/list.md"), JSON.stringify({
    ...rendered, blocks: legacyBlocks, version: 5, path: "/list.md", mtimeMs: 1, size: text.length,
    sourceHash: createHash("sha256").update(text).digest("hex"),
  }));
  const cache = new RenderCache(target);
  expect(cache.get("/list.md", 1, text.length, text)).toBeNull();
  cache.set("/list.md", 1, text.length, rendered.title, rendered.blocks, text); await cache.flush();
  expect(new RenderCache(target).get("/list.md", 1, text.length, text)?.blocks[0]?.itemRanges).toEqual([[0, 1], [1, 2]]);
});
