import { afterEach, describe, expect, setDefaultTimeout, test } from "bun:test";
import fs from "node:fs";
import { createHash } from "node:crypto";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { RenderCache, RENDER_CACHE_VERSION } from "../src/main/render-cache";
import { urlContext } from "../src/main/document-urls";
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
const blocks = [{ key: "one", html: "<p>Current</p>", urls: urlContext("/docs"), sourceRange: [0, 1] as [number, number] }];
afterEach(() => { for (const dir of dirs.splice(0)) fs.rmSync(dir, { recursive: true, force: true }); });

describe("disk render cache", () => {
  test("preserves a balanced author wrapper and its source range on disk", async () => {
    const text = '<details>\n\n# Inside\n\n</details>';
    const rendered = await renderBlocks(text, "/docs/note.md");
    expect(rendered.blocks).toHaveLength(1);
    expect(rendered.blocks[0]!.sourceRange).toEqual([0, 5]);
    expect(rendered.blocks[0]!.content?.kind).toBe("author");
    const target = file();
    const cache = new RenderCache(target);
    cache.set("/docs/note.md", 1, text.length, rendered.title, rendered.blocks, text);
    await cache.flush();
    expect(new RenderCache(target).get("/docs/note.md", 1, text.length, text)).toEqual(rendered);
  });

  test("rejects a cached image when a nearer public folder appears", async () => {
    const target = file();
    const project = path.dirname(target);
    const folder = path.join(project, "notes");
    fs.mkdirSync(path.join(project, "public"));
    fs.mkdirSync(folder);
    const note = path.join(folder, "note.md");
    const text = "![Logo](/logo.png)";
    const rendered = await renderBlocks(text, note);
    expect(rendered.blocks[0]?.html).toContain("/public/logo.png");
    const cache = new RenderCache(target);
    cache.set(note, 1, text.length, rendered.title, rendered.blocks, text);
    await cache.flush();
    expect(cache.get(note, 1, text.length, text)).not.toBeNull();
    fs.mkdirSync(path.join(folder, "public"));
    expect(new RenderCache(target).get(note, 1, text.length, text)).toBeNull();
  });

  test("reuses the worker's context for a file at the filesystem root", async () => {
    const target = file();
    const root = path.parse(path.resolve("/")).root;
    const name = path.join(root, "root-note.md");
    const text = "![Logo](logo.png)";
    const rendered = await renderBlocks(text, name);
    expect(rendered.blocks[0]?.urls.baseUrl).toBe(new URL(".", pathToFileURL(name)).href);
    expect(rendered.blocks[0]?.html).toContain(`src="${pathToFileURL(path.join(root, "logo.png")).href}"`);
    const cache = new RenderCache(target);
    cache.set(name, 1, text.length, rendered.title, rendered.blocks, text);
    await cache.flush();
    expect(cache.get(name, 1, text.length, text)).toEqual(rendered);
  });

  test("persists valid entries and checks source, mtime and size", async () => {
    const target = file();
    const cache = new RenderCache(target);
    cache.set("/docs/note.md", 1, 3, "Note", blocks, "old");
    await cache.flush();
    const reopened = new RenderCache(target);
    expect(reopened.get("/docs/note.md", 1, 3, "old")).toEqual({ title: "Note", blocks });
    expect(reopened.get("/docs/note.md", 1, 3, "new")).toBeNull();
    expect(reopened.get("/docs/note.md", 2, 3, "old")).toBeNull();
    expect(reopened.get("/docs/note.md", 1, 4, "old")).toBeNull();
  });

  test("ignores legacy, stale, malformed and invalid block entries", () => {
    const sourceHash = createHash("sha256").update("old").digest("hex");
    const valid = { version: RENDER_CACHE_VERSION, path: "/docs/note.md", mtimeMs: 1, size: 3, sourceHash, title: "Note", blocks };
    for (const data of [
      { ...valid, version: RENDER_CACHE_VERSION - 1 },
      { ...valid, path: "/docs/other.md" },
      { ...valid, blocks: [null] },
      { ...valid, sourceHash: "short" },
      { version: 6, entries: { "/docs/note.md": { mtimeMs: 1, size: 3, sourceHash, title: "Old", blocks } } },
      null,
    ]) {
      const target = file();
      fs.mkdirSync(target);
      fs.writeFileSync(entryFile(target, "/docs/note.md"), JSON.stringify(data));
      expect(new RenderCache(target).get("/docs/note.md", 1, 3, "old")).toBeNull();
    }
    const target = file();
    fs.mkdirSync(target);
    fs.writeFileSync(entryFile(target, "/docs/note.md"), "{");
    expect(new RenderCache(target).get("/docs/note.md", 1, 3, "old")).toBeNull();
    fs.writeFileSync(entryFile(target, "/docs/note.md"), JSON.stringify(valid));
    expect(new RenderCache(target).get("/docs/note.md", 1, 3, "old")).toEqual({ title: "Note", blocks });
  });

  test("caps the directory in bytes and refuses an oversized entry", async () => {
    const target = file();
    const cache = new RenderCache(target, 1000);
    cache.set("/docs/first.md", 1, 1, "Small", blocks, "a");
    cache.set("/docs/huge.md", 1, 1, "Huge", [{ key: "huge", html: "界".repeat(1000), urls: urlContext("/docs"), sourceRange: [0, 1] }], "b");
    await cache.flush();
    expect(cache.get("/docs/huge.md", 1, 1, "b")).toBeNull();
    expect(cache.get("/docs/first.md", 1, 1, "a")).not.toBeNull();
    for (let i = 0; i < 10; i++) cache.set(`/docs/unicode-${i}.md`, 1, 1, "Unicode", [{ key: "unicode", html: "界".repeat(80), urls: urlContext("/docs"), sourceRange: [0, 1] }], "c");
    await cache.flush();
    const files = fs.readdirSync(target);
    expect(files.every(name => name.endsWith(".json"))).toBe(true);
    expect(files.reduce((bytes, name) => bytes + fs.statSync(path.join(target, name)).size, 0)).toBeLessThanOrEqual(1000);
    expect(cache.get("/docs/unicode-9.md", 1, 1, "c")).not.toBeNull();
    expect(cache.get("/docs/unicode-0.md", 1, 1, "c")).toBeNull();
  });

  test("a write touches one entry and leaves the others byte for byte", async () => {
    const target = file();
    const cache = new RenderCache(target);
    cache.set("/docs/a.md", 1, 1, "A", blocks, "a");
    cache.set("/docs/b.md", 1, 1, "B", blocks, "b");
    await cache.flush();
    const before = fs.statSync(entryFile(target, "/docs/a.md"));
    cache.set("/docs/b.md", 2, 1, "B again", blocks, "b");
    await cache.flush();
    const after = fs.statSync(entryFile(target, "/docs/a.md"));
    expect([after.ino, after.mtimeMs, after.size]).toEqual([before.ino, before.mtimeMs, before.size]);
    expect(cache.get("/docs/b.md", 2, 1, "b")?.title).toBe("B again");
    expect(cache.get("/docs/b.md", 1, 1, "b")).toBeNull();
  });

  test("a second process finds the entry the first one wrote", async () => {
    const target = file();
    const text = "# Restart\n\n```ts\nconst kept: number = 1\n```\n";
    const run = async (code: string) => {
      const child = Bun.spawn([process.execPath, "-e", `
        import { RenderCache } from ${JSON.stringify(path.join(import.meta.dir, "../src/main/render-cache.ts"))};
        import { urlContext } from "../src/main/document-urls";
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
      console.log(cache.get("/docs/restart.md", 5, text.length, text) === null ? "miss" : "hit");
      const rendered = await renderBlocks(text, "/docs/restart.md");
      cache.set("/docs/restart.md", 5, text.length, rendered.title, rendered.blocks, text);
      await cache.flush();
    `)).toBe("miss");
    const second = JSON.parse(await run(`console.log(JSON.stringify(cache.get("/docs/restart.md", 5, text.length, text)));`));
    expect(second.title).toBe("Restart");
    expect(second.blocks.at(-1).html).toContain('class="shiki');
    expect(second).toEqual(JSON.parse(JSON.stringify(await renderBlocks(text, "/docs/restart.md"))));
    expect(await run(`console.log(cache.get("/docs/restart.md", 5, text.length, text + " ") === null ? "miss" : "hit");`)).toBe("miss");
  }, 30_000);
});


test("upgrade discards cached lists without item ranges and persists current ranges", async () => {
  const text = "- One\n- Two\n";
  const rendered = await renderBlocks(text, "/docs/list.md");
  const legacyBlocks = rendered.blocks.map(block => { const copy = { ...block }; delete copy.itemRanges; return copy; });
  const target = file();
  fs.mkdirSync(target);
  fs.writeFileSync(entryFile(target, "/docs/list.md"), JSON.stringify({
    ...rendered, blocks: legacyBlocks, version: 5, path: "/docs/list.md", mtimeMs: 1, size: text.length,
    sourceHash: createHash("sha256").update(text).digest("hex"),
  }));
  const cache = new RenderCache(target);
  expect(cache.get("/docs/list.md", 1, text.length, text)).toBeNull();
  cache.set("/docs/list.md", 1, text.length, rendered.title, rendered.blocks, text); await cache.flush();
  expect(new RenderCache(target).get("/docs/list.md", 1, text.length, text)?.blocks[0]?.itemRanges).toEqual([[0, 1], [1, 2]]);
});

test("deduplicates shared block urls at top level on disk while returning full RenderedBlock shapes", async () => {
  const target = file();
  const cache = new RenderCache(target);
  const text = Array.from({ length: 20 }, (_, i) => `Paragraph ${i}`).join("\n\n");
  const rendered = await renderBlocks(text, "/docs/dedup.md");
  cache.set("/docs/dedup.md", 1, text.length, rendered.title, rendered.blocks, text);
  await cache.flush();
  const stored = JSON.parse(fs.readFileSync(entryFile(target, "/docs/dedup.md"), "utf8"));
  expect(stored.urls).toEqual(rendered.blocks[0]!.urls);
  expect(stored.blocks.every((b: Record<string, unknown>) => !("urls" in b))).toBe(true);
  const loaded = new RenderCache(target).get("/docs/dedup.md", 1, text.length, text);
  expect(loaded).toEqual(rendered);
});

test("persists and validates MDX metadata on disk while rejecting malformed mdx payloads", async () => {
  const target = file();
  const cache = new RenderCache(target);
  const validMdx = 'import Card from "./Card.astro";\n\n# MDX Cached\n\n<Card title="hi">\n\nHello **world** {1 + 2}\n\n</Card>\n';
  const rendered = await renderBlocks(validMdx, "/docs/post.mdx");
  expect(rendered.mdx?.ranges.length).toBeGreaterThan(0);
  cache.set("/docs/post.mdx", 10, validMdx.length, rendered.title, rendered.blocks, validMdx, rendered.mdx);
  await cache.flush();
  const hit = new RenderCache(target).get("/docs/post.mdx", 10, validMdx.length, validMdx);
  expect(hit).toEqual(rendered);

  // MDX with parse error also round-trips cleanly.
  const brokenMdx = "# Broken\n\n<Widget value={\n";
  const renderedBroken = await renderBlocks(brokenMdx, "/docs/broken.mdx");
  expect(renderedBroken.mdx?.error).toBeDefined();
  cache.set("/docs/broken.mdx", 11, brokenMdx.length, renderedBroken.title, renderedBroken.blocks, brokenMdx, renderedBroken.mdx);
  await cache.flush();
  expect(new RenderCache(target).get("/docs/broken.mdx", 11, brokenMdx.length, brokenMdx)).toEqual(renderedBroken);

  // Malformed mdx field on disk is rejected safely.
  const diskPath = entryFile(target, "/docs/post.mdx");
  const raw = JSON.parse(fs.readFileSync(diskPath, "utf8"));
  raw.mdx = { ranges: [{ kind: "bogus", start: 0, end: 1, startLine: 1, endLine: 1, syntax: [] }] };
  fs.writeFileSync(diskPath, JSON.stringify(raw));
  expect(new RenderCache(target).get("/docs/post.mdx", 10, validMdx.length, validMdx)).toBeNull();
});
