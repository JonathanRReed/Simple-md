import { expect, test } from "bun:test";
import fs from "node:fs";
import path from "node:path";

// The modules a file loads when it is imported: static imports only, followed through the app's own
// source and counted by package name outside it. `import type` and `import()` load nothing up front.
function bootClosure(entry: string): { files: Set<string>; packages: Set<string> } {
  const transpiler = new Bun.Transpiler({ loader: "ts" });
  const files = new Set<string>(), packages = new Set<string>();
  const visit = (file: string) => {
    if (files.has(file)) return;
    files.add(file);
    // Data files such as JSON are loaded but import nothing.
    if (!file.endsWith(".ts")) return;
    for (const item of transpiler.scanImports(fs.readFileSync(file, "utf8"))) {
      if (item.kind !== "import-statement") continue;
      if (!item.path.startsWith(".")) { packages.add(item.path.startsWith("@") ? item.path.split("/").slice(0, 2).join("/") : item.path.split("/")[0]!); continue; }
      const base = path.resolve(path.dirname(file), item.path).replace(/\.js$/, "");
      const found = [base + ".ts", base, path.join(base, "index.ts")].find(candidate => fs.existsSync(candidate) && fs.statSync(candidate).isFile());
      if (!found) throw new Error(`Cannot resolve ${item.path} from ${file}`);
      visit(found);
    }
  };
  visit(entry);
  return { files, packages };
}
const source = (name: string) => path.join(import.meta.dir, "../src", name);

test("opening the editor does not load markdown-it or the MDX parser", () => {
  const editor = bootClosure(source("renderer/editor.ts"));
  // Check that the walker finds the dependencies in the modules that import them.
  expect([...editor.packages]).toContain("@codemirror/view");
  const blocks = bootClosure(source("renderer/block-commands.ts"));
  expect([...blocks.packages]).toContain("markdown-it");
  const mdx = bootClosure(source("shared/mdx-ranges.ts"));
  expect([...mdx.packages]).toEqual(expect.arrayContaining(["micromark", "micromark-extension-mdxjs"]));
  for (const heavy of ["markdown-it", "micromark", "micromark-extension-mdxjs", "acorn", "yaml"]) expect([...editor.packages]).not.toContain(heavy);
  for (const file of ["renderer/block-commands.ts", "renderer/tasks.ts", "shared/markdown-parser.ts", "shared/mdx-ranges.ts", "shared/render-core.ts"]) expect(editor.files.has(source(file))).toBe(false);
});
