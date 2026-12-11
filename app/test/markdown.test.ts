import { describe, expect, test } from "bun:test";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { renderBlocks, renderMarkdown } from "../src/main/markdown";

const html = async (src: string, file: string | null = "/tmp/note.md") => (await renderMarkdown(src, file)).html;

describe("basics", () => {
  test("a leading byte order mark does not break frontmatter", async () => {
    expect(await html("\uFEFF---\ntitle: A\n---\nBody")).toContain("<th>title</th><td>A</td>");
  });
});

describe("extensions", () => {
  test("task lists render disabled checkboxes", async () => {
    const out = await html("- [x] done\n- [ ] todo\n");
    expect(out).toContain("task-list-item");
    expect(out.match(/type="checkbox"/g)?.length).toBe(2);
    expect(out).toContain("disabled");
  });

  test("GitHub alerts", async () => {
    const out = await html("> [!WARNING]\n> careful\n");
    expect(out).toContain("markdown-alert-warning");
  });

  test("unknown languages fall back to plain code", async () => {
    for (const lang of ["nonsense-lang", "emacs-lisp", "wolfram"]) {
      const out = await html(`\`\`\`${lang}\nx\n\`\`\`\n`);
      expect(out).toContain("<pre");
      expect(out).not.toContain("shiki");
    }
  });

  test("curated language aliases highlight cleanly via lazy Shiki grammars", async () => {
    for (const [lang, code] of [
      ["js", "const x = 1;"],
      ["py", "def f(x): return x + 1"],
      ["yml", "name: test"],
      ["rs", "fn main() {}"],
      ["bash", "echo hi"],
      ["patch", "+added\n-removed"],
      ["tf", 'resource "a" "b" {}'],
      ["console", "$ ls"],
      ["cmd", "echo hi"],
      ["typst", "#let x = 1"],
    ]) {
      const out = await html(`\`\`\`${lang}\n${code}\n\`\`\`\n`);
      expect(out, lang).toContain('class="shiki');
    }
  });

  test("mermaid fences are left for the diagram renderer", async () => {
    const out = await html("```mermaid\ngraph LR\nA-->B\n```\n");
    expect(out).toContain('<pre class="mermaid">');
    expect(out).not.toContain("copy-code");
  });
});

describe("security", () => {
  test("raw HTML is carried as author content for DOM sanitization", async () => {
    const out = await renderMarkdown('<script>alert(1)</script>\n\n<img src=x onerror=alert(1)>', "/tmp/note.md");
    expect(out.content).toBeDefined();
    expect(JSON.stringify(out.content)).toContain('"kind":"author"');
  });

  test("javascript: links are not linked", async () => {
    const out = await html("[x](javascript:alert(1))");
    expect(out).not.toContain("href=");
  });

  test("KaTeX cannot emit active links", async () => {
    const out = await html("$\\href{https://evil.example}{click}$");
    expect(out).not.toContain("<a ");
    expect(out).not.toContain("href=");
  });

  test("code fence info strings are escaped in the label", async () => {
    const out = await html('```"><script>x\ncode\n```\n');
    expect(out).not.toContain("<script>");
  });
});

describe("images", () => {
  test("relative images resolve against the document folder", async () => {
    const out = await html("![a](pics/a%20b.png)", path.resolve(os.tmpdir(), "Notes/note.md"));
    expect(out).toContain(pathToFileURL(path.resolve(os.tmpdir(), "Notes/pics/a b.png")).href);
  });

  test("encoded reserved filename characters are not encoded twice", async () => {
    const out = await html("![a](pics/image%20%231%3F.png)", path.resolve(os.tmpdir(), "notes/doc.md"));
    expect(out).toContain(pathToFileURL(path.resolve(os.tmpdir(), "notes/pics/image #1?.png")).href);
    expect(out).not.toContain("%25");
  });

  test("remote images are untouched", async () => {
    const out = await html("![a](https://example.com/a.png)");
    expect(out).toContain("https://example.com/a.png");
  });

  test("unsaved documents emit no relative image path", async () => {
    // With no document folder there is no base to resolve against. A relative path
    // would otherwise resolve against the app's own page.
    const out = await html("![a](a.png)", null);
    expect(out).toContain('alt="a"');
    expect(out).not.toContain("src=");
  });
});

describe("mdx", () => {
  test("only .mdx files are preprocessed", async () => {
    expect(await html("import X from 'x'\n\nhi", "/a.md")).toContain("import X");
    expect(await html("import X from 'x'\n\nhi", "/a.mdx")).not.toContain("import X");
  });
});

