import { expect, mock, test } from "bun:test";
import { EventEmitter } from "node:events";
import fs from "node:fs/promises";
import vm from "node:vm";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { urlContext } from "../../src/main/document-urls";
import { DEFAULT_SETTINGS } from "../../src/shared/types";
import { createRenderCore } from "../../src/shared/render-core";

// Native dialogs and PDF generation stay behind this boundary in the unit test.
class PrintWindow extends EventEmitter {
  static last: PrintWindow;
  static snapshotHtml = "<h1>Trip notes</h1>";
  static imageDeadline = false;
  imageStatus: string[] = [];
  title = "SimpleMD";
  pageTitle = "SimpleMD";
  destroyed = false;
  pdfOptions: unknown;
  webContents = Object.assign(new EventEmitter(), {
    id: 1,
    setWindowOpenHandler() {},
    send: () => printWaiters.get(1)?.(PrintWindow.imageDeadline ? "Error: Timed out waiting for print images to load." : undefined),
    executeJavaScript: async (script: string) => {
      if (PrintWindow.imageDeadline && script.includes("replacePendingPrintImages")) {
        const image = (alt: string, decoded: boolean) => ({
          alt, hidden: false, hasAttribute: () => true, closest: () => null, removeAttribute() {},
          decode: () => decoded ? Promise.resolve() : new Promise(() => {}),
          after: (status: { textContent: string }) => this.imageStatus.push(status.textContent),
        });
        await vm.runInNewContext(script, {
          document: { querySelectorAll: () => [image("Slow chart", false), image("Ready chart", true)],
            createElement: () => ({ dataset: {}, setAttribute() {} }) },
          requestAnimationFrame: (callback: () => void) => setTimeout(callback, 0),
        });
        return;
      }
      const title = /document\.title = ("(?:[^"\\]|\\.)*")/.exec(script)?.[1];
      if (title) this.pageTitle = JSON.parse(title);
      else return { html: PrintWindow.snapshotHtml, typography: "--reading-size: 20px", lang: "fr-CA" };
    },
    printToPDF: async (options: unknown) => {
      this.pdfOptions = options;
      expect(this.pageTitle).toBe("Trip notes");
      return Buffer.from("PDF boundary");
    },
  });
  constructor(readonly options: Electron.BrowserWindowConstructorOptions) { super(); PrintWindow.last = this; }
  async loadFile() {}
  setTitle(title: string) { this.title = title; }
  isDestroyed() { return this.destroyed; }
  destroy() { this.destroyed = true; }
}
mock.module("electron", () => ({ BrowserWindow: PrintWindow, app: { getSystemLocale: () => "en-US" } }));
const { createExportJobs, printWaiters } = await import("../../src/main/export-job");

test("print and HTML/PDF exports use the document title, with tagged PDF and outline options", async () => {
  const here = await fs.mkdtemp(path.join(os.tmpdir(), "smd-print-title-"));
  try {
    await fs.mkdir(path.join(here, "renderer"));
    await fs.writeFile(path.join(here, "renderer/style.css"), "");
    await fs.writeFile(path.join(here, "renderer/katex.min.css"), "");
    const core = createRenderCore();
    const jobs = createExportJobs(here, () => DEFAULT_SETTINGS, (text, file, mdx) => core.renderBlocks(text, file, false, mdx));
    const source = { path: "/notes/trip.md", name: "trip.md", text: "# Trip notes" };
    await jobs.withPrintWindow(source, async (_window, doc) => {
      expect(doc.title).toBe("Trip notes");
      expect(PrintWindow.last.pageTitle).toBe("Trip notes");
      expect(PrintWindow.last.title).toBe("Trip notes");
      expect(PrintWindow.last.options.show).toBe(false);
      expect(PrintWindow.last.options.title).toBe("Trip notes");
      expect(PrintWindow.last.options.webPreferences).toEqual({
        preload: path.join(here, "print-preload.cjs"), sandbox: true, contextIsolation: true, nodeIntegration: false,
      });
    });
    expect(PrintWindow.last.destroyed).toBe(true);
    const metadataSource = { ...source, text: '---\ntitle: Trip notes\n---\n\nBody without an H1.' };
    await jobs.withPrintWindow(metadataSource, async (_window, doc) => {
      expect(doc.title).toBe("Trip notes");
      expect(PrintWindow.last.pageTitle).toBe("Trip notes");
    });
    await jobs.makePdf(source);
    expect(PrintWindow.last.pdfOptions).toMatchObject({ generateTaggedPDF: true, generateDocumentOutline: true, pageSize: "Letter" });
    const a4 = createExportJobs(here, () => ({ ...DEFAULT_SETTINGS, paperSize: "a4" }), (text, file, mdx) => core.renderBlocks(text, file, false, mdx));
    await a4.makePdf(source);
    expect(PrintWindow.last.pdfOptions).toMatchObject({ pageSize: "A4" });
    const html = await jobs.makeHtml(source);
    expect(html).toContain("<title>Trip notes</title>");
    expect(html).toContain('<html lang="fr-CA" data-theme="light"');
    expect(html).toContain('style="--reading-size: 20px"');
    expect(html).not.toContain("<title>SimpleMD</title>");
    expect(html).toContain('<meta name="referrer" content="no-referrer"');
    expect(html).toContain("default-src 'none';");
    expect(html).toContain("script-src 'none';");
    expect(html).toContain("style-src 'unsafe-inline';");
    expect(html).toContain("font-src data:;");
    expect(html).toContain("img-src data:;");
    PrintWindow.snapshotHtml += '<img src="https://example.org/image.png"><a href="https://example.org/link">Link</a>';
    const remoteHtml = await jobs.makeHtml(source);
    expect(remoteHtml).toContain("img-src data: https: http:;");
    const offline = createExportJobs(here, () => ({ ...DEFAULT_SETTINGS, remoteImages: false }), (text, file, mdx) => core.renderBlocks(text, file, false, mdx));
    const offlineHtml = await offline.makeHtml(source);
    expect(offlineHtml).toContain("img-src data:;");
    expect(offlineHtml).not.toContain("https://example.org/image.png");
    expect(offlineHtml).toContain('href="https://example.org/link"');
    expect(printWaiters.size).toBe(0);
  } finally { await fs.rm(here, { recursive: true, force: true }); }
});

