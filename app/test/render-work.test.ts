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
