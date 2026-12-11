import { expect, test } from "bun:test";
import { cacheBudget } from "../src/main/cache-budget";
import { releaseDocument, renderBlocks, renderWork } from "../src/main/markdown";
import { CacheBudget } from "../src/shared/byte-cache";
import { createRenderCore } from "../src/shared/render-core";

// The shape of the render bench document: 6000 sections, 24000 blocks, 6000 fences, about 2 MB.
// Its rendered blocks need more than the whole evictable budget. The wording is its own, so
// no other test file in this process has cached any of its blocks.
function benchDocument(): string {
  const parts: string[] = [];
  for (let i = 0; i < 6000; i++) {
    parts.push(
      `## Work section ${i}\n\nSome *text* with \`code\` and a [link](http://work.example/${i}). ` +
        "lorem ipsum ".repeat(20) +
        `\n\n- work item a\n- work item b\n\n\`\`\`ts\nconst work${i} = ${i}\n\`\`\`\n`,
    );
  }
  return parts.join("\n");
}

const work = async (render: () => Promise<unknown>) => {
  const before = renderWork();
  await render();
  const after = renderWork();
  return { blocksRendered: after.blocksRendered - before.blocksRendered, fencesHighlighted: after.fencesHighlighted - before.fencesHighlighted };
};

test("retained blocks are counted while a document is open and released when it closes", async () => {
  const file = "/tmp/render-work/retained.md";
  const text = Array.from({ length: 200 }, (_, i) => `## Heading ${i}\n\nParagraph ${i} of a retained document.\n`).join("\n");
  const budget = new CacheBudget();
  const core = createRenderCore({ cacheBudget: budget });
  const rendered = await core.renderBlocks(text, file);
  const retained = budget.retainedBytes;
  // Every block is charged twice its UTF-8 bytes plus a fixed entry cost, like evictable entries.
  expect(retained).toBeGreaterThan(2 * rendered.blocks.reduce((sum, block) => sum + block.html.length, 0));
  expect(budget.bytes).toBeLessThanOrEqual(budget.maxBytes);
  await core.renderBlocks(text + "\nOne more paragraph.\n", file);
  expect(budget.retainedBytes).toBeGreaterThan(retained);
  const evictable = budget.bytes;
  core.releaseDocument(file);
  expect(budget.retainedBytes).toBe(0);
  // A closed document moves back to the evictable cache while it fits, so reopening is cheap.
  expect(budget.bytes).toBeGreaterThan(evictable);
  const before = core.work.blocksRendered;
  await core.renderBlocks(text, file);
  expect(core.work.blocksRendered).toBe(before);
  core.releaseDocument(file);
  expect(budget.retainedBytes).toBe(0);
});

test("blocks shared by two open documents stay retained until both close", async () => {
  // The worker's singleton core may already be at its retained-document limit.
  const budget = new CacheBudget();
  const core = createRenderCore({ cacheBudget: budget });
  const text = "# Shared\n\nThe same paragraph in two files.\n";
  const a = "/tmp/render-work/a.md", b = "/tmp/render-work/b.md";
  await core.renderBlocks(text, a);
  const one = budget.retainedBytes;
  expect(one).toBeGreaterThan(0);
  await core.renderBlocks(text, b);
  expect(budget.retainedBytes).toBe(one);
  core.releaseDocument(a);
  expect(budget.retainedBytes).toBe(one);
  const before = core.work.blocksRendered;
  // Change passes to bypass the last-result memo and exercise the block cache.
  await core.renderBlocks(text, b, false);
  expect(core.work.blocksRendered).toBe(before);
  core.releaseDocument(b);
  expect(budget.retainedBytes).toBe(0);
});

