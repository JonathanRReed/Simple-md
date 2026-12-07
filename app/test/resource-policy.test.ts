import { expect, test } from "bun:test";
import { EventEmitter } from "node:events";
import { mkdtemp, realpath, rm, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import type { Session, WebContents } from "electron";
import { makeDocumentId } from "../src/shared/types.js";
import { scopeDocumentResource } from "../src/shared/document-resource-url.js";
import { DocumentResourcePolicy } from "../src/main/resource-policy.js";

test("a desktop image request needs a document scope even inside an open document's folder", async () => {
  const dir = await mkdtemp(path.join(os.tmpdir(), "smd-resource-"));
  try {
    const picture = path.join(await realpath(dir), "picture.png");
    await writeFile(picture, "");
    const policy = new DocumentResourcePolicy(path.join(dir, "renderer"), () => true);
    const contents = Object.assign(new EventEmitter(), { id: 1 }) as unknown as WebContents;
    const document = makeDocumentId(1);
    policy.track(contents, id => id === document ? path.join(dir, "note.md") : undefined);
    let request!: (options: { url: string; webContentsId: number }, callback: (result: { cancel?: boolean }) => void) => void;
    policy.install({ webRequest: { onBeforeRequest: (_: unknown, listener: typeof request) => { request = listener; } } } as unknown as Session);
    const url = pathToFileURL(picture).href;
    const decide = (url: string) => new Promise(resolve => request({ url, webContentsId: contents.id }, resolve));
    expect(await decide(url)).toEqual({ cancel: true });
    expect(await decide(scopeDocumentResource(url, makeDocumentId(2)))).toEqual({ cancel: true });
    expect(await decide(scopeDocumentResource(url, document))).toEqual({});
  } finally { await rm(dir, { recursive: true, force: true }); }
});
