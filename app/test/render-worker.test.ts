import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

let dir: string;
let clientUrl: string;
let budgetUrl: string;
beforeAll(async () => {
  dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-worker-test-"));
  const result = await Bun.build({
    entrypoints: ["render-client", "render-worker", "cache-budget", "local-link-client", "local-link-worker"]
      .map(name => path.join(import.meta.dirname, "../src/main", name + ".ts")),
    outdir: dir,
    target: "node",
    format: "esm",
    splitting: true,
    naming: { entry: "[name].mjs", chunk: "chunks/[name]-[hash].mjs" },
  });
  if (!result.success) throw new Error(result.logs.join("\n"));
  clientUrl = pathToFileURL(path.join(dir, "render-client.mjs")).href;
  budgetUrl = pathToFileURL(path.join(dir, "cache-budget.mjs")).href;
});
afterAll(() => fs.rmSync(dir, { recursive: true, force: true }));

async function nodeCheck(code: string, args: string[] = []): Promise<void> {
  const harness = path.join(dir, "check.mjs");
  fs.writeFileSync(harness, `
    import assert from "node:assert/strict";
    import { RenderClient } from ${JSON.stringify(clientUrl)};
    import { checkLinks } from "./local-link-client.mjs";
    ${code}
  `);
  const child = Bun.spawn(["node", ...args, harness], { stdout: "pipe", stderr: "pipe" });
  const [exitCode, stderr] = await Promise.all([child.exited, new Response(child.stderr).text()]);
  expect(stderr).toBe("");
  expect(exitCode).toBe(0);
}

function worker(name: string, code: string): string {
  const file = path.join(dir, name);
  fs.writeFileSync(file, code);
  return pathToFileURL(file).href;
}