test("the highlighted pass renders only the blocks that contain a fence", async () => {
  const file = "/tmp/render-work/passes.md";
  const text = Array.from({ length: 50 }, (_, i) => `## Pass part ${i}\n\nPass paragraph ${i}.\n\n> Pass quote ${i}\n` + (i % 5 ? "" : `\n- pass item\n\n  \`\`\`ts\n  const nested${i} = ${i}\n  \`\`\`\n\n\`\`\`ts\nconst top${i} = ${i}\n\`\`\`\n`)).join("\n");
  const retainedBefore = cacheBudget.retainedBytes;
  const plain = await work(() => renderBlocks(text, file, false));
  expect(plain).toEqual({ blocksRendered: 170, fencesHighlighted: 0 });
  const plainBytes = cacheBudget.retainedBytes - retainedBefore;
  // Ten top-level fences and ten lists that contain one. The other 150 blocks are reused.
  expect(await work(() => renderBlocks(text, file, true))).toEqual({ blocksRendered: 20, fencesHighlighted: 20 });
  expect(await work(() => renderBlocks(text, file, false))).toEqual({ blocksRendered: 0, fencesHighlighted: 0 });
  expect(await work(() => renderBlocks(text, file, true))).toEqual({ blocksRendered: 0, fencesHighlighted: 0 });
  expect((await renderBlocks(text, file, true)).blocks.filter(block => block.html.includes('class="shiki')).length).toBe(20);
  expect((await renderBlocks(text, file, false)).blocks.some(block => block.html.includes('class="shiki'))).toBe(false);
  expect(cacheBudget.retainedBytes - retainedBefore).toBe(plainBytes);
  releaseDocument(file);
});

test("an unchanged render does no block or highlight work and one edit renders one block", async () => {
  const file = "/tmp/render-work/big.md";
  const text = benchDocument();
  const first = await work(() => renderBlocks(text, file));
  // The 6000 identical lists share one cached block.
  expect(first).toEqual({ blocksRendered: 18001, fencesHighlighted: 6000 });
  // Another document in between, so the next render cannot simply return the last result:
  // it parses again and must find every block retained.
  await renderBlocks("# Other\n", "/tmp/render-work/other.md");
  const fingerprints = renderWork().fingerprintsHashed;
  expect(await work(() => renderBlocks(text, file))).toEqual({ blocksRendered: 0, fencesHighlighted: 0 });
  // Fingerprints stay with the cached blocks. They are not hashed again for an unchanged block.
  expect(renderWork().fingerprintsHashed).toBe(fingerprints);
  expect(await work(() => renderBlocks(text.replace("## Work section 3000", "## Work section 3000 edited"), file))).toEqual({ blocksRendered: 1, fencesHighlighted: 0 });
  expect(await work(() => renderBlocks(text, file))).toEqual({ blocksRendered: 0, fencesHighlighted: 0 });
  releaseDocument(file);
  releaseDocument("/tmp/render-work/other.md");
}, 60_000);

test("rendering the same source again returns the last result without parsing", async () => {
  const context = { baseUrl: "file:///tmp/memo/" };
  let parses = 0;
  const core = createRenderCore({ urls: () => ({ ...context }), mark: name => { if (name === "parse-start") parses++; } });
  const text = "# Memo\n\nSame [link](./a.md).\n";
  const first = await core.renderBlocks(text, "/tmp/memo/a.md");
  const again = await core.renderBlocks(text, "/tmp/memo/a.md");
  expect(parses).toBe(1);
  expect(again).toEqual(first);
  // The caller owns the array it receives.
  again.blocks.length = 0;
  expect((await core.renderBlocks(text, "/tmp/memo/a.md")).blocks).toEqual(first.blocks);
  expect(parses).toBe(1);
  // Each of these is a different render and must parse.
  await core.renderBlocks(text, "/tmp/memo/a.md", false);
  await core.renderBlocks(text, "/tmp/memo/b.md");
  await core.renderBlocks(text + "\nMore.\n", "/tmp/memo/b.md");
  expect(parses).toBe(4);
  // Links resolve against the URL context, so a changed context is a different render too.
  const before = await core.renderBlocks(text, "/tmp/memo/a.md");
  context.baseUrl = "file:///tmp/moved/";
  const moved = await core.renderBlocks(text, "/tmp/memo/a.md");
  expect(parses).toBe(6);
  expect(before.blocks[1]!.html).toContain("file:///tmp/memo/a.md");
  expect(moved.blocks[1]!.html).toContain("file:///tmp/moved/a.md");
  await core.renderBlocks(text, "/tmp/memo/a.md");
  expect(parses).toBe(6);
  core.releaseDocument("/tmp/memo/a.md");
  await core.renderBlocks(text, "/tmp/memo/a.md");
  expect(parses).toBe(7);
});

