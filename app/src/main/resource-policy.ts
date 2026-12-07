import { lstat, realpath } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import type { Session, WebContents } from "electron";
import { resourceDocumentId } from "../shared/document-resource-url.js";
import type { DocumentId } from "../shared/types.js";
import { isInsideFolder, resourceRoots } from "./document-urls.js";

const ROOT_TTL_MS = 2_000;
const MAX_CACHED_PATHS = 512;

interface Roots {
  expires: number;
  folders: Promise<string[]>;
  allowed: Map<string, Promise<boolean>>;
}

interface ResourceWindow {
  documentPath: (id: DocumentId) => string | null | undefined;
  roots: Map<string, Roots>;
}

export class DocumentResourcePolicy {
  private readonly windows = new Map<number, ResourceWindow>();
  constructor(private readonly rendererDirectory: string, private readonly remoteImages: () => boolean) {}

  track(contents: WebContents, documentPath: ResourceWindow["documentPath"]): void {
    const id = contents.id;
    this.windows.set(id, { documentPath, roots: new Map() });
    contents.once("destroyed", () => this.windows.delete(id));
  }

  install(session: Session): void {
    session.webRequest.onBeforeRequest({ urls: ["file:///*", "http://*/*", "https://*/*"], types: ["image", "media"] }, (request, callback) => {
      const owner = request.webContentsId === undefined ? undefined : this.windows.get(request.webContentsId);
      if (!owner) { callback({}); return; }
      if (!request.url.startsWith("file:")) { callback({ cancel: !this.remoteImages() }); return; }
      void this.local(request.url, owner).then(callback, () => callback({ cancel: true }));
    });
  }

  private async local(value: string, owner: ResourceWindow): Promise<{ cancel?: boolean; redirectURL?: string }> {
    const url = new URL(value);
    const original = fileURLToPath(url);
    if (isInsideFolder(this.rendererDirectory, original)) return {};
    const id = resourceDocumentId(url);
    const documentPath = id === undefined ? null : owner.documentPath(id);
    if (id === undefined || !documentPath) return { cancel: true };
    const directory = path.dirname(documentPath);
    let roots = owner.roots.get(directory);
    if (!roots || Date.now() >= roots.expires) {
      roots = { expires: Date.now() + ROOT_TTL_MS, folders: resourceRoots(directory), allowed: new Map() };
      if (owner.roots.size >= 2 && !owner.roots.has(directory)) owner.roots.delete(owner.roots.keys().next().value!);
      owner.roots.set(directory, roots);
    }
    // Repeat realpath for each request so retargeting a symlink cannot reuse a cached grant.
    const file = await realpath(original);
    let allowed = roots.allowed.get(file);
    if (!allowed) {
      allowed = roots.folders.then(folders => folders.some(folder => isInsideFolder(folder, file)));
      if (roots.allowed.size >= MAX_CACHED_PATHS) roots.allowed.delete(roots.allowed.keys().next().value!);
      roots.allowed.set(file, allowed);
    }
    if (!await allowed || !(await lstat(file)).isFile() || owner.documentPath(id) !== documentPath) return { cancel: true };
    if (file === original) return {};
    // Chromium must open the path that passed containment, including on a cache hit.
    const canonical = pathToFileURL(file);
    canonical.search = url.search;
    canonical.hash = url.hash;
    return { redirectURL: canonical.href };
  }
}
