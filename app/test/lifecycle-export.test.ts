import { expect, test } from "bun:test";
import os from "node:os";
import path from "node:path";
import { embedKatexFonts } from "../src/main/export-html";

test("KaTeX font URL replacements embed every format without nested url()", async () => {
  const css = '@font-face{src:url(fonts/Math.woff2) format("woff2"),url("fonts/Math.woff") format("woff"),url(\'fonts/Math.ttf\')}';
  const seen: string[] = [];
  const embedded = await embedKatexFonts(css, async (file) => { seen.push(file); return Buffer.from(file); });
  expect(seen.sort()).toEqual(["fonts/Math.ttf", "fonts/Math.woff", "fonts/Math.woff2"]);
  expect(embedded).not.toContain("url(fonts/");
  expect(embedded).not.toContain("url(url(");
  expect(embedded).toContain(`url(data:font/woff2;base64,${Buffer.from("fonts/Math.woff2").toString("base64")})`);
});

test("local images embed exact bytes and decode encoded filenames", async () => {
  const { embedLocalImages } = await import("../src/main/export-html");
  const { pathToFileURL } = await import("node:url");
  const fs = await import("node:fs/promises");
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-export-"));
  try {
    const filename = path.join(dir, "image #1.PNG");
    await fs.writeFile(filename, Buffer.from([1, 2, 3]));
    const remote = "https://example.com/image.png";
    const data = "data:image/png;base64,AQID";
    const embedded = await embedLocalImages([pathToFileURL(filename).href, remote, data], { baseUrl: pathToFileURL(dir + path.sep).href });
    expect(embedded).toEqual([data, remote, data]);
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});

test("installed KaTeX CSS embeds all fonts with closed URL delimiters", async () => {
  const fs = await import("node:fs/promises");
  const path = await import("node:path");
  const file = path.resolve(import.meta.dir, "../node_modules/katex/dist/katex.min.css");
  const css = await fs.readFile(file, "utf8");
  const embedded = await embedKatexFonts(css, (relativePath) => fs.readFile(path.join(path.dirname(file), relativePath)));
  expect([...embedded.matchAll(/url\(data:font\/[a-z0-9]+;base64,[A-Za-z0-9+/=]+\)/g)].length).toBeGreaterThan(0);
  expect(embedded).not.toMatch(/url\(["']?fonts\//);
});

test("HTML export retains theme fragments and responsive candidates without disk paths", async () => {
  const { rewriteExportMedia } = await import("../src/main/export-html");
  const fs = await import("node:fs/promises");
  const { pathToFileURL } = await import("node:url");
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-responsive-export-"));
  try {
    const baseUrl = pathToFileURL(dir + path.sep).href;
    const light = new URL("light.png", baseUrl).href;
    const dark = new URL("dark.png", baseUrl).href;
    await fs.writeFile(path.join(dir, "light.png"), "light");
    await fs.writeFile(path.join(dir, "dark.png"), "dark");
    const source = `<picture><source media="(min-width: 300px)" srcset="${light} 1x, ${dark} 2x"><img src="${light}"></picture><img src="${light}#gh-light-mode-only"><img src="${dark}#gh-dark-mode-only"><img alt="Missing chart" src="${baseUrl}missing.png"><a href="${baseUrl}other.md">Other</a><img src="https://example.org/image.png">`;
    const allowed = await rewriteExportMedia(source, { baseUrl }, true, () => {});
    expect(allowed.html).toContain('srcset="data:image/png;base64,bGlnaHQ= 1x, data:image/png;base64,ZGFyaw== 2x"');
    expect(allowed.html).toContain('bGlnaHQ=#gh-light-mode-only');
    expect(allowed.html).toContain('ZGFyaw==#gh-dark-mode-only');
    expect(allowed.html).toContain("Image unavailable: Missing chart");
    expect(allowed.html).not.toContain("file:");
    expect(allowed.remoteImages).toBe(true);
    const disabled = await rewriteExportMedia(source, { baseUrl }, false, () => {});
    expect(disabled.html).not.toContain("https://example.org/image.png");
    expect(disabled.remoteImages).toBe(false);
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});

test("export embeds canonical aliases once and accounts for unique image bytes", async () => {
  const { embedLocalImages } = await import("../src/main/export-html");
  const { readRegularFile } = await import("../src/main/files");
  const fs = await import("node:fs/promises");
  const { pathToFileURL } = await import("node:url");
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-export-budget-"));
  try {
    const baseUrl = pathToFileURL(dir + path.sep).href;
    const sources = ["first.png", "alias.png#gh-dark-mode-only", "first.png#gh-light-mode-only", "second.png", "third.png"].map(name => new URL(name, baseUrl).href);
    await fs.writeFile(path.join(dir, "first.png"), "1234");
    await fs.symlink(path.join(dir, "first.png"), path.join(dir, "alias.png"));
    await fs.writeFile(path.join(dir, "second.png"), "5678");
    await fs.writeFile(path.join(dir, "third.png"), "90");
    const reads: string[] = [];
    const warnings: string[] = [];
    const result = await embedLocalImages(sources, { baseUrl }, value => warnings.push(value), {
      maxBytes: 8,
      read: (file, max) => { reads.push(path.basename(file)); return readRegularFile(file, max); },
    });
    expect(reads).toEqual(["first.png", "second.png"]);
    expect(result).toEqual(["data:image/png;base64,MTIzNA==", "data:image/png;base64,MTIzNA==#gh-dark-mode-only", "data:image/png;base64,MTIzNA==#gh-light-mode-only", "data:image/png;base64,NTY3OA==", sources[4]!]);
    expect(warnings).toHaveLength(1);
    expect(warnings[0]).toContain("aggregate export image budget");
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});

test("export starts at most four physical image reads at once", async () => {
  const { embedLocalImages } = await import("../src/main/export-html");
  const fs = await import("node:fs/promises");
  const { pathToFileURL } = await import("node:url");
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-export-concurrency-"));
  try {
    const baseUrl = pathToFileURL(dir + path.sep).href;
    const names = Array.from({ length: 9 }, (_, i) => `${i}.png`);
    await Promise.all(names.map(name => fs.writeFile(path.join(dir, name), "x")));
    let active = 0;
    let maxActive = 0;
    const result = await embedLocalImages(names.map(name => new URL(name, baseUrl).href), { baseUrl }, () => {}, {
      read: async () => {
        maxActive = Math.max(maxActive, ++active);
        await Bun.sleep(25);
        active--;
        return Buffer.from("x");
      },
    });
    expect(maxActive).toBe(4);
    expect(result).toEqual(names.map(() => "data:image/png;base64,eA=="));
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});

test("responsive export accepts a public root only at its detected location", async () => {
  const { rewriteExportMedia } = await import("../src/main/export-html");
  const fs = await import("node:fs/promises");
  const { pathToFileURL } = await import("node:url");
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-public-export-"));
  try {
    const baseUrl = pathToFileURL(path.join(dir, "docs") + path.sep).href;
    const image = '<picture><source srcset="IMAGE 1x"><img alt="Chart"></picture>';
    for (const [folder, expected] of [["public", "data:image/png;base64,Y2hhcnQ="], ["assets", "Image unavailable: Chart"]] as const) {
      const location = path.join(dir, folder);
      await fs.mkdir(location);
      await fs.writeFile(path.join(location, "chart.png"), "chart");
      const publicUrl = pathToFileURL(location + path.sep).href;
      const source = image.replace("IMAGE", new URL("chart.png", publicUrl).href);
      const result = await rewriteExportMedia(source, { baseUrl, publicUrl }, false, () => {});
      expect(result.html).toContain(expected);
    }
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});
