import fs from "node:fs/promises";
import path from "node:path";
import { compareFileNames, locateFile, type FolderListing } from "../shared/folder-files.js";
import { markdownPath } from "../shared/open-quickly.js";

export const FOLDER_LIMITS = { entries: 20_000, files: 300, deadline: 2000, stalled: 2 };

type ReadNames = (folder: string, expired: () => boolean) => Promise<string[]>;

const readNames: ReadNames = async (folder, expired) => {
  const names: string[] = [];
  let seen = 0;
  for await (const entry of await fs.opendir(folder, { bufferSize: 256 })) {
    if (++seen > FOLDER_LIMITS.entries || expired()) break;
    // A link is listed without being followed, so one that leads to an unreachable volume cannot hold up the list.
    if (!entry.name.startsWith(".") && markdownPath(entry.name) && (entry.isFile() || entry.isSymbolicLink())) names.push(entry.name);
  }
  return names;
};

// A read of an unreachable volume can hold a file system thread for good, and saves need those threads.
// So a folder is never read twice at once, and after two hung reads no new one starts.
const reading = new Map<string, Promise<string[] | null>>();
const stalled = new Set<string>();

/**
 * The Markdown files in the folder of `file`, in Finder order.
 * Null when the folder cannot be read in time or at all, which is not the same as a folder with no files.
 */
export async function listFolderFiles(file: string, { read = readNames, deadline = FOLDER_LIMITS.deadline } = {}): Promise<FolderListing | null> {
  const folder = path.dirname(file);
  let expired = false;
  let pending = reading.get(folder);
  if (!pending) {
    if (stalled.size >= FOLDER_LIMITS.stalled) return null;
    pending = read(folder, () => expired)
      .catch((error: NodeJS.ErrnoException) => error.code === "ENOENT" || error.code === "ENOTDIR" ? [] : null)
      .finally(() => { reading.delete(folder); stalled.delete(folder); });
    reading.set(folder, pending);
  }
  let timer: NodeJS.Timeout | undefined;
  const names = await Promise.race([pending, new Promise<null>(resolve => {
    timer = setTimeout(() => { expired = true; stalled.add(folder); resolve(null); }, deadline);
  })]);
  clearTimeout(timer);
  if (!names) return null;
  const files = names.toSorted(compareFileNames).map(name => ({ name, path: path.join(folder, name) }));
  const more = Math.max(0, files.length - FOLDER_LIMITS.files);
  // A very large folder shows the stretch around the document, so next and previous still work.
  const start = more ? Math.min(more, Math.max(0, locateFile(files, path.basename(file)).at - FOLDER_LIMITS.files / 2)) : 0;
  return { folder: path.basename(folder) || folder, files: files.slice(start, start + FOLDER_LIMITS.files), more };
}
