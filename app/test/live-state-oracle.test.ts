import { expect, test } from "bun:test";
import path from "node:path";

test("Live invalidation matches full recomputation through edits and selections without a DOM", async () => {
  const previousWindow = Object.getOwnPropertyDescriptor(globalThis, "window");
  const previousBrowser = Object.getOwnPropertyDescriptor(globalThis, "CorpusBrowser");
  Object.defineProperty(globalThis, "window", { value: {}, configurable: true });
  try {
    // This existing oracle uses EditorState and decoration sets only. Its DOM wrapper is not imported.
    await import("./renderer/live-oracle");
    const browser = Reflect.get(globalThis, "CorpusBrowser") as { runBatch(fixtures: string[]): Promise<unknown> };
    const fixtures = await Promise.all(["small.md", "math.md", "fences.md", "astro.mdx"].map(name => Bun.file(path.join(import.meta.dir, "fixtures/perf", name)).text()));
    fixtures.push('![Logo][logo]\n\n| Link |\n| --- |\n| [Site][site] |\n\n[logo]: ./logo.png\n[site]: https://example.test\n\nBefore <code>$x$</code> after\n\n$`x^2`$ and $$y^2$$\n\nEnd');
    fixtures.push('---\ntitle: Test\n---\n\n# Heading\n\n![image](./x.png)\n\n| A | B |\n|---|---|\n| x | y |\n\n- [ ] **Task**\n- item $x$\n\n$$\nx\n\ny\n$$\n\n~~~ts\nlet x = 1;\n~~~\n\n<Card>\n\n**MDX** $x$\n\n</Card>\n');
    fixtures.push('<figure>\n\n<img src="x.png">\n\n<figcaption>Caption</figcaption>\n\n</figure>\n\nOutside <img src="y.png"> text\n');
    fixtures.push(Array.from({ length: 60 }, (_, i) => `- Item ${i} **bold** $x$\n  - [ ] Nested ${i}\n`).join(""));
    // Constructs whose Live rendering depends on a definition elsewhere, or on a pattern the parser does not know.
    fixtures.push('See [text][site], [site] and [^1], ~a b~ and https://x.test or <https://y.test>.\n\n    indented code\n    two\n\n[`code` **bold**](https://z.test) tail\n\n[site]: https://example.test\n[^1]: The note.\n\nEnd');
    expect(await browser.runBatch(fixtures)).toEqual({ comparisons: fixtures.length * 450 + 1, failures: [] });
  } finally {
    if (previousWindow) Object.defineProperty(globalThis, "window", previousWindow); else Reflect.deleteProperty(globalThis, "window");
    if (previousBrowser) Object.defineProperty(globalThis, "CorpusBrowser", previousBrowser); else Reflect.deleteProperty(globalThis, "CorpusBrowser");
  }
}, 30_000);
