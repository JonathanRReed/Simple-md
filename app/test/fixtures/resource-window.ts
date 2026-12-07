import { strict as assert } from "node:assert";
import { writeFile, mkdir, symlink } from "node:fs/promises";
import path from "node:path";
import { createServer } from "node:http";
import { pathToFileURL } from "node:url";
import { app, BrowserWindow, session } from "electron";
import { makeDocumentId } from "../../src/shared/types";
import { scopeDocumentResource } from "../../src/shared/document-resource-url";
import { DocumentResourcePolicy } from "../../src/main/resource-policy";
import { resolveAuthorUrl } from "../../src/shared/url-resolver";
import { urlContext } from "../../src/main/document-urls";

const document = makeDocumentId(1);
const scoped = (url: string) => scopeDocumentResource(url, document);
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
  const resolvedLocal = resolveAuthorUrl("local.svg", "resource", ctx);
  const publicUrl = resolveAuthorUrl("/images/public.svg", "resource", ctx);
  assert(resolvedLocal && publicUrl);
  const localUrl = scoped(resolvedLocal);
  const publicSrcset = scoped(publicUrl) + " 1x";
  assert.equal(resolveAuthorUrl("../../outside.svg", "resource", ctx), null);
  assert.equal(resolveAuthorUrl("bundled.svg", "resource", urlContext(undefined)), null);
  const page = path.join(renderer, "index.html");
  await writeFile(page, '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src file: http: https:; media-src file: http: https:"><main></main>');
  let allowRemote = false;
  const policy = new DocumentResourcePolicy(renderer, () => allowRemote);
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
      let rootLookups = 0;
      policy.track(win.webContents, id => { rootLookups++; return id === document ? file : undefined; });
      await win.loadFile(page, { query: mode === "print" ? { print: "1" } : {} });
      assert.equal(rootLookups, 0, "An image-free page consulted document roots.");
      const escapeUrl = scoped(pathToFileURL(escape).href);
      const outsideUrl = scoped(pathToFileURL(outside).href);
      const aliasUrl = scoped(pathToFileURL(alias).href);
      const images = [
        ["<img src='" + localUrl + "'>", file ? 2 : 0],
        ["<picture><source srcset='" + publicSrcset + "'><img></picture>", file ? 2 : 0],
        ["<img src='" + outsideUrl + "'>", 0],
        ["<img src='./bundled.svg'>", 2],
        ["<img src='" + resolvedLocal + "'>", 0],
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

  // This server sees only requests that reached the network layer.
  const hits: string[] = [];
  const server = createServer((request, response) => {
    const url = request.url ?? "";
    hits.push(url);
    if (url === "/redirect") {
      allowRemote = false;
      response.writeHead(302, { Location: "/target.svg" }).end();
    } else {
      response.writeHead(200, { "Content-Type": "image/svg+xml", "Cache-Control": "no-store" }).end(svg);
    }
  });
  await new Promise<void>(resolve => server.listen(0, "127.0.0.1", resolve));
  try {
    const address = server.address();
    assert(address && typeof address === "object");
    const host = `127.0.0.1:${address.port}`;
    const origins = ["http://", "HTTP://", "Http://", "hTtP://", "http:/", "HTTP:/", "http:", "HTTP:", "http:///", "http:////"];
    for (const mode of ["document", "print"]) {
      const win = new BrowserWindow({ show: false, webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false } });
      try {
        policy.track(win.webContents, id => id === document ? path.join(docs, "note.md") : undefined);
        await win.loadFile(page, { query: mode === "print" ? { print: "1" } : {} });
        const widths = (urls: string[]) => win.webContents.executeJavaScript(`(async () => {
          const host = document.querySelector("main");
          host.replaceChildren();
          return Promise.all(${JSON.stringify(urls)}.map(async (url, index) => {
            const image = document.createElement("img");
            if (index % 2) {
              const picture = document.createElement("picture");
              const source = document.createElement("source");
              source.srcset = url + " 1x";
              picture.append(source, image);
              host.append(picture);
            } else {
              image.src = url;
              host.append(image);
            }
            try { await image.decode(); } catch {}
            return image.naturalWidth;
          }));
        })()`);
        const spellings = origins.map((origin, i) => `${origin}${host}/${mode}/${i}.svg`);
        allowRemote = false;
        hits.length = 0;
        assert.deepEqual(await widths(spellings), origins.map(() => 0));
        assert.equal(hits.length, 0);
        assert.equal(failures.get(win.webContents.id)?.size, origins.length);
        allowRemote = true;
        assert.deepEqual(await widths(spellings), origins.map(() => 2));
        assert.equal(hits.length, origins.length);
        hits.length = 0;
        assert.deepEqual(await widths([`http://${host}/redirect`]), [0]);
        assert.deepEqual(hits, ["/redirect"]);
        assert(failures.get(win.webContents.id)?.has(`http://${host}/target.svg`));
      } finally { win.destroy(); }
    }
  } finally { server.close(); }
}

void run().then(() => app.exit(0), error => { console.error(error); app.exit(1); });
