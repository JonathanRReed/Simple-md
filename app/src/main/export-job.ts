import { perfMark } from "./perf.js";
import fs from "node:fs";
import path from "node:path";
import { isMdxDocument } from "../shared/open-policy.js";
import { paperSize } from "../shared/paper-size.js";
import { BrowserWindow, app } from "electron";
import { makeDocumentId, makePaneId, makeRevisionId, type DocPayload, type Settings } from "../shared/types.js";
import { documentAuthorizationContext } from "./document-urls.js";
import { embedKatexFonts, rewriteExportMedia, EXPORT_LIGHT_THEME } from "./export-html.js";

import type { DocumentResourcePolicy } from "./resource-policy.js";
import type { ExportSource } from "./export-write.js";

perfMark("export-module-loaded");

export const printWaiters = new Map<number, (error?: string) => void>();

// Serialized into the isolated print window after its image deadline.
async function replacePendingPrintImages(): Promise<void> {
  const pending = new Set([...document.querySelectorAll<HTMLImageElement>("#doc img")].filter(image =>
    !image.hidden && (image.hasAttribute("src") || image.closest("picture")?.querySelector("source[srcset]"))));
  for (const image of pending) void image.decode().then(() => pending.delete(image), () => {});
  await new Promise(resolve => requestAnimationFrame(resolve));
  for (const image of pending) {
    const picture = image.closest("picture");
    const status = document.createElement("span");
    status.className = "read-image-status";
    status.dataset.readerImageStatus = "";
    status.setAttribute("role", "img");
    status.textContent = image.alt ? `Image unavailable: ${image.alt}` : "Image unavailable";
    status.setAttribute("aria-label", status.textContent);
    image.hidden = true;
    image.removeAttribute("src");
    image.removeAttribute("srcset");
    for (const source of picture?.querySelectorAll("source") ?? []) source.removeAttribute("srcset");
    (picture ?? image).after(status);
  }
}

