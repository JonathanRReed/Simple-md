import { expect, test } from "bun:test";
import { BlockStreams } from "../src/main/block-stream";
import { applyBlockUpdate, streamPrefix } from "../src/shared/block-update";
import { renderBlocks } from "../src/main/markdown";

test("readable code arrives before highlighting and keyed patches equal a full render", async () => {
  const streams = new BlockStreams();
  const text = '# Plain first\n\n```ts\nconst answer: number = 42\n```';
  const first = await streams.start(text, '/tmp/readable.md');
  expect(first.blocks.map(block => block.html).join('')).not.toContain('class="shiki');
  let blocks = first.blocks;
  let patched = false;
  for (;;) {
    const update = await streams.next(first.stream!);
    if (update.kind === 'done') break;
    patched ||= update.kind === 'patch';
    blocks = applyBlockUpdate(blocks, update);
  }
  expect(patched).toBe(true);
  expect(blocks).toEqual((await renderBlocks(text, '/tmp/readable.md')).blocks);
});

test("a replaced stream cannot return old patches", async () => {
  const streams = new BlockStreams();
  const old = await streams.start('```ts\nconst old = 1\n```', '/tmp/old.md');
  const fresh = await streams.start('# Fresh', '/tmp/new.md');
  expect(await streams.next(old.stream!)).toEqual({ kind: 'done' });
  // Only a stream that ran to its end reports completion.
  expect(await streams.next(fresh.stream!)).toEqual({ kind: 'done', complete: true });
});

test("a huge document sends a prefix and bounded block batches before the final oracle", async () => {
  const streams = new BlockStreams();
  const text = '# Huge\n\n' + Array.from({length: 400}, (_, i) => `Paragraph ${i}. ${'text '.repeat(200)}\n\n`).join('');
  const file = '/tmp/huge.md';
  const first = await streams.start(streamPrefix(text, file)!, file);
  expect(first.blocks.map(block => block.html).join('').length).toBeLessThan(20_000);
  let blocks = first.blocks;
  let appends = 0;
  streams.resume(first.stream!, text);
  for (;;) {
    const update = await streams.next(first.stream!);
    if (update.kind === 'done') break;
    if (update.kind === 'append') {
      appends++;
      expect(update.blocks.map(block => block.html).join('').length).toBeLessThan(70_000);
    }
    blocks = applyBlockUpdate(blocks, update);
  }
  expect(appends).toBeGreaterThan(1);
  expect(blocks).toEqual((await renderBlocks(text, '/tmp/huge.md')).blocks);
});

test("nested fences and MDX child fences receive their final highlight patches", async () => {
  for (const [text, file] of [
    ['# Nested\n\n> ```ts\n> const x = 1\n> ```', '/tmp/nested.md'],
    ['# MDX\n\n<Box>\n\n```ts\nconst x = 1\n```\n\n</Box>', '/tmp/child.mdx'],
  ]) {
    const streams = new BlockStreams();
    const first = await streams.start(text!, file!);
    let blocks = first.blocks;
    for (;;) {
      const update = await streams.next(first.stream!);
      if (update.kind === 'done') break;
      blocks = applyBlockUpdate(blocks, update);
    }
    const oracle = await renderBlocks(text!, file!);
    expect(blocks.map(block => block.html)).toEqual(oracle.blocks.map(block => block.html));
    expect(blocks.map(block => block.html).join('')).toContain('class="shiki');
  }
});

test("stream completion seeds IncrementalBlocks for large files over STREAM_PREFIX_THRESHOLD", async () => {
  let seeded: { text: string; filePath: string | null; count: number } | undefined;
  const streams = new BlockStreams((text, filePath, result) => {
    seeded = { text, filePath, count: result.blocks.length };
  });
  const text = '# Huge seeded\n\n' + Array.from({ length: 400 }, (_, i) => `Paragraph ${i}. ${'text '.repeat(200)}\n\n`).join('') + '```ts\nconst x = 1\n```\n';
  const file = '/tmp/huge-seeded.md';
  const first = await streams.start(streamPrefix(text, file)!, file);
  streams.resume(first.stream!, text);
  let blocks = first.blocks;
  for (;;) {
    const update = await streams.next(first.stream!);
    if (update.kind === 'done') break;
    blocks = applyBlockUpdate(blocks, update);
  }
  expect(seeded).toEqual({ text, filePath: file, count: blocks.length });
});
