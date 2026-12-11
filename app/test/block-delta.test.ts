import { expect, test } from "bun:test";
import { applyBlockDelta, blockDelta, isBlockDelta, resyncDelta } from "../src/shared/block-delta";
import { IncrementalBlocks } from "../src/main/incremental-blocks";
import { releaseDocument } from "../src/main/markdown";
import type { RenderedBlock } from "../src/shared/render-core";

const block = (key: string, line: number, html = key, items?: [number, number][]): RenderedBlock =>
  ({ key, fingerprint: `f:${html}`, html: `<p>${html}</p>`, urls: {}, sourceRange: [line, line + 1], ...(items ? { itemRanges: items } : {}) });
const list = (...keys: string[]) => keys.map((key, index) => block(key, index * 2));
const result = (blocks: RenderedBlock[]) => ({ title: "T", blocks });
const view = (blocks: RenderedBlock[]) => blocks.map(({ key, fingerprint, html, sourceRange, itemRanges }) => ({ key, fingerprint, html, sourceRange, itemRanges }));

test("an unchanged list is a delta of a few numbers and keeps every block object", () => {
  const previous = list("a", "b", "c", "d");
  const delta = blockDelta(previous, result(previous.map(item => ({ ...item }))));
  expect(delta).toEqual({ title: "T", base: 4, head: 4, headKey: "d", order: [], tail: 0, shift: 0, changed: [] });
  expect(isBlockDelta(delta)).toBe(true);
  const applied = applyBlockDelta(previous, delta).blocks;
  expect(applied).toEqual(previous);
  expect(applied.every((item, index) => item === previous[index])).toBe(true);
});

test("an edit names only the blocks between the kept head and the shifted tail", () => {
  const previous = list("a", "b", "c", "d", "e");
  // "b" changes, a new block follows it, and everything after moves down two lines.
  const next = [previous[0]!, block("b", 2, "b edited"), block("new", 4), ...previous.slice(2).map(item => ({ ...item, sourceRange: [item.sourceRange[0] + 2, item.sourceRange[1] + 2] as [number, number] }))];
  const delta = blockDelta(previous, result(next));
  expect(delta.head).toBe(1);
  expect(delta.tail).toBe(3);
  expect(delta.shift).toBe(2);
  expect(delta.order.map(item => item.key)).toEqual(["b", "new"]);
  expect(delta.changed.map(item => item.html)).toEqual(["<p>b edited</p>", "<p>new</p>"]);
  expect(isBlockDelta(delta)).toBe(true);
  expect(view(applyBlockDelta(previous, delta).blocks)).toEqual(view(next));
});

test("list item ranges move with a shifted tail and a changed range is sent again", () => {
  const previous = [block("a", 0), block("items", 2, "items", [[2, 3]]), block("z", 4)];
  const moved = [block("a", 0), block("x", 2), block("items", 4, "items", [[4, 5]]), block("z", 6)];
  const delta = blockDelta(previous, result(moved));
  expect(delta.tail).toBe(2);
  expect(view(applyBlockDelta(previous, delta).blocks)).toEqual(view(moved));
  // Same HTML and same block range, but the items inside were split differently.
  const resplit = [block("a", 0), block("items", 2, "items", [[2, 2], [2, 3]]), block("z", 4)];
  const second = blockDelta(previous, result(resplit));
  expect(second.order.map(item => item.key)).toEqual(["items"]);
  expect(second.changed).toEqual([]);
  expect(applyBlockDelta(previous, second).blocks[1]!.itemRanges).toEqual([[2, 2], [2, 3]]);
});

test("reordered, removed and emptied lists apply exactly", () => {
  const previous = list("a", "b", "c", "d", "e", "f");
  for (const keys of [["a", "c", "b", "d", "e", "f"], ["a", "f"], ["f", "e", "d", "c", "b", "a"], [], ["a", "b", "c"], ["d", "e", "f"]]) {
    const next = keys.map((key, index) => block(key, index * 2));
    const delta = blockDelta(previous, result(next));
    expect(isBlockDelta(delta)).toBe(true);
    expect(delta.changed).toEqual([]);
    expect(view(applyBlockDelta(previous, delta).blocks)).toEqual(view(next));
  }
});

test("a delta is refused by a receiver that holds other blocks", () => {
  const previous = list("a", "b", "c", "d");
  const next = [previous[0]!, block("b", 2, "edited"), previous[2]!, previous[3]!];
  const delta = blockDelta(previous, result(next));
  expect(() => applyBlockDelta(previous.slice(0, 3), delta)).toThrow("does not match");
  expect(() => applyBlockDelta(list("x", "b", "c", "d"), delta)).toThrow("does not match");
  // The length and the block at each seam are checked, not every retained block.
  expect(() => applyBlockDelta(list("a", "b", "x", "d"), delta)).toThrow("does not match");
  expect(() => applyBlockDelta([], delta)).toThrow("does not match");
  // A block the receiver was never sent cannot be placed, and no key may appear twice.
  expect(() => applyBlockDelta(previous, { ...delta, changed: [], order: [{ key: "unknown", sourceRange: [2, 3] }] })).toThrow("Missing retained");
  expect(() => applyBlockDelta(previous, { ...delta, changed: [block("a", 2)], order: [{ key: "a", sourceRange: [2, 3] }] })).toThrow("Missing retained");
  expect(() => applyBlockDelta(previous, { ...delta, shift: -100 })).toThrow("does not match");
  // A reset delta starts from nothing, whatever the receiver holds.
  const fresh = { ...blockDelta([], result(next)), reset: true };
  expect(view(applyBlockDelta(previous, fresh).blocks)).toEqual(view(next));
});

