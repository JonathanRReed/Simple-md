import { strict as assert } from "node:assert";
import { writeFile, mkdir, symlink } from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { app, BrowserWindow, session } from "electron";
import { DocumentResourcePolicy } from "../../src/main/resource-policy";
import { resolveAuthorUrl, resolveSrcset } from "../../src/shared/url-resolver";
import { urlContext } from "../../src/main/document-urls";

const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2"/>';
const root = process.argv.at(-1)!;
app.on("window-all-closed", () => {});
app.setPath("userData", path.join(root, "profile"));

async function run() {
  await app.whenReady();
  const project = path.join(root, "project");
  const docs = path.join(project, "docs");
  const publicImages = path.join(project, "public", "images");
  const renderer = path.join(root, "renderer");
  await Promise.all([mkdir(docs, { recursive: true }), mkdir(publicImages, { recursive: true }), mkdir(renderer)]);
  const local = path.join(docs, "local.svg");
  const outside = path.join(root, "outside.svg");
  const escape = path.join(docs, "escape.svg");
  const alias = path.join(docs, "alias.svg");
  const bundled = path.join(renderer, "bundled.svg");
  await Promise.all([
    writeFile(local, svg), writeFile(outside, svg), writeFile(bundled, svg),
    writeFile(path.join(publicImages, "public.svg"), svg), writeFile(path.join(project, "astro.config.mjs"), ""),
  ]);
  if (process.platform !== "win32") await Promise.all([symlink(outside, escape), symlink(local, alias)]);
  const ctx = urlContext(docs);
  const localUrl = resolveAuthorUrl("local.svg", "resource", ctx);
  const publicSrcset = resolveSrcset("/images/public.svg 1x", ctx);
  assert(localUrl && publicSrcset);
  assert.equal(resolveAuthorUrl("../../outside.svg", "resource", ctx), null);
  assert.equal(resolveAuthorUrl("bundled.svg", "resource", urlContext(undefined)), null);
  const page = path.join(renderer, "index.html");
  await writeFile(page, '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src file: http: https:; media-src file: http: https:"><main></main>');
  const policy = new DocumentResourcePolicy(renderer);
  policy.install(session.defaultSession);
  const failures = new Map<number, Set<string>>();
  session.defaultSession.webRequest.onErrorOccurred({ urls: ["file:///*", "http://*/*", "https://*/*"] }, request => {
    if (request.webContentsId === undefined || request.error !== "net::ERR_BLOCKED_BY_CLIENT") return;
    const urls = failures.get(request.webContentsId) ?? new Set<string>();
    urls.add(request.url);
    failures.set(request.webContentsId, urls);
  });
  for (const mode of ["document", "print", "untitled"]) {
    const win = new BrowserWindow({ show: false, webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false } });
    try {
      const file = mode === "untitled" ? null : path.join(docs, "note.md");
      policy.track(win.webContents, () => [file]);
      await win.loadFile(page, { query: mode === "print" ? { print: "1" } : {} });
      const escapeUrl = pathToFileURL(escape).href;
      const outsideUrl = pathToFileURL(outside).href;
      const aliasUrl = pathToFileURL(alias).href;
      const images = [
        ["<img src='" + localUrl + "'>", file ? 2 : 0],
        ["<picture><source srcset='" + publicSrcset + "'><img></picture>", file ? 2 : 0],
        ["<img src='" + outsideUrl + "'>", 0],
        ["<img src='./bundled.svg'>", 2],
      ];
      if (process.platform !== "win32") images.push(["<img src='" + escapeUrl + "'>", 0], ["<img src='" + aliasUrl + "'>", file ? 2 : 0]);
      const widths = await win.webContents.executeJavaScript(`(async () => {
        const host = document.querySelector("main");
        host.innerHTML = ${JSON.stringify(images.map(([html]) => html).join(""))};
        return Promise.all([...host.querySelectorAll("img")].map(async image => {
          try { await image.decode(); } catch {}
          return image.naturalWidth;
        }));
      })()`);
      assert.deepEqual(widths, images.map(([, width]) => width), mode);
      const blocked = failures.get(win.webContents.id);
      assert(blocked?.has(outsideUrl), mode);
      if (process.platform !== "win32") assert(blocked?.has(escapeUrl), mode);
      if (!file) assert(blocked?.has(localUrl), mode);
    } finally { win.destroy(); }
  }
}

void run().then(() => app.exit(0), error => { console.error(error); app.exit(1); });
