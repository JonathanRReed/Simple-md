import { lstat, realpath } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import type { Session, WebContents } from "electron";
import { resourceDocumentId } from "../shared/document-resource-url.js";
import type { DocumentId } from "../shared/types.js";
import { isInsideFolder, resourceRoots } from "./document-urls.js";

type DocumentPath = (id: DocumentId) => string | null | undefined;

export class DocumentResourcePolicy {
  private readonly windows = new Map<number, DocumentPath>();
  constructor(private readonly rendererDirectory: string, private readonly remoteImages: () => boolean) {}

  track(contents: WebContents, documentPath: DocumentPath): void {
    const id = contents.id;
    this.windows.set(id, documentPath);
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

  private async local(value: string, owner: DocumentPath): Promise<{ cancel?: boolean; redirectURL?: string }> {
    const url = new URL(value);
    const original = fileURLToPath(url);
    if (isInsideFolder(this.rendererDirectory, original)) return {};
    const id = resourceDocumentId(url);
    const documentPath = id === undefined ? null : owner(id);
    if (id === undefined || !documentPath) return { cancel: true };
    const file = await realpath(original);
    if (!(await lstat(file)).isFile()) return { cancel: true };
    // Discover grants after resolving the request so a cached project root cannot outlive a change on disk.
    const roots = await resourceRoots(path.dirname(documentPath));
    if (owner(id) !== documentPath || !roots.some(folder => isInsideFolder(folder, file))) return { cancel: true };
    if (file === original) return {};
    // Chromium must open the path that passed containment.
    const canonical = pathToFileURL(file);
    canonical.search = url.search;
    canonical.hash = url.hash;
    return { redirectURL: canonical.href };
  }
}
