import { expect, test } from "bun:test";
import { mapMdxPreview, jsxContentBounds } from "../src/shared/mdx-preview";
import { findMdxRanges, type MdxRange } from "../src/shared/mdx-ranges";
import { renderStaticFragment } from "../src/shared/sanitize-static";
import type { RenderNode } from "../src/shared/render-tree";
import { serialize } from "parse5";

// Work is counted as reads of the arrays the walkers scan, so the results do not depend on the machine.
function counted<T extends object>(array: readonly T[], count: { reads: number }): T[] {
  return new Proxy([...array], { get(target, key, receiver) { if (typeof key === "string" && /^\d+$/.test(key)) count.reads++; return Reflect.get(target, key, receiver); } });
}
const leaf = async (preview: { text: string }): Promise<RenderNode> => ({ kind: "app", parts: [preview.text] });

test("sibling MDX components are mapped with work that grows with their number", async () => {
  const work = async (siblings: number) => {
    const source = Array.from({ length: siblings }, (_, i) => `<Card title="t${i}">\n\nBody ${i} {value${i}}\n\n</Card>\n`).join("\n");
    const ranges = [...findMdxRanges(source)];
    expect(ranges.filter(range => range.kind === "jsx-flow")).toHaveLength(siblings);
    const count = { reads: 0 };
    const preview = await mapMdxPreview(source, counted(ranges, count), leaf);
    expect(preview.nodes.size).toBe(siblings);
    return count.reads;
  };
  const [one, two, four] = [await work(250), await work(500), await work(1000)];
  expect(two / one).toBeLessThan(2.3);
  expect(four / two).toBeLessThan(2.3);
  // The earlier walk read every sibling again for each component: a million reads at this size.
  expect(four).toBeLessThan(20_000);
});

test("a wide attribute list is scanned once, not once per character of the tag", async () => {
  const work = async (attributes: number) => {
    const tag = `<div ${Array.from({ length: attributes }, (_, i) => `data-a${i}="v${i}" expr${i}={x${i}}`).join(" ")}>`;
    const source = `${tag}\n\nBody\n\n</div>\n`;
    const range = findMdxRanges(source).find(item => item.kind === "jsx-flow") as Extract<MdxRange, { name: string | null }>;
    const count = { reads: 0 };
    const wrapped = { ...range, syntax: counted(range.syntax, count) };
    const bounds = jsxContentBounds(source, wrapped);
    expect(source.slice(range.start, bounds.end)).toBe(tag);
    const preview = await mapMdxPreview(source, [wrapped], leaf);
    const node = [...preview.nodes.values()][0]!;
    expect(node.kind).toBe("author");
    // Quoted attributes stay. An attribute whose value is an expression is dropped.
    expect(node.parts[0]).toBe(`<div ${Array.from({ length: attributes }, (_, i) => `data-a${i}="v${i}"`).join(" ")}>`);
    expect(node.parts.filter(part => typeof part !== "string")).toHaveLength(attributes + 1);
    return count.reads;
  };
  const [one, two, four] = [await work(100), await work(200), await work(400)];
  expect(two / one).toBeLessThan(2.3);
  expect(four / two).toBeLessThan(2.3);
  expect(four).toBeLessThan(400 * 2 * 10);
});

test("static slots are named after one search of the strings, however many slots there are", () => {
  const stem = "simplemd-static-slot-";
  const work = (slots: number) => {
    // The author strings already use the first names, so naming has to look for collisions.
    const parts: (string | RenderNode)[] = [`<div><p>${stem}0 ${stem}17 ${stem}2x</p>`];
    for (let i = 0; i < slots; i++) parts.push({ kind: "app", parts: [`<p>generated ${i}</p>`] }, `<p>author ${i} ${"text ".repeat(20)}</p>`);
    parts.push("</div>");
    const characters = parts.reduce((sum, part) => sum + (typeof part === "string" ? part : part.parts[0] as string).length, 0);
    let searched = 0;
    const { includes, matchAll } = String.prototype;
    String.prototype.includes = function (search: string, position?: number) { if (String(search).startsWith(stem)) searched += this.length; return includes.call(this, search, position); };
    String.prototype.matchAll = function (pattern: RegExp) { if (pattern.source.includes(stem)) searched += this.length; return matchAll.call(this, pattern); };
    let html: string;
    try { html = serialize(renderStaticFragment({ html: "", urls: {}, content: { kind: "author", parts } })); }
    finally { Object.assign(String.prototype, { includes, matchAll }); }
    for (const index of [0, slots - 1]) expect(html).toContain(`<p>generated ${index}</p>`);
    expect(html).not.toContain("<simplemd-static-slot");
    expect(html).toContain(`${stem}0 ${stem}17 ${stem}2x`);
    return searched / characters;
  };
  // At most a couple of passes over the strings at every size. It was one pass per slot.
  for (const slots of [200, 400, 800]) expect(work(slots)).toBeLessThanOrEqual(2);
});