describe("block rendering cache", () => {
  test("duplicate headings retain their resolved suffixes across cache hits", async () => {
    const source = "# Cache heading\n\n# Cache heading\n\n# Cache heading";
    for (let i = 0; i < 2; i++) {
      const out = await renderBlocks(source, "/tmp/duplicate.md");
      expect(out.blocks.map((block) => block.html).join("")).toBe(await html(source, "/tmp/duplicate.md"));
      expect(new Set(out.blocks.map((block) => block.key)).size).toBe(out.blocks.length);
    }
  });

  test("inserting a duplicate updates a heading whose source did not change", async () => {
    const first = await renderBlocks("# Move heading", "/tmp/move.md");
    const next = await renderBlocks("# Move heading\n\n# Move heading", "/tmp/move.md");
    expect(next.blocks[1]!.html).toContain('id="user-content-move-heading-1"');
    expect(next.blocks[1]!.key).not.toBe(first.blocks[0]!.key);
  });

  test("reference destination edits invalidate resolved links and images", async () => {
    const source = "[linked][target]\n\n![image][picture]\n\n[target]: https://first.example\n[picture]: old.png";
    const doc = path.resolve(os.tmpdir(), "references.md");
    const first = await renderBlocks(source, doc);
    const second = await renderBlocks(source.replace("first.example", "next.example").replace("old.png", "new.png"), doc);
    expect(second.blocks[0]!.html).toContain("https://next.example");
    expect(second.blocks[1]!.html).toContain(pathToFileURL(path.resolve(os.tmpdir(), "new.png")).href);
    expect(second.blocks[0]!.key).not.toBe(first.blocks[0]!.key);
    expect(second.blocks[1]!.key).not.toBe(first.blocks[1]!.key);
  });

  test("footnote numbering and definitions follow the full document", async () => {
    const sources = [
      "First[^a]\n\nSecond[^b]\n\n[^a]: Alpha\n[^b]: Bravo",
      "Second[^b]\n\nFirst[^a]\n\n[^a]: Alpha edited\n[^b]: Bravo",
      "First[^a] repeated[^a]\n\nSecond[^b]\n\n[^a]: Alpha edited\n[^b]: Bravo",
    ];
    for (const source of sources) {
      const out = await renderBlocks(source, "/tmp/footnotes.md");
      expect(out.blocks.map((block) => block.html).join("")).toBe(await html(source, "/tmp/footnotes.md"));
    }
  });

  test("footnote sections stay balanced inside a single patchable block", async () => {
    const out = await renderBlocks("A[^a] and B[^b]\n\n[^a]: First\n[^b]: Second", "/tmp/balanced.md");
    const section = out.blocks.filter((block) => block.html.includes('<section class="footnotes"'));
    expect(section).toHaveLength(1);
    expect(section[0]!.html).toContain("</section>");
    expect(section[0]!.html).toContain("First");
    expect(section[0]!.html).toContain("Second");
  });

  test("editing one ordinary block preserves unrelated block keys", async () => {
    const first = await renderBlocks("# Keep\n\nBefore\n\nLast", "/tmp/stable.md");
    const next = await renderBlocks("# Keep\n\nAfter\n\nLast", "/tmp/stable.md");
    expect(next.blocks[0]!.key).toBe(first.blocks[0]!.key);
    expect(next.blocks[1]!.key).not.toBe(first.blocks[1]!.key);
    expect(next.blocks[2]!.key).toBe(first.blocks[2]!.key);
  });
});

test("a stalled clock cannot leave truncated highlighting in the caches", async () => {
  const { renderBlocks, releaseDocument } = await import("../src/main/markdown");
  const source = (name: string) => "```ts\nconst " + name + ": number = 1; const other = 2\n```";
  const expected = (await renderBlocks(source("warm"), "/tmp/stalled/warm.md")).blocks[0]!.html.replaceAll("warm", "slow");
  const now = Date.now;
  let time = now();
  // Every clock read is a second later, as on a machine too busy to tokenize a line in time.
  Date.now = () => (time += 1000);
  try {
    expect((await renderBlocks(source("slow"), "/tmp/stalled/slow.md")).blocks[0]!.html).toBe(expected);
  } finally {
    Date.now = now;
    releaseDocument("/tmp/stalled/warm.md");
    releaseDocument("/tmp/stalled/slow.md");
  }
});
