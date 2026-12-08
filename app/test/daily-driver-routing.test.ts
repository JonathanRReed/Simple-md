import { expect, test } from "bun:test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { DocumentRegistry } from "../src/main/document-registry";
import { DocumentSession } from "../src/main/document-session";
import { urlContext } from "../src/main/document-urls";
import { openDocumentLink } from "../src/main/document-links";
import { TabLayout } from "../src/shared/tab-layout";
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
        expect(session.displayPath).toBe(alias);
        return true;
      },
    });
    expect(opened).toBe(true);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});

for (const first of ["alias", "real"]) test(`a sibling link focuses the existing tab opened through ${first}`, async () => {
  const root = await fs.realpath(await fs.mkdtemp(path.join(os.tmpdir(), "smd-link-lookup-")));
  const registry = new DocumentRegistry();
  try {
    await fs.mkdir(path.join(root, "real"));
    await fs.symlink(path.join(root, "real"), path.join(root, "alias"), "junction");
    const target = path.join(root, "real", "note.md");
    await fs.writeFile(target, "# Destination");
    const originalPath = path.join(root, first, "note.md");
    const original = registry.create(originalPath, await fs.readFile(originalPath, "utf8"), "read");
    const source = registry.create(path.join(root, "post.md"), "# Origin", "read");
    const layout = new TabLayout();
    layout.add(original.documentId);
    layout.add(source.documentId);

    const other = first === "alias" ? "real" : "alias";
    expect(await openDocumentLink(`./${other}/note.md`, "read", true, source, {
      external: async () => {},
      open: async (file, intent) => {
        expect(file).toBe(target);
        const existing = await registry.findOpenPath(layout.state.tabs, file, await fs.realpath(file));
        layout.add((existing ?? registry.create(file, await fs.readFile(file, "utf8"), intent)).documentId);
        return true;
      },
    })).toBe(true);
    expect(layout.active?.documentId).toBe(original.documentId);
    expect(layout.state.tabs).toEqual([original.documentId, source.documentId]);
    expect(original.displayPath).toBe(originalPath);
  } finally {
    registry.dispose();
    await fs.rm(root, { recursive: true, force: true });
  }
});

test("a sibling link from a symlinked folder opens a tab with the same folder spelling", async () => {
  const root = await fs.realpath(await fs.mkdtemp(path.join(os.tmpdir(), "smd-link-folder-")));
  const realFolder = path.join(root, "real");
  const openedFolder = path.join(root, "opened");
  const target = path.join(realFolder, "sibling.md");
  const registry = new DocumentRegistry();
  try {
    await fs.mkdir(realFolder);
    await fs.symlink(realFolder, openedFolder, "junction");
    await fs.writeFile(target, "# Sibling");
    const origin = registry.create(path.join(realFolder, "note.md"), "[Sibling](sibling.md)", "read");
    origin.logicalPath = path.join(openedFolder, "note.md");
    const layout = new TabLayout();
    layout.add(origin.documentId);

    expect(await openDocumentLink(pathToFileURL(target).href, "read", true, origin, {
      external: async () => {},
      open: async (file, intent, inPlace, id, _location, logicalPath) => {
        const destination = registry.create(file, await fs.readFile(file, "utf8"), intent);
        destination.logicalPath = logicalPath;
        if (inPlace) layout.replace(id, destination.documentId);
        layout.add(destination.documentId);
        return true;
      },
    })).toBe(true);
    expect(layout.state.tabs).toHaveLength(2);
    expect(layout.state.tabs[0]).toBe(origin.documentId);
    const destination = registry.get(layout.active!.documentId);
    expect(destination?.path).toBe(target);
    expect(destination?.displayPath).toBe(path.join(openedFolder, "sibling.md"));
    expect(await registry.findOpenPath(layout.state.tabs, target, target)).toBe(destination);
  } finally {
    registry.dispose();
    await fs.rm(root, { recursive: true, force: true });
  }
});

test("opening a project link uses current roots even within the render cache lifetime", async () => {
  const root = await fs.realpath(await fs.mkdtemp(path.join(os.tmpdir(), "smd-current-link-root-")));
  const docs = path.join(root, "docs");
  const destination = path.join(root, "destination.md");
  const doc = { path: path.join(docs, "post.md"), documentId: makeDocumentId(7) };
  const now = Date.now;
  try {
    await fs.mkdir(docs);
    await fs.writeFile(destination, "# Destination");
    Date.now = () => 1000;
    expect(urlContext(docs).rootUrl).toBeUndefined();
    await fs.mkdir(path.join(root, ".git"));
    const opened: string[] = [];
    expect(await openDocumentLink("../destination.md", "read", false, doc, {
      external: async () => {},
      open: async file => { opened.push(file); return true; },
    })).toBe(true);
    expect(opened).toEqual([destination]);
  } finally {
    Date.now = now;
    await fs.rm(root, { recursive: true, force: true });
  }
});

test.skipIf(process.platform === "win32")("a link to something that is not a note says so, and LICENSE opens", async () => {
  const root = await fs.realpath(await fs.mkdtemp(path.join(os.tmpdir(), "smd-link-kind-")));
  const opened: string[] = [], refused: unknown[][] = [];
  try {
    await fs.mkdir(path.join(root, "assets"));
    for (const name of ["LICENSE", "data.json", ".env"]) await fs.writeFile(path.join(root, name), "x");
    const doc = { path: path.join(root, "post.md"), documentId: makeDocumentId(7) };
    const follow = (href: string) => openDocumentLink(href, "read", false, doc, {
      external: async () => {}, open: async file => { opened.push(file); return true; },
      unsupported: (file, folder) => { refused.push([file, folder]); },
    });
    for (const href of ["LICENSE", "data.json", ".env", "assets/"]) expect(await follow(href)).toBe(true);
    expect(await follow("missing.md")).toBe(false);
    expect(opened).toEqual([path.join(root, "LICENSE")]);
    expect(refused).toEqual([[path.join(root, "data.json"), false], [path.join(root, ".env"), false], [path.join(root, "assets"), true]]);
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});
