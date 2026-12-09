import { expect, test } from "bun:test";
import { mkdtemp, mkdir, readFile, rm, symlink, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";

async function fixture(run: (root: string, file: string) => Promise<void>): Promise<void> {
  const root = await mkdtemp(path.join(os.tmpdir(), "smd-links-"));
  try {
    await mkdir(path.join(root, "public"));
    await mkdir(path.join(root, "src", "pages"), { recursive: true });
    await writeFile(path.join(root, "astro.config.mjs"), "throw new Error('Do not evaluate this');");
    await writeFile(path.join(root, "public", "cat.png"), "image bytes");
    await writeFile(path.join(root, "src", "pages", "guide.md"), "## Été\n## Été\n");
    const file = path.join(root, "review.mdx");
    await writeFile(file, "# Disk version\n");
    await run(root, file);
    expect(await readFile(file, "utf8")).toBe("# Disk version\n");
  } finally { await rm(root, { recursive: true, force: true }); }
}

test("link check uses the current buffer, exact source lines, Markdown references, and GitHub anchors", async () => {
  const { checkLocalLinks } = await import("../src/main/local-links");
  await fixture(async (_root, file) => {
    const source = [
      "---", "title: '[ignore](no.md)'", "---", "# Current", "", "[current](#current)",
      "[docs](/guide#%C3%A9t%C3%A9-1)", "[wrong slug](src/pages/guide.md#wrong)",
      "![cat](/cat.png)", "![lost][asset]", "this continues the paragraph", "[broken](missing.md)",
      "", "[asset]: missing.png", "", "| A | B |", "| --- | --- |", "| [bad](#bad) | é |", "",
      "```md", "[example](example.md)", "```", "", "<img src=\"missing-html.png\" />", "",
      '{"[dynamic](made-up.md)"}', "[remote](https://example.test/a) ![remote](//example.test/a.png)",
    ].join("\r\n");
    expect(await checkLocalLinks(source, file, true)).toEqual({ issues: [
      { line: 8, target: "src/pages/guide.md#wrong", kind: "fragment" },
      { line: 10, target: "missing.png", kind: "target" },
      { line: 12, target: "missing.md", kind: "target" },
      { line: 18, target: "#bad", kind: "fragment" },
      { line: 24, target: "missing-html.png", kind: "target" },
    ], incomplete: false });
  });
});

test("link check stays within the resolver grant and reports bounded results", async () => {
  const { checkLocalLinks } = await import("../src/main/local-links");
  const { MAX_LINK_CHECK_CHARS, MAX_LINK_CHECK_TARGETS } = await import("../src/shared/link-check-result");
  await fixture(async (root, file) => {
    if (process.platform !== "win32") {
      await symlink(os.tmpdir(), path.join(root, "escape"));
      const result = await checkLocalLinks("[outside](escape#heading) [absolute](file:///etc/hosts)", file, true);
      expect(result).toEqual({ issues: [{ line: 1, target: "escape#heading", kind: "target" }], incomplete: false });
    }
    expect(await checkLocalLinks("x".repeat(MAX_LINK_CHECK_CHARS + 1), file, true)).toEqual({ issues: [], incomplete: true });
    const bounded = await checkLocalLinks("[broken](#no)\n".repeat(MAX_LINK_CHECK_TARGETS + 1), file, true);
    expect(bounded.issues).toHaveLength(MAX_LINK_CHECK_TARGETS);
    expect(bounded.incomplete).toBe(true);
  });
});


test("link check recognizes author IDs and duplicate HTML and Markdown headings", async () => {
  const { checkLocalLinks } = await import("../src/main/local-links");
  const source = '<h2>Intro</h2>\n\n## Intro\n\n<a id="custom"></a>\n\n[HTML](#intro) [Markdown](#intro-1) [Named](#custom)';
  expect(await checkLocalLinks(source, null, false)).toEqual({ issues: [], incomplete: false });
});

test("MDX heading fragments use visible text inside static JSX", async () => {
  const { checkLocalLinks } = await import("../src/main/local-links");
  const text = "## Before <i>after</i>\n\n<h2>Raw <em>Title</em></h2>\n\n[before](#before-after) [raw](#raw-title)";
  expect(await checkLocalLinks(text, null, true)).toEqual({ issues: [], incomplete: false });
});

test("fragment collisions use the same document order as Read view", async () => {
  const { checkLocalLinks } = await import("../src/main/local-links");
  for (const mdx of [false, true]) {
    const source = '<a id="foo-1"></a><a id="foo"></a>\n\n# Foo\n\n# Foo\n\n[author](#foo) [first](#foo-2) [second](#foo-1-1) [broken](#foo-3)';
    expect(await checkLocalLinks(source, null, mdx)).toEqual({
      issues: [{ line: 7, target: "#foo-3", kind: "fragment" }], incomplete: false,
    });
  }
});
