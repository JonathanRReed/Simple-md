import { lstat, realpath } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import type { Session, WebContents } from "electron";
import { isInsideFolder, resourceRoots } from "./document-urls.js";

const ROOT_TTL_MS = 2_000;
const MAX_CACHED_PATHS = 512;

interface Roots {
  directories: string[];
  expires: number;
  folders: Promise<string[][]>;
  allowed: Map<string, Promise<boolean>>;
}

interface ResourceWindow {
  paths: () => (string | null | undefined)[];
  roots?: Roots;
}

export class DocumentResourcePolicy {
  private readonly windows = new Map<number, ResourceWindow>();
  constructor(private readonly rendererDirectory: string, private readonly remoteImages: () => boolean) {}

  track(contents: WebContents, paths: ResourceWindow["paths"]): void {
    const id = contents.id;
    this.windows.set(id, { paths });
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

  private directories(owner: ResourceWindow): string[] {
    return [...new Set(owner.paths().flatMap(file => file ? [path.dirname(file)] : []))].sort();
  }

  private sameDirectories(directories: string[], roots: Roots): boolean {
    return directories.length === roots.directories.length && directories.every((folder, i) => folder === roots.directories[i]);
  }

  private async local(value: string, owner: ResourceWindow): Promise<{ cancel?: boolean; redirectURL?: string }> {
    const url = new URL(value);
    const original = fileURLToPath(url);
    if (isInsideFolder(this.rendererDirectory, original)) return {};
    const directories = this.directories(owner);
    if (!directories.length) return { cancel: true };
    if (!owner.roots || !this.sameDirectories(directories, owner.roots) || Date.now() >= owner.roots.expires) {
      owner.roots = {
        directories, expires: Date.now() + ROOT_TTL_MS,
        folders: Promise.all(directories.map(resourceRoots)), allowed: new Map(),
      };
    }
    const roots = owner.roots;
    // Repeat realpath for each request so retargeting a symlink cannot reuse a cached grant.
    const file = await realpath(original);
    let allowed = roots.allowed.get(file);
    if (!allowed) {
      allowed = roots.folders.then(folders => folders.some(group => group.some(folder => isInsideFolder(folder, file))));
      if (roots.allowed.size >= MAX_CACHED_PATHS) roots.allowed.delete(roots.allowed.keys().next().value!);
      roots.allowed.set(file, allowed);
    }
    if (!await allowed || !(await lstat(file)).isFile() || !this.sameDirectories(this.directories(owner), roots)) return { cancel: true };
    if (file === original) return {};
    // Chromium must open the path that passed containment, including on a cache hit.
    const canonical = pathToFileURL(file);
    canonical.search = url.search;
    canonical.hash = url.hash;
    return { redirectURL: canonical.href };
  }
}
