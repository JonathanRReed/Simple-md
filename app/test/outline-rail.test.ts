import { expect, test } from "bun:test";
import { deriveOutline, outlineIndex, outlineProgress, outlineScroll, outlineViewport, OUTLINE_LIMIT, type OutlineItem } from "../src/renderer/outline-model";

const heading = (level: number, index: number): OutlineItem<number> => ({ key: String(index), level, text: `Heading ${index}`, target: index });

test("outline filters levels, preserves duplicate identities and samples the complete document", () => {
  const headings = Array.from({ length: 5000 }, (_, i) => heading(i % 6 + 1, i));
  const items = deriveOutline(headings, []);
  expect(items).toHaveLength(OUTLINE_LIMIT);
  expect(items.every(item => item.level <= 3)).toBe(true);
  expect(items[0]).toEqual(headings[0]);
  expect(items.at(-1)).toEqual(headings[4999]);
  expect(new Set(items.map(item => item.key)).size).toBe(items.length);
  expect(deriveOutline(headings.slice(0, 6), [], 6)).toHaveLength(6);
  expect(deriveOutline([heading(4, 0)], [])).toEqual([heading(4, 0)]);
});

test("outline falls back to the shallowest heading level present when all headings exceed maxLevel", () => {
  const deep = [heading(4, 0), heading(5, 1), heading(4, 2), heading(6, 3)];
  expect(deriveOutline(deep, [], 3)).toEqual([heading(4, 0), heading(4, 2)]);
  expect(deriveOutline([heading(5, 0), heading(6, 1)], [], 2)).toEqual([heading(5, 0)]);
});

test("heading-free documents sample block identities, while empty documents have no rail", () => {
  const blocks = Array.from({ length: 1000 }, (_, i) => ({ ...heading(0, i), text: `Section ${i + 1}` }));
  const items = deriveOutline([], blocks);
  expect(items).toHaveLength(24);
  expect(items[0]?.key).toBe("0"); expect(items.at(-1)?.key).toBe("999");
  expect(deriveOutline([], [])).toEqual([]);
});

test("pointer mapping and viewport geometry clamp endpoints and handle short documents", () => {
  expect(outlineProgress(60, 10, 100)).toBe(0.5);
  expect(outlineProgress(-10, 10, 100)).toBe(0); expect(outlineProgress(200, 10, 100)).toBe(1);
  expect(outlineProgress(10, 10, 0)).toBe(0);
  expect(outlineIndex(0.5, 5)).toBe(2); expect(outlineIndex(0, 0)).toBeNull(); expect(outlineIndex(1, 1)).toBe(0);
  expect(outlineScroll(0.5, 2000, 400)).toBe(800); expect(outlineScroll(1, 200, 400)).toBe(0);
  expect(outlineScroll(2, 2000, 400)).toBe(1600);
  expect(outlineViewport(800, 400, 2000)).toEqual({ start: 0.4, size: 0.2 });
  expect(outlineViewport(0, 400, 0)).toEqual({ start: 0, size: 1 });
});
