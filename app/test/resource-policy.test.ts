import { expect, spyOn, test } from "bun:test";
import { EventEmitter } from "node:events";
import { mkdir, mkdtemp, realpath, rm, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import type { Session, WebContents } from "electron";
import { makeDocumentId } from "../src/shared/types.js";
import { scopeDocumentResource } from "../src/shared/document-resource-url.js";
import { DocumentResourcePolicy } from "../src/main/resource-policy.js";

function resourceRequests(dir: string, note: string) {
  const policy = new DocumentResourcePolicy(path.join(dir, "renderer"), () => true);
  const contents = Object.assign(new EventEmitter(), { id: 1 }) as unknown as WebContents;
  const document = makeDocumentId(1);
  policy.track(contents, id => id === document ? note : undefined);
  let request!: (options: { url: string; webContentsId: number }, callback: (result: { cancel?: boolean }) => void) => void;
  policy.install({ webRequest: { onBeforeRequest: (_: unknown, listener: typeof request) => { request = listener; } } } as unknown as Session);
  const decide = (url: string) => new Promise(resolve => request({ url, webContentsId: contents.id }, resolve));
  return { decide, document };
}

test("a desktop image request needs a document scope even inside an open document's folder", async () => {
  const dir = await mkdtemp(path.join(os.tmpdir(), "smd-resource-"));
  try {
    const picture = path.join(await realpath(dir), "picture.png");
    await writeFile(picture, "");
    const { decide, document } = resourceRequests(dir, path.join(dir, "note.md"));
    const url = pathToFileURL(picture).href;
    expect(await decide(url)).toEqual({ cancel: true });
    expect(await decide(scopeDocumentResource(url, makeDocumentId(2)))).toEqual({ cancel: true });
    expect(await decide(scopeDocumentResource(url, document))).toEqual({});
  } finally { await rm(dir, { recursive: true, force: true }); }
});

test("removing the project marker immediately removes the broader resource root", async () => {
  const temp = await mkdtemp(path.join(os.tmpdir(), "smd-resource-root-"));
  const clock = spyOn(Date, "now").mockReturnValue(Date.now());
  try {
    const project = await realpath(temp);
    const docs = path.join(project, "docs");
    const marker = path.join(project, "astro.config.mjs");
    const picture = path.join(project, "picture.png");
    await mkdir(docs);
    await writeFile(marker, "");
    await writeFile(picture, "");
    const { decide, document } = resourceRequests(project, path.join(docs, "note.md"));
    const url = scopeDocumentResource(pathToFileURL(picture).href, document);
    expect(await decide(url)).toEqual({});
    await rm(marker);
    expect(await decide(url)).toEqual({ cancel: true });
  } finally {
    clock.mockRestore();
    await rm(temp, { recursive: true, force: true });
  }
});

test("untracked webContents fail closed except for canonical renderer assets and file://localhost is intercepted", async () => {
  const dir = await mkdtemp(path.join(os.tmpdir(), "smd-resource-closed-"));
  try {
    const renderer = path.join(dir, "renderer");
    await mkdir(renderer);
    const bundled = path.join(renderer, "icon.svg");
    const outside = path.join(dir, "outside.png");
    await writeFile(bundled, "<svg/>");
    await writeFile(outside, "");
    const policy = new DocumentResourcePolicy(renderer, () => true);
    let filter!: { urls: string[] };
    let listener!: (options: { url: string; webContentsId?: number }, callback: (result: { cancel?: boolean }) => void) => void;
    policy.install({ webRequest: { onBeforeRequest: (f: typeof filter, cb: typeof listener) => { filter = f; listener = cb; } } } as unknown as Session);
    expect(filter.urls).toContain("file://*/*");
    const decide = (url: string, webContentsId?: number) => new Promise(resolve => listener({ url, webContentsId }, resolve));
    // Untracked webContents: allow canonical renderer files, fail closed on remote and outside file URLs.
    expect(await decide(pathToFileURL(bundled).href, 999)).toEqual({});
    expect(await decide(pathToFileURL(outside).href, 999)).toEqual({ cancel: true });
    expect(await decide("https://example.test/pixel.png", 999)).toEqual({ cancel: true });
    // file://localhost/ outside renderer is blocked too.
    expect(await decide(pathToFileURL(await realpath(outside)).href.replace(/^file:\/\/\//, "file://localhost/"), 999)).toEqual({ cancel: true });
  } finally { await rm(dir, { recursive: true, force: true }); }
});
