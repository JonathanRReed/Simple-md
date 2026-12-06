import { afterAll, expect, test } from "bun:test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const dir = fs.mkdtempSync(path.join(os.tmpdir(), "smd-bundle-"));
afterAll(() => fs.rmSync(dir, { recursive: true, force: true }));
const script = fs.readFileSync(path.resolve(import.meta.dir, "../build.ts"), "utf8");
const entry = path.resolve(import.meta.dir, "../src/shared/mdx-ranges.ts");

async function build(name: string, target: "node" | "browser", define?: Record<string, string>): Promise<string> {
  const result = await Bun.build({ entrypoints: [entry], outdir: path.join(dir, name), target, format: "esm", ...(define ? { define } : {}) });
  if (!result.success) throw new Error(result.logs.join("\n"));
  return result.outputs[0]!.path;
}
const developmentOnly = (source: string) => ({
  micromark: (source.match(/\/\/ node_modules\/micromark[^\n]*\/dev\//g) ?? []).length,
  assertions: source.includes("node_modules/devlop/lib/development.js"),
  debug: source.includes("// node_modules/debug/"),
});

test("every bundle of the app is built as production code", () => {
  const define = /const production = (\{[^}]+\});/.exec(script)?.[1];
  expect(define && new Function(`return ${define}`)()).toEqual({ "process.env.NODE_ENV": '"production"' });
  // All bundles go through one helper, and the helper always applies the define.
  expect(script).toContain("const res = await Bun.build({ ...config, define: { ...production, ...config.define } });");
  expect(script.match(/Bun\.build\(/g)).toHaveLength(1);
  expect(script.match(/await bundle\(/g)).toHaveLength(4);
});

test("the production define keeps micromark's development build, its assertions and debug logging out of the bundles", async () => {
  const production = { "process.env.NODE_ENV": '"production"' };
  for (const target of ["node", "browser"] as const) {
    // Without the define the bundler resolves the development export. This is what used to ship.
    const before = developmentOnly(fs.readFileSync(await build(`${target}-default`, target), "utf8"));
    expect(before.micromark).toBeGreaterThan(40);
    expect(before.assertions).toBe(true);
    const shipped = await build(`${target}-production`, target, production);
    expect(developmentOnly(fs.readFileSync(shipped, "utf8"))).toEqual({ micromark: 0, assertions: false, debug: false });
  }
});

test("the production parser finds the same MDX ranges as the development one", async () => {
  const production = await import(pathToFileURL(await build("ranges-production", "node", { "process.env.NODE_ENV": '"production"' })).href);
  const development = await import(pathToFileURL(await build("ranges-default", "node")).href);
  const samples = [
    'import A from "./a.astro";\nexport const meta = { title: "x" };\n\n# Title\n\n<A data={[1, 2]} client:load />\n\nText {1 + 2} and <b>inline</b>.\n',
    "# Broken\n\n<Open attr={\n\nstill text\n",
    "plain *markdown* only\n\n- a\n- b {x}\n\n<Note kind=\"info\">Inner *text*</Note>\n",
    "﻿---\ntitle: x\n---\r\n\r\n<Card>\r\n  {items.map(item => <li>{item}</li>)}\r\n</Card>\r\n",
  ];
  for (const sample of samples) {
    const a = production.findMdxRanges(sample), b = development.findMdxRanges(sample);
    expect([...a]).toEqual([...b]);
    expect(a.error).toEqual(b.error);
  }
});

test("main and the worker are minified without renaming, so error stacks keep their function names", () => {
  expect(script).toContain("minify: { whitespace: true, syntax: true, identifiers: false },");
  // The renderer was already minified in full. Nothing else sets minify.
  expect(script.match(/minify:/g)).toHaveLength(2);
});

test("every KaTeX font format stays in the build, because HTML export embeds each one the stylesheet names", () => {
  expect(script).toContain('await cp("node_modules/katex/dist/fonts", `${out}/renderer/fonts`, { recursive: true });');
  const katex = path.resolve(import.meta.dir, "../node_modules/katex/dist");
  const named = new Set([...fs.readFileSync(path.join(katex, "katex.min.css"), "utf8").matchAll(/url\(fonts\/([^)]+)\)/g)].map(match => match[1]!));
  expect(named.size).toBeGreaterThan(30);
  expect([...named].filter(font => !fs.existsSync(path.join(katex, "fonts", font)))).toEqual([]);
  expect([...named].some(font => font.endsWith(".ttf")) && [...named].some(font => font.endsWith(".woff"))).toBe(true);
});