export function createExportJobs(here: string, getSettings: () => Settings, renderBlocks: typeof import("./render-client.js")["renderBlocks"], resourcePolicy?: DocumentResourcePolicy) {
  const INDEX = path.join(here, "renderer", "index.html");
  async function withPrintWindow<T>(source: ExportSource, use: (w: BrowserWindow, doc: DocPayload, settings: Settings) => Promise<T>, mode = "1"): Promise<T> {
    const settings = getSettings();
    const rendered = await renderBlocks(source.text, source.path, isMdxDocument(source));
    const doc: DocPayload = { ...rendered, documentId: source.documentId ?? makeDocumentId(0), paneId: makePaneId(0), revisionId: source.revisionId ?? makeRevisionId(0), path: source.path, name: source.name, text: source.text, intent: "read", baseUrl: null };
    const pw = new BrowserWindow({
      show: false,
      title: doc.title,
      webPreferences: { preload: path.join(here, "print-preload.cjs"), sandbox: true, contextIsolation: true, nodeIntegration: false },
    });
    resourcePolicy?.track(pw.webContents, id => id === doc.documentId ? source.path : undefined);
    pw.webContents.on("will-navigate", (event) => event.preventDefault());
    pw.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
    const id = pw.webContents.id;
    let timer: NodeJS.Timeout | undefined;
    try {
      await pw.loadFile(INDEX, { query: { print: mode } });
      const ready = new Promise<void>((resolve, reject) => {
        timer = setTimeout(() => reject(new Error("The print preview did not finish loading.")), 15_000);
        pw.webContents.once("render-process-gone", () => reject(new Error("The print renderer stopped.")));
        pw.once("closed", () => reject(new Error("The print window closed.")));
        printWaiters.set(id, (error) => error ? reject(new Error(error)) : resolve());
      });
      const size = paperSize(settings.paperSize, app.getSystemLocale());
      pw.webContents.send("smd:print-doc", doc, { ...settings, theme: "light", paperSize: size === "A4" ? "a4" : "letter" });
      try { await ready; }
      catch (error) {
        if (mode === "html" || !(error instanceof Error) || error.message !== "Error: Timed out waiting for print images to load.") throw error;
        await pw.webContents.executeJavaScript(`(${replacePendingPrintImages.toString()})()`);
      }
      pw.setTitle(doc.title);
      await pw.webContents.executeJavaScript(`(async () => {
        document.title = ${JSON.stringify(doc.title)};
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      })()`);
      return await use(pw, doc, settings);
    } finally {
      clearTimeout(timer);
      printWaiters.delete(id);
      if (!pw.isDestroyed()) pw.destroy();
    }
  }

  function makePdf(source: ExportSource): Promise<Buffer> {
    return withPrintWindow(source, (pw, _doc, settings) =>
      pw.webContents.printToPDF({ printBackground: true, generateTaggedPDF: true, generateDocumentOutline: true, pageSize: paperSize(settings.paperSize, app.getSystemLocale()), margins: { top: 0.6, bottom: 0.6, left: 0.6, right: 0.6 } }),
    );
  }

  async function makeHtml(source: ExportSource): Promise<string> {
    const { title, html, typography, lang, readingStyle, remoteImages, remoteMedia } = await withPrintWindow(source, async (pw, doc, settings) => {
      const snapshot = await pw.webContents.executeJavaScript(`(() => {
        const root = document.documentElement;
        const typography = ['reading-font', 'reading-size', 'reading-line-height', 'reading-width',
          'code-font', 'code-size', 'code-line-height', 'code-width'].map(key =>
            '--' + key + ': ' + root.style.getPropertyValue('--' + key)).join('; ');
        return { html: document.querySelector('#doc').innerHTML, typography, lang: root.lang };
      })()`) as { html?: unknown; typography?: unknown; lang?: unknown } | null;
      if (!snapshot || typeof snapshot.html !== "string" || typeof snapshot.typography !== "string" || typeof snapshot.lang !== "string") {
        throw new Error("Invalid export document.");
      }
      const context = documentAuthorizationContext(source.path);
      const media = await rewriteExportMedia(snapshot.html, context, settings.remoteImages);
      return { ...media, title: doc.title, typography: snapshot.typography, lang: snapshot.lang, readingStyle: settings.readingStyle };
    }, "html");
    const dir = path.join(here, "renderer");
    const css = await fs.promises.readFile(path.join(dir, "style.css"), "utf8");
    const katex = await embedKatexFonts(
      await fs.promises.readFile(path.join(dir, "katex.min.css"), "utf8"),
      (relativePath) => fs.promises.readFile(path.join(dir, relativePath)),
    );
    const esc = (t: string) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
    return `<!doctype html>
  <html lang="${esc(lang || "en")}" data-theme="light" data-reading-style="${readingStyle}" style="${esc(typography)}">
  <head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="generator" content="SimpleMD" />
  <meta name="referrer" content="no-referrer" />
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:${remoteImages ? " https: http:" : ""}; media-src ${remoteMedia ? "https: http:" : "'none'"}; base-uri 'none'; form-action 'none'; object-src 'none';" />
  <title>${esc(title)}</title>
  <style>${css}</style>
  <style>${katex}</style>
  <style>
  ${EXPORT_LIGHT_THEME}
  /* Static-document overrides: no app chrome, no fixed layout. */
  html, body { height: auto; }
  body { display: block; overflow: visible; background: #fff; color: #242426; }
  .titlebar, #banner, #findbar, #picker, #toast, .copy-code, #edit, #empty, details.frontmatter { display: none !important; }
  #stage, .pane, .scroller { position: static; display: block; height: auto; overflow: visible; padding: 0; }
  .block { content-visibility: visible; }
  #stage .prose { padding: 24px; }
  #stage .prose tbody tr:nth-child(even) { background: #f7f7f8; }
  </style>
  </head>
  <body>
  <main id="stage"><section id="read" class="pane"><div class="scroller"><article class="prose">
  ${html}
  </article></div></section></main>
  </body>
  </html>
  `;
  }

  return { makeHtml, makePdf, withPrintWindow };
}

export { writeExportAtomic } from "./export-write.js";