test("export uses a linked document's target extension even when the tab name differs", async () => {
  const core = createRenderCore();
  const jobs = createExportJobs("/test", () => DEFAULT_SETTINGS, (text, file, mdx) => core.renderBlocks(text, file, false, mdx));
  const text = "# Note\n\nUnmatched { opener";
  await jobs.withPrintWindow({ path: "/notes/note.md", name: "alias.mdx", text }, async (_window, doc) => {
    expect(doc.mdx).toBeUndefined();
    expect(doc.blocks.at(-1)?.html).toContain("Unmatched { opener");
  });
  await jobs.withPrintWindow({ path: "/notes/note.mdx", name: "alias.md", text }, async (_window, doc) => {
    expect(doc.mdx?.error).toBeDefined();
  });
});

test("HTML export embeds project media using current roots", async () => {
  const root = await fs.realpath(await fs.mkdtemp(path.join(os.tmpdir(), "smd-current-export-root-")));
  const docs = path.join(root, "docs");
  const pixel = path.join(root, "pixel.png");
  const savedHtml = PrintWindow.snapshotHtml;
  const now = Date.now;
  try {
    await fs.mkdir(docs);
    await fs.mkdir(path.join(root, "renderer"));
    await fs.writeFile(path.join(root, "renderer/style.css"), "");
    await fs.writeFile(path.join(root, "renderer/katex.min.css"), "");
    const image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII=";
    await fs.writeFile(pixel, Buffer.from(image, "base64"));
    Date.now = () => 1000;
    expect(urlContext(docs).rootUrl).toBeUndefined();
    await fs.mkdir(path.join(root, ".git"));
    PrintWindow.snapshotHtml = `<img src="${pathToFileURL(pixel).href}" alt="Pixel">`;
    const core = createRenderCore();
    const jobs = createExportJobs(root, () => DEFAULT_SETTINGS, (text, file, mdx) => core.renderBlocks(text, file, false, mdx));
    const html = await jobs.makeHtml({ path: path.join(docs, "post.md"), name: "post.md", text: "# Post" });
    expect(html).toContain(`src="data:image/png;base64,${image}"`);
  } finally {
    PrintWindow.snapshotHtml = savedHtml;
    Date.now = now;
    await fs.rm(root, { recursive: true, force: true });
  }
});


test("the image deadline produces a labelled placeholder and still prints the PDF", async () => {
  const core = createRenderCore();
  const jobs = createExportJobs("/test", () => DEFAULT_SETTINGS, (text, file, mdx) => core.renderBlocks(text, file, false, mdx));
  PrintWindow.imageDeadline = true;
  try {
    const bytes = await jobs.makePdf({ path: "/notes/note.md", name: "note.md", text: "# Trip notes" });
    expect(bytes.toString()).toBe("PDF boundary");
    expect(PrintWindow.last.imageStatus).toEqual(["Image unavailable: Slow chart"]);
    expect(PrintWindow.last.destroyed).toBe(true);
  } finally { PrintWindow.imageDeadline = false; }
});