describe("persistent Node render worker", () => {
  test("prose counting stays in the worker and returns selection counts", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        await client.warmUp();
        const text = '# Heading\\n\\n' + 'Hello **world**. '.repeat(6500) + '\\n\\n~~~ts\\nnot prose\\n~~~';
        let ticks = 0;
        const timer = setInterval(() => ticks++, 1);
        const counts = await client.proseCounts(1, 1, text, { from: 2, to: 9 }, false);
        clearInterval(timer);
        assert.deepEqual(counts.document, { words: 13001, characters: 84507 });
        assert.deepEqual(counts.selection, { words: 1, characters: 7 });
        assert.ok(ticks > 0, 'parent event loop ran during count parsing');
        assert.match((await client.renderFragment('**After counts**', undefined)).html, /<strong>/);
      } finally { await client.dispose(); }
    `);
  });

  test("local link checks return locations through the link worker", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      const { close } = await import("./local-link-client.mjs");
      try {
        const source = '# Review\\n\\n[here](#review) [missing](#typo)';
        assert.deepEqual(await checkLinks(source, null, false), {
          issues: [{ line: 3, target: '#typo', kind: 'fragment' }], incomplete: false,
        });
        const t0 = performance.now();
        assert.deepEqual(await checkLinks(source, null, false), {
          issues: [{ line: 3, target: '#typo', kind: 'fragment' }], incomplete: false,
        });
        assert.ok(performance.now() - t0 < 500, 'reused link worker should answer quickly');
        assert.match((await client.renderFragment('**After check**', undefined)).html, /<strong>/);
      } finally {
        close();
        await client.dispose();
      }
    `);
  });

  for (const slow of ["stat", "directory walk"]) test(`a slow link check ${slow} cannot stall rendering and has its own deadline`, async () => {
    const target = path.join(fs.realpathSync(dir), "slow.png");
    fs.writeFileSync(target, "");
    const preload = worker("slow-link.mjs", slow === "stat" ? `
      import fs from "node:fs/promises";
      import { syncBuiltinESMExports } from "node:module";
      const stat = fs.stat;
      fs.stat = async (file, ...args) => {
        if (String(file).endsWith("slow.png")) await new Promise(resolve => setTimeout(resolve, 5000));
        return stat(file, ...args);
      };
      syncBuiltinESMExports();
    ` : `
      import fs from "node:fs";
      const readdir = fs.readdirSync;
      fs.readdirSync = (folder, ...args) => {
        if (folder === ${JSON.stringify(path.dirname(target))}) Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 5000);
        return readdir(folder, ...args);
      };
    `);
    await nodeCheck(`
      const client = new RenderClient();
      try {
        await client.warmUp();
        const check = checkLinks('![slow](slow.png)', ${JSON.stringify(path.join(path.dirname(target), "note.md"))}, false);
        const first = await Promise.race([check.then(() => 'check'), client.renderFragment('**Still rendering**', undefined)]);
        assert.notEqual(first, 'check', 'the link check completed before rendering');
        assert.match(first.html, /<strong>Still rendering/);
        assert.deepEqual(await check, { issues: [], incomplete: true });
      } finally { await client.dispose(); }
    `, ["--import", preload]);
  }, 10_000);

  test("stdin MDX mode crosses the worker without a file path", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        const text = '<Widget />\\n\\n![local](./secret.png)';
        const mdx = await client.renderBlocks(text, null, true);
        assert.ok(mdx.mdx.ranges.length > 0);
        assert.ok(mdx.blocks.every(block => !block.urls.baseUrl && !block.html.includes('file:')));
        const markdown = await client.renderBlocks(text, null, false);
        assert.equal(markdown.mdx, undefined);
      } finally { await client.dispose(); }
    `);
  });

  test("a file render does not replace unchanged blocks in an ongoing stdin stream", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        await client.renderFollowBlocks('', false);
        const text = '# Follow this plan\\n\\nFirst step.\\n\\n';
        const before = await client.renderFollowBlocks(text, false);
        await client.renderBlocks('# An open file', '/tmp/open-file.md');
        const after = await client.renderFollowBlocks(text + 'Second step.', false);
        assert.deepEqual(after.blocks.slice(0, before.blocks.length), before.blocks);
      } finally { await client.dispose(); }
    `);
  });

  test("renders full documents and fragments without blocking the parent event loop", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        await client.warmUp();
        let ticks = 0;
        const timer = setInterval(() => ticks++, 1);
        const source = Array.from({length: 1500}, (_, i) => '# Heading ' + i + '\\n\\nText **bold**').join('\\n\\n');
        const out = await client.renderBlocks(source, '/tmp/worker.md');
        clearInterval(timer);
        assert.equal(out.blocks.length, 3000);
        assert.deepEqual(out.blocks[0].sourceRange, [0, 1]);
        assert.deepEqual(out.blocks[1].sourceRange, [2, 3]);
        assert.ok(ticks > 0, 'parent event loop ran while the worker parsed');
        const [duplicate, fragment] = await Promise.all([
          client.renderBlocks('# Same\\n\\n# Same', '/tmp/worker.md'),
          client.renderFragment('~~~ts\\nconst n: number = 1\\n~~~', undefined),
        ]);
        assert.match(duplicate.blocks[1].html, /user-content-same-1/);
        assert.match(fragment.html, /shiki/);
        const reference = (host) => client.renderBlocks('[x][r]\\n\\n[r]: https://' + host, '/tmp/worker.md');
        await reference('before.example');
        assert.match((await reference('after.example')).blocks[0].html, /after.example/);
      } finally { await client.dispose(); }
    `);
  }, 20_000);

  test("streams a readable prefix before the deferred source and final highlights", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        const source = '# First screen\\n\\n' + 'Paragraph **bold**.\\n\\n'.repeat(20000) + '\\n~~~ts\\nconst final = 42;\\n~~~';
        const first = await client.startBlocks(source, '/tmp/stream.md');
        assert.ok(first.blocks.map(b => b.html).join('').length < 20000);
        assert.ok(!first.blocks.some(b => b.html.includes('shiki')));
        let blocks = first.blocks;
        let appends = 0;
        for (;;) {
          const update = await client.nextBlocks(first.stream);
          if (update.kind === 'done') break;
          if (update.kind === 'replace') blocks = update.blocks;
          if (update.kind === 'append') { blocks.push(...update.blocks); appends++; }
          if (update.kind === 'patch') {
            const changed = new Map(update.blocks.map(b => [b.key, b]));
            blocks = blocks.map(b => changed.get(b.key) ?? b);
          }
        }
        assert.ok(appends > 1);
        const full = await client.renderBlocks(source, '/tmp/stream.md');
        assert.deepEqual(blocks.map(b => b.html), full.blocks.map(b => b.html));
        assert.ok(blocks.at(-1).html.includes('shiki'));
      } finally { await client.dispose(); }
    `);
  }, 20_000);

  for (const [name, opening] of [
    ["heading", "# Opening\n\n- First item\n- Second item"],
    ["frontmatter", "\uFEFF---\r\ntitle: Opening\r\n---\r\n\r\nOpening paragraph."],
    ["long-frontmatter", `---\ndescription: ${"x".repeat(10_000)}\n---\n\nOpening paragraph.`],
    ["paragraph", "Opening paragraph."],
    ["list", "- Opening\n- Second item"],
    ["setext", "Opening\n======="],
    ["reference", "# [Opening][destination]"],
  ]) test(`streams a screen of blocks for a large file starting with ${name}`, async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        const screen = Array.from({ length: 18 }, (_, i) => 'Visible paragraph ' + i + '. [Jump](#later)\\n\\n').join('');
        const tail = ('## Later\\n\\n' + 'Long paragraph. '.repeat(80) + '\\n\\n').repeat(250);
        const source = ${JSON.stringify(opening)} + '\\n\\n' + screen + tail + '[destination]: https://example.test\\n';
        const file = '/tmp/opening-${name}.md';
        const first = await client.startBlocks(source, file);
        assert.ok(first.blocks.some(block => block.html.includes('Visible paragraph 17.')), 'initial render should fill the screen');
        assert.ok(first.blocks.at(-1).sourceRange[1] < 80, 'initial render should contain only a prefix');
        const replacement = await client.nextBlocks(first.stream);
        assert.equal(replacement.kind, 'replace');
        const blocks = replacement.blocks;
        for (;;) {
          const update = await client.nextBlocks(first.stream);
          if (update.kind === 'done') { assert.equal(update.complete, true); break; }
          assert.equal(update.kind, 'append');
          blocks.push(...update.blocks);
        }
        assert.deepEqual(blocks, (await client.renderBlocks(source, file)).blocks);
      } finally { await client.dispose(); }
    `);
  }, 20_000);

  test("stream completion resynchronizes deltas after an intervening full render", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        const beta = await client.startBlocks('# Beta\\n\\nRetained beta.', '/tmp/beta.md');
        await client.renderBlocks('# Alpha\\n\\nExport alpha.', '/tmp/alpha.md');
        assert.equal((await client.nextBlocks(beta.stream)).kind, 'done');
        const result = await client.renderBlocks('# Beta\\n\\nRetained beta.', '/tmp/beta.md');
        assert.equal(result.blocks.length, 2);
        assert.match(result.blocks[0].html, /Beta/);
        assert.match(result.blocks[1].html, /Retained beta/);
      } finally { await client.dispose(); }
    `);
  });

  test("closing a document releases what the worker and main retain for it", async () => {
    await nodeCheck(`
      const { cacheBudget } = await import(${JSON.stringify(budgetUrl)});
      const client = new RenderClient();
      try {
        // Without a worker there is nothing to release, and none is started for it.
        await client.release('/tmp/never-opened.md');
        assert.equal(cacheBudget.retainedBytes, 0);
        const source = '# Closing\\n\\n' + 'Paragraph **bold**.\\n\\n'.repeat(400) + '~~~ts\\nconst final = 42;\\n~~~';
        const first = await client.startBlocks(source, '/tmp/closing.md');
        // The stream is abandoned half way, as a tab closed during enrichment does.
        const open = cacheBudget.retainedBytes;
        assert.ok(open > 0);
        const other = await client.renderBlocks('# Other\\n\\nStill open.', '/tmp/other.md');
        const both = cacheBudget.retainedBytes;
        assert.ok(both > open);
        await client.release('/tmp/closing.md');
        assert.equal(cacheBudget.retainedBytes, both - open);
        assert.equal((await client.nextBlocks(first.stream)).kind, 'done');
        // The document that stayed open keeps its delta state. A reopened one starts again.
        assert.deepEqual((await client.renderBlocks('# Other\\n\\nStill open.', '/tmp/other.md')).blocks, other.blocks);
        const reopened = await client.renderBlocks(source, '/tmp/closing.md');
        assert.equal(reopened.blocks.length, 402);
        assert.ok(reopened.blocks.at(-1).html.includes('shiki'));
        await client.release('/tmp/closing.md');
        await client.release('/tmp/other.md');
        assert.equal(cacheBudget.retainedBytes, 0);
      } finally { await client.dispose(); }
    `);
  });

  test("one huge list or table renders as a single block in every path", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        // Each case has more tokens in one block than a worker call can take as spread arguments.
        const cases = [
          ['list', '- a\\n'.repeat(100000), 100000, '<li>a</li>'],
          ['table', '| a | b | c |\\n| - | - | - |\\n' + '| 1 | 2 | 3 |\\n'.repeat(60000), 60002, '<td>1</td>'],
        ];
        for (const [name, source, lines, cell] of cases) {
          const full = await client.renderBlocks(source, '/tmp/giant-' + name + '.md');
          assert.equal(full.blocks.length, 1);
          assert.deepEqual(full.blocks[0].sourceRange, [0, lines]);
          assert.ok(full.blocks[0].html.includes(cell));
          const first = await client.startBlocks(source, '/tmp/giant-' + name + '.md');
          let blocks = first.blocks;
          for (;;) {
            const update = await client.nextBlocks(first.stream);
            if (update.kind === 'done') break;
            if (update.kind === 'replace') blocks = update.blocks;
            else if (update.kind === 'append') blocks = [...blocks, ...update.blocks];
          }
          assert.deepEqual(blocks.map(b => b.html), full.blocks.map(b => b.html));
          await client.release('/tmp/giant-' + name + '.md');
        }
      } finally { await client.dispose(); }
    `);
  }, 60_000);

  test("a stream is continued only by the window, document and revision that opened it", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      const owner = (sender, documentId, revisionId = 0) => ({ sender, documentId, revisionId });
      const drain = async (stream, by) => { const kinds = []; for (;;) { const update = await client.nextBlocks(stream, by); kinds.push(update.kind); if (update.kind === 'done') return { kinds, complete: update.complete }; } };
      try {
        const source = '# Owned\\n\\n~~~ts\\nconst owned: number = 1\\n~~~';
        const completed = [];
        const first = await client.startBlocks(source, '/tmp/owned.md', () => completed.push('first'), () => owner(11, 1));
        // Another window, another document of the same window, and a caller without an owner are refused.
        await assert.rejects(client.nextBlocks(first.stream, owner(12, 1)), /belongs to another document/);
        await assert.rejects(client.nextBlocks(first.stream, owner(11, 2)), /belongs to another document/);
        await assert.rejects(client.nextBlocks(first.stream), /belongs to another document/);
        // Nothing was taken from the stream: its owner still receives the highlighting patch and the end.
        assert.deepEqual(await drain(first.stream, owner(11, 1)), { kinds: ['patch', 'done'], complete: true });
        assert.deepEqual(completed, ['first']);

        // A document too large to send at once: a refused caller does not use up the held-back source.
        const large = '# Large owned\\n\\n' + 'Owned paragraph.\\n\\n'.repeat(20000);
        const second = await client.startBlocks(large, '/tmp/owned-large.md', undefined, () => owner(11, 3, 5));
        assert.ok(second.blocks.length < 1000);
        await assert.rejects(client.nextBlocks(second.stream, owner(12, 3, 5)), /belongs to another document/);
        let blocks = 0;
        for (;;) { const update = await client.nextBlocks(second.stream, owner(11, 3, 5)); if (update.kind === 'done') { assert.equal(update.complete, true); break; } blocks = update.kind === 'replace' ? update.blocks.length : blocks + update.blocks.length; }
        assert.equal(blocks, 20001);

        // The document moved to another revision: the stream ends and stays ended.
        const third = await client.startBlocks(source + ' third', '/tmp/owned-third.md', () => completed.push('third'), () => owner(11, 4, 1));
        assert.deepEqual(await client.nextBlocks(third.stream, owner(11, 4, 2)), { kind: 'done' });
        assert.deepEqual(await client.nextBlocks(third.stream, owner(11, 4, 1)), { kind: 'done' });

        // The document closed or moved to another window.
        const fourth = await client.startBlocks(source + ' fourth', '/tmp/owned-fourth.md', () => completed.push('fourth'), () => owner(11, 5));
        client.releaseStream(6);
        client.releaseStream(5);
        assert.deepEqual(await client.nextBlocks(fourth.stream, owner(11, 5)), { kind: 'done' });
        assert.deepEqual(completed, ['first']);
      } finally { await client.dispose(); }
    `);
  }, 30_000);

  test("the launch render reaches the worker before the caller yields, and only its adopter continues it", async () => {
    const streaming = worker("launch-stream-worker.mjs", `
      import { parentPort } from "node:worker_threads";
      parentPort.on("message", request => {
        if (request.kind === "stream-start") parentPort.postMessage({ id: request.id, kind: "blocks", value: { title: request.text, blocks: [], stream: 1 } });
        else if (request.kind === "stream-next") parentPort.postMessage({ id: request.id, kind: "stream-next", value: { kind: "append", blocks: [] } });
        else process.exit(1);
      });
    `);
    await nodeCheck(`
      import { Worker } from "node:worker_threads";
      const post = Worker.prototype.postMessage;
      const posted = [];
      Worker.prototype.postMessage = function (message, ...rest) { posted.push(message.kind); return post.call(this, message, ...rest); };
      const client = new RenderClient(new URL(${JSON.stringify(streaming)}));
      try {
        // No window exists yet. The request is with the worker when startBlocks returns, before any await.
        const pending = client.startBlocks('Launch', '/tmp/launch.md', undefined, () => undefined);
        assert.deepEqual(posted, ['stream-start']);
        const launch = await pending;
        const window = { sender: 21, documentId: 1, revisionId: 0 };
        await assert.rejects(client.nextBlocks(launch.stream, window), /belongs to another document/);
        assert.equal(client.adoptStream(launch.stream, window), true);
        assert.equal(client.adoptStream(launch.stream, { sender: 22, documentId: 1, revisionId: 0 }), false);
        await assert.rejects(client.nextBlocks(launch.stream, { sender: 22, documentId: 1, revisionId: 0 }), /belongs to another document/);
        assert.equal((await client.nextBlocks(launch.stream, window)).kind, 'append');
        // A prepared stream that no document opened is dropped, and nobody can pick it up later.
        const unused = await client.startBlocks('Unused', '/tmp/unused.md', undefined, () => undefined);
        client.abandonStream(unused.stream);
        assert.equal(client.adoptStream(unused.stream, window), false);
        assert.deepEqual(await client.nextBlocks(unused.stream, window), { kind: 'done' });
      } finally { await client.dispose(); }
    `);
  });

  test("a stream number from before a worker restart does not reach the new worker's stream", async () => {
    const restarting = worker("restarting-stream-worker.mjs", `
      import { parentPort } from "node:worker_threads";
      parentPort.on("message", request => {
        // Every worker calls its first stream 1.
        if (request.kind === "stream-start") parentPort.postMessage({ id: request.id, kind: "blocks", value: { title: request.text, blocks: [], stream: 1 } });
        else if (request.kind === "stream-next") parentPort.postMessage({ id: request.id, kind: "stream-next", value: { kind: "append", blocks: [] } });
        else process.exit(1);
      });
    `);
    await nodeCheck(`
      const client = new RenderClient(new URL(${JSON.stringify(restarting)}));
      try {
        const before = await client.startBlocks('Before', '/tmp/before.md', undefined, () => ({ sender: 11, documentId: 1, revisionId: 0 }));
        assert.equal((await client.nextBlocks(before.stream, { sender: 11, documentId: 1, revisionId: 0 })).kind, 'append');
        await assert.rejects(client.warmUp(), /exited/);
        const after = await client.startBlocks('After', '/tmp/after.md', undefined, () => ({ sender: 12, documentId: 2, revisionId: 0 }));
        assert.notEqual(after.stream, before.stream);
        // The first document still asks with its old number. It gets the end, not the other document's blocks.
        assert.deepEqual(await client.nextBlocks(before.stream, { sender: 11, documentId: 1, revisionId: 0 }), { kind: 'done' });
        assert.equal((await client.nextBlocks(after.stream, { sender: 12, documentId: 2, revisionId: 0 })).kind, 'append');
      } finally { await client.dispose(); }
    `);
  });

  test("a stream reports its final blocks only when it runs to the end", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        const source = '# Cache me\\n\\n~~~ts\\nconst x: number = 1\\n~~~';
        let completed;
        const first = await client.startBlocks(source, '/tmp/complete.md', blocks => { completed = blocks; });
        assert.equal(completed, undefined);
        assert.ok(!first.blocks.some(b => b.html.includes('shiki')));
        for (;;) { const update = await client.nextBlocks(first.stream); if (update.kind === 'done') { assert.equal(update.complete, true); break; } }
        const plain = value => JSON.parse(JSON.stringify(value));
        assert.deepEqual(plain(completed), plain((await client.renderBlocks(source, '/tmp/complete.md')).blocks));
        assert.ok(completed.at(-1).html.includes('shiki'));

        const calls = [];
        const replaced = await client.startBlocks(source + ' replaced', '/tmp/replaced.md', () => calls.push('replaced'));
        const released = await client.startBlocks(source + ' released', '/tmp/released.md', () => calls.push('released'));
        assert.deepEqual(await client.nextBlocks(replaced.stream), { kind: 'done' });
        await client.release('/tmp/released.md');
        assert.deepEqual(await client.nextBlocks(released.stream), { kind: 'done' });
        // A document that streams a prefix first is not offered for caching.
        const huge = await client.startBlocks('# Huge\\n\\n' + 'Paragraph.\\n\\n'.repeat(30000), '/tmp/huge.md', () => calls.push('huge'));
        for (;;) { const update = await client.nextBlocks(huge.stream); if (update.kind === 'done') break; }
        assert.deepEqual(calls, []);
      } finally { await client.dispose(); }
    `);
  }, 20_000);

  test("worker errors reject every outstanding request", async () => {
    const url = worker("crash.mjs", 'throw new Error("fixture worker crash");');
    await nodeCheck(`
      const client = new RenderClient(new URL(${JSON.stringify(url)}));
      const results = await Promise.allSettled([client.warmUp(), client.renderBlocks('# Queued', null)]);
      assert.ok(results.every((r) => r.status === 'rejected' && /fixture worker crash/.test(r.reason.message)));
      await client.dispose();
    `);
  });

  test("invalid worker responses reject requests instead of hanging", async () => {
    const url = worker("invalid.mjs", `
      import { parentPort } from 'node:worker_threads';
      parentPort.on('message', () => parentPort.postMessage(null));
    `);
    await nodeCheck(`
      const client = new RenderClient(new URL(${JSON.stringify(url)}));
      await assert.rejects(client.warmUp(), /invalid response/);
      await client.dispose();
    `);
  });

  test("MDX range requests return parser positions without rendering", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        const source = '# Ranges\\n\\n<Widget value={1} />';
        const result = await client.mdxRanges(source);
        assert.equal(result.error, undefined);
        assert.equal(result.ranges[0].kind, 'jsx-flow');
        assert.equal(source.slice(result.ranges[0].start, result.ranges[0].end), '<Widget value={1} />');
        assert.equal('blocks' in result, false);
        assert.ok((await client.mdxRanges(source + '{')).error);
      } finally { await client.dispose(); }
    `);
  });

  test("20000 expression paragraphs finish within the worker deadline with no lost expressions", async () => {
    await nodeCheck(`
      const client = new RenderClient();
      try {
        const source = Array.from({length:20000}, (_, i) => 'Paragraph ' + i + ' with {value} here.').join('\\n\\n');
        const result = await client.renderBlocks(source, '/tmp/security.mdx');
        assert.equal(result.blocks.length, 20000);
        assert.equal(result.blocks.map(b => b.html).join('').match(/class="mdx-expression"/g).length, 20000);
      } finally { await client.dispose(); }
    `);
  }, 35_000);

  test("clean unexpected exit also rejects requests", async () => {
    const url = worker("exit.mjs", "process.exit(0);");
    await nodeCheck(`
      const client = new RenderClient(new URL(${JSON.stringify(url)}));
      await assert.rejects(client.warmUp(), /exited with code 0/);
      await client.dispose();
    `);
  });

  test("an unresponsive worker times out and disposal rejects future calls", async () => {
    const url = worker("hang.mjs", "setInterval(() => {}, 1000);");
    await nodeCheck(`
      const client = new RenderClient(new URL(${JSON.stringify(url)}), 100);
      await assert.rejects(client.warmUp(), /timed out/);
      await client.dispose();
      await assert.rejects(client.renderBlocks('# Later', null), /disposed/);
    `);
  });

  test("disposal rejects queues immediately and resolves only after the worker exits", async () => {
    const url = worker("dispose.mjs", "setInterval(() => {}, 1000);");
    await nodeCheck(`
      const { Worker } = await import('node:worker_threads');
      const terminate = Worker.prototype.terminate;
      let exits = 0;
      Worker.prototype.terminate = function () {
        this.once('exit', () => exits++);
        return terminate.call(this);
      };
      const client = new RenderClient(new URL(${JSON.stringify(url)}));
      const pending = Promise.allSettled([
        client.warmUp(), client.prefetchBlocks('# Speculative', null), client.renderBlocks('# Queued', null),
      ]);
      const shutdown = client.dispose();
      assert.ok(shutdown instanceof Promise, 'disposal returns a termination promise');
      assert.equal(client.dispose(), shutdown, 'repeated disposal shares completion');
      const results = await pending;
      assert.ok(results.every((result) => result.status === 'rejected' && /disposed/.test(result.reason.message)));
      await shutdown;
      assert.equal(exits, 1, 'disposal resolved after the owned worker exited');
      await assert.rejects(client.warmUp(), /disposed/);
      const unused = new RenderClient();
      await unused.dispose();
      assert.equal(exits, 1, 'disposing an unused client does not create a worker');
    `);
  });

  test("keeps one speculative slot and gives queued user requests priority", async () => {
    const url = worker("ordering.mjs", `
      import { parentPort } from 'node:worker_threads';
      let order = 0;
      parentPort.on('message', (request) => setTimeout(() => parentPort.postMessage({
        id: request.id, kind: 'blocks', value: { title: request.text, blocks: [{ key: String(++order), html: request.text, urls: {}, sourceRange: [0, 1] }] }
      }), 10));
    `);
    await nodeCheck(`
      const client = new RenderClient(new URL(${JSON.stringify(url)}));
      try {
        const active = client.renderBlocks('active', null);
        const stale = client.prefetchBlocks('stale', null);
        const latest = client.prefetchBlocks('latest', null);
        const foreground = client.renderBlocks('foreground', null);
        assert.equal(await stale, null);
        assert.equal((await active).blocks[0].key, '1');
        assert.equal((await foreground).blocks[0].key, '2');
        assert.equal((await latest).blocks[0].key, '3');
        assert.equal(await client.prefetchBlocks('x'.repeat(256 * 1024 + 1), null), null);
      } finally { await client.dispose(); }
    `);
  });
});