test("a URL context change during rendering does not memoize old image URLs", async () => {
  const context = { baseUrl: "file:///project/notes/", publicUrl: "file:///project/public/" };
  const core = createRenderCore({
    urls: () => ({ ...context }),
    prepareHighlighting: async () => { context.publicUrl = "file:///project/notes/public/"; },
  });
  const file = "/project/notes/note.md";
  const text = "![Logo](/logo.png)";
  const first = await core.renderBlocks(text, file);
  expect(first.blocks[0]?.html).toContain("file:///project/public/logo.png");
  expect((await core.renderBlocks(text, file)).blocks[0]?.html).toContain("file:///project/notes/public/logo.png");
  await core.renderBlocks(text, file);
  expect(core.work.documentsParsed).toBe(2);
});

test("streaming patches upgrade retained documents in-place so highlighted fences stay retained", async () => {
  const budget = new CacheBudget(64 * 1024);
  const core = createRenderCore({
    cacheBudget: budget,
    prepareHighlighting: async () => new Set(["ts"]),
    highlight: (code) => `<pre class="shiki"><code>${code}</code></pre>`,
  });
  const file = "/tmp/render-work/stream-retain.md";
  const text = Array.from({ length: 200 }, (_, i) => `\`\`\`ts\nconst item${i} = ${i}; // ${"x".repeat(400)}\n\`\`\`\n`).join("\n");
  const stream = core.renderStream(text, file);
  for await (const _batch of stream.plain) { /* drain plain */ }
  for await (const _patch of stream.patches([])) { /* drain highlight patches */ }
  const before = core.work.blocksRendered;
  const rendered = await core.renderBlocks(text, file, true);
  expect(core.work.blocksRendered).toBe(before);
  expect(rendered.blocks).toHaveLength(200);
  expect(rendered.blocks.every(b => b.html.includes('class="shiki"'))).toBe(true);
  core.releaseDocument(file);
  expect(budget.retainedBytes).toBe(0);
});

test("dirty-window fast path handles clean edits, line shifts, duplicate keys, and H1 title updates", async () => {
  const budget = new CacheBudget();
  const core = createRenderCore({ cacheBudget: budget });
  const oracle = () => createRenderCore();
  const file = "/tmp/render-work/dirty-window.md";
  const sections = Array.from({ length: 20 }, (_, i) =>
    `## Section ${i}\n\nParagraph ${i} with *emphasis*.\n\n- shared a\n- shared b\n`,
  );
  const initial = "# Main Title\n\n" + sections.join("\n");
  const first = await core.renderBlocks(initial, file);
  expect(first.title).toBe("Main Title");
  const hits0 = core.work.dirtyWindowHits;

  // 1. In-place heading edit (lineDelta === 0) hits dirty window and renders only 1 block.
  const edit1 = initial.replace("## Section 10", "## Section 10 edited");
  const before1 = core.work.blocksRendered;
  const res1 = await core.renderBlocks(edit1, file);
  expect(core.work.dirtyWindowHits).toBe(hits0 + 1);
  expect(core.work.blocksRendered - before1).toBe(1);
  expect(res1).toEqual(await oracle().renderBlocks(edit1, file));

  // 2. Multi-line insertion (lineDelta > 0) shifts tail sourceRange and list itemRanges accurately.
  const edit2 = edit1.replace("Paragraph 5 with *emphasis*.", "Paragraph 5 updated.\n\nInserted paragraph.\n\nAnother one.");
  const res2 = await core.renderBlocks(edit2, file);
  expect(core.work.dirtyWindowHits).toBe(hits0 + 2);
  expect(res2).toEqual(await oracle().renderBlocks(edit2, file));

  // 3. Editing H1 title updates rendered title via dirty window.
  const edit3 = edit2.replace("# Main Title", "# Renamed Title");
  const res3 = await core.renderBlocks(edit3, file);
  expect(core.work.dirtyWindowHits).toBe(hits0 + 3);
  expect(res3.title).toBe("Renamed Title");
  expect(res3).toEqual(await oracle().renderBlocks(edit3, file));

  // 4. Undo back to edit2 reuses cached blocks from blockCache (0 new renders).
  const beforeUndo = core.work.blocksRendered;
  const resUndo = await core.renderBlocks(edit2, file);
  expect(core.work.dirtyWindowHits).toBe(hits0 + 4);
  expect(core.work.blocksRendered).toBe(beforeUndo);
  expect(resUndo).toEqual(res2);

  core.releaseDocument(file);
  expect(budget.retainedBytes).toBe(0);
});