test("a resync keeps the HTML the receiver already has and sends the rest", () => {
  const held = list("a", "b", "c");
  const next = [block("a", 0), block("b", 2, "edited"), block("d", 4)];
  const delta = resyncDelta(held.map(({ key, fingerprint }) => ({ key, fingerprint })), result(next));
  expect(delta.changed.map(item => item.key)).toEqual(["b", "d"]);
  expect(isBlockDelta(delta)).toBe(true);
  expect(view(applyBlockDelta(held, delta).blocks)).toEqual(view(next));
});

test("malformed deltas are rejected before they are applied", () => {
  const valid = blockDelta(list("a", "b"), result([block("a", 0), block("c", 2)]));
  expect(isBlockDelta(valid)).toBe(true);
  for (const broken of [
    { ...valid, head: -1 }, { ...valid, head: 1.5 }, { ...valid, base: 0 }, { ...valid, tail: 2 }, { ...valid, shift: 0.5 }, { ...valid, shift: "0" },
    { ...valid, headKey: undefined }, { ...valid, tailKey: "x" }, { ...valid, reset: "yes" }, { ...valid, order: [valid.order[0], valid.order[0]] },
    { ...valid, order: [{ key: "c", sourceRange: [3, 2] }] }, { ...valid, order: [{ key: "c", sourceRange: [2, 3], itemRanges: [[3, 2]] }] },
    { ...valid, changed: [{ key: "c" }] }, { ...valid, title: 1 }, null, [],
  ]) expect(isBlockDelta(broken)).toBe(false);
});

test("an unchanged render and a one-line edit send a small reply for a large document", async () => {
  const file = "/tmp/block-delta/large.md";
  const text = Array.from({ length: 2000 }, (_, i) => `## Section ${i}\n\nParagraph ${i} with some text.\n`).join("\n");
  const incremental = new IncrementalBlocks();
  const first = await incremental.render(text, file);
  expect(first.result.blocks).toHaveLength(4000);
  expect(first.delta.order).toHaveLength(4000);
  const full = JSON.stringify(first.delta).length;
  const unchanged = await incremental.render(text, file);
  expect(JSON.stringify(unchanged.delta).length).toBeLessThan(200);
  expect(unchanged.result.blocks.every((item, index) => item === first.result.blocks[index])).toBe(true);
  const edited = await incremental.render(text.replace("Paragraph 1000 ", "Paragraph 1000 edited "), file);
  expect(edited.delta.order).toHaveLength(1);
  expect(edited.delta.changed).toHaveLength(1);
  expect(JSON.stringify(edited.delta).length).toBeLessThan(full / 1000);
  // A line inserted at the top moves every block. Only the new block and one number are sent.
  const inserted = await incremental.render("Intro.\n\n" + text.replace("Paragraph 1000 ", "Paragraph 1000 edited "), file);
  expect(inserted.delta.order).toHaveLength(1);
  expect(inserted.delta.tail).toBe(4000);
  expect(inserted.delta.shift).toBe(2);
  expect(applyBlockDelta(edited.result.blocks, inserted.delta).blocks.map(item => item.sourceRange)).toEqual(inserted.result.blocks.map(item => item.sourceRange));
  // Identity keys are short: a block list of this size used to carry about 85 characters per key.
  expect(inserted.result.blocks[0]!.key.length).toBeLessThan(12);
  releaseDocument(file);
});

test("applying a single-block delta on 24k blocks avoids rebuilding a full-list key set while preserving uniqueness", () => {
  const previous = Array.from({ length: 24_000 }, (_, i) => block(`k${i}`, i * 2));
  const edited = block("k12000", 24_000, "edited");
  const delta: ReturnType<typeof blockDelta> = {
    title: "T",
    base: 24_000,
    head: 12_000,
    headKey: "k11999",
    order: [{ key: "k12000", sourceRange: [24_000, 24_001] }],
    tail: 11_999,
    tailKey: "k12001",
    shift: 0,
    changed: [edited],
  };
  const applied = applyBlockDelta(previous, delta);
  expect(applied.blocks).toHaveLength(24_000);
  expect(applied.blocks[12_000]).toBe(edited);
  expect(applied.blocks[0]).toBe(previous[0]);
  expect(applied.blocks[23_999]).toBe(previous[23_999]);
  // Colliding with either head or tail is still rejected.
  expect(() => applyBlockDelta(previous, { ...delta, changed: [block("k0", 24_000)], order: [{ key: "k0", sourceRange: [24_000, 24_001] }] })).toThrow("Missing retained");
  expect(() => applyBlockDelta(previous, { ...delta, changed: [block("k23999", 24_000)], order: [{ key: "k23999", sourceRange: [24_000, 24_001] }] })).toThrow("Missing retained");
});
