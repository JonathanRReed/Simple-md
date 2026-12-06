import { expect, test } from "bun:test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { DocumentSession } from "../src/main/document-session";
import { openDocumentLink } from "../src/main/document-links";
import { makeDocumentId } from "../src/shared/types";

for (const route of [false, true]) for (const newTab of [false, true]) test(`${route ? "Astro" : "file"} links preserve ${newTab ? "new-tab" : "in-place"} intent and fragment`, async () => {
  const root = await fs.realpath(await fs.mkdtemp(path.join(os.tmpdir(), "smd-links-")));
  const calls: unknown[][] = [];
  try {
    await fs.mkdir(path.join(root, "src/content/blog"), { recursive: true });
    await fs.mkdir(path.join(root, "public"));
    await fs.writeFile(path.join(root, "astro.config.mjs"), "");
    const destination = path.join(root, "destination.md"), routePath = path.join(root, "src/content/blog/prompts.mdx");
    await fs.writeFile(destination, "# install"); await fs.writeFile(routePath, "# install");
    const doc = { path: path.join(root, "post.mdx"), documentId: makeDocumentId(7) };
    expect(await openDocumentLink(route ? "/blog/prompts/#install" : "./destination.md#install", "read", newTab, doc, {
      external: async () => {}, open: async (...args) => { calls.push(args); return true; },
    })).toBe(true);
    expect(calls).toEqual([[route ? routePath : destination, "read", !newTab, doc.documentId, { kind: "heading", heading: "install" }]]);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});

test.skipIf(process.platform === "win32")("a linked alias uses the checked file and keeps its logical name", async () => {
  const root = await fs.realpath(await fs.mkdtemp(path.join(os.tmpdir(), "smd-link-alias-")));
  try {
    const real = path.join(root, "destination.md");
    const alias = path.join(root, "alias.md");
    const doc = { path: path.join(root, "post.md"), documentId: makeDocumentId(7) };
    await fs.writeFile(real, "# Destination");
    await fs.symlink(real, alias);
    const opened = await openDocumentLink("./alias.md", "read", true, doc, {
      external: async () => {},
      open: async (file, intent, _inPlace, id, _location, logicalPath) => {
        expect(file).toBe(real);
        expect(logicalPath).toBe(alias);
        const session = new DocumentSession(id, file, "# Destination", intent);
        session.logicalPath = logicalPath;
        expect(session.name).toBe("alias.md");
        return true;
      },
    });
    expect(opened).toBe(true);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