test("dirty-window fast path bails out cleanly on every cross-block hazard and matches a fresh parse", async () => {
  const oracle = () => createRenderCore();
  const baseDoc = Array.from({ length: 12 }, (_, i) =>
    `## Heading ${i}\n\nBody paragraph ${i} with [maybe][ref].\n`,
  ).join("\n");

  const cases: { name: string; initial: string; edited: string; expectBailout?: boolean }[] = [
    {
      name: "introducing link-reference definition",
      initial: baseDoc,
      edited: baseDoc.replace("Body paragraph 6 with [maybe][ref].", "Body paragraph 6.\n\n[ref]: https://resolved.example"),
      expectBailout: true,
    },
    {
      name: "introducing footnote",
      initial: baseDoc,
      edited: baseDoc.replace("Body paragraph 6 with [maybe][ref].", "Body paragraph 6[^1].\n\n[^1]: Footnote body."),
      expectBailout: true,
    },
    {
      name: "modifying frontmatter",
      initial: "---\ntitle: Before\n---\n\n" + baseDoc,
      edited: "---\ntitle: After\n---\n\n" + baseDoc,
      expectBailout: true,
    },
    {
      name: "adding frontmatter to plain document",
      initial: baseDoc,
      edited: "---\ntitle: Added\n---\n\n" + baseDoc,
      expectBailout: true,
    },
    {
      name: "duplicate heading collision",
      initial: baseDoc,
      edited: baseDoc.replace("## Heading 6", "## Heading 2"),
      expectBailout: true,
    },
    {
      name: "heading suffix collision with existing duplicates",
      initial: "## Foo\n\n## Foo 1\n\n" + baseDoc + "\n## Foo\n",
      edited: "## Foo\n\n## Bar\n\n" + baseDoc + "\n## Foo\n",
      expectBailout: true,
    },
    {
      name: "unclosed code fence swallowing tail",
      initial: baseDoc,
      edited: baseDoc.replace("Body paragraph 5 with [maybe][ref].", "```ts\nconst unclosed = 1;"),
      expectBailout: true,
    },
    {
      name: "setext heading underline turning paragraph into heading",
      initial: baseDoc,
      edited: baseDoc.replace("Body paragraph 5 with [maybe][ref].", "Body paragraph 5\n================"),
    },
    {
      name: "raw HTML wrapper",
      initial: baseDoc,
      edited: baseDoc.replace("Body paragraph 5 with [maybe][ref].", "<details>\n<summary>Open</summary>"),
      expectBailout: true,
    },
  ];

  for (const tc of cases) {
    const core = createRenderCore();
    const file = `/tmp/render-work/hazard-${tc.name.replace(/\s+/g, "-")}.md`;
    await core.renderBlocks(tc.initial, file);
    const hitsBefore = core.work.dirtyWindowHits;
    const actual = await core.renderBlocks(tc.edited, file);
    const expected = await oracle().renderBlocks(tc.edited, file);
    expect(actual, tc.name).toEqual(expected);
    if (tc.expectBailout) expect(core.work.dirtyWindowHits, tc.name).toBe(hitsBefore);
    core.releaseDocument(file);
  }
});
