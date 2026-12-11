import fs from "node:fs/promises";
import path from "node:path";
import { compareFileNames, locateFile, type FolderListing } from "../shared/folder-files.js";
import { markdownPath } from "../shared/open-quickly.js";

export const FOLDER_LIMITS = { entries: 20_000, files: 300, deadline: 2000, reads: 2 };

export type FolderFilesListing = FolderListing;
export type FolderFilesResult =
  | { kind: "ok"; listing: FolderFilesListing }
  | { kind: "empty" }
  | { kind: "too-large" }
  | { kind: "timeout" }
  | { kind: "error" };

type ReadNames = (folder: string) => Promise<string[] | null>;
type ScanOutcome =
  | { kind: "names"; names: string[] }
  | { kind: "too-large" }
  | { kind: "error" };

const readNamesDetailed = async (folder: string): Promise<ScanOutcome> => {
  try {
    const names: string[] = [];
    let seen = 0;
    for await (const entry of await fs.opendir(folder, { bufferSize: 256 })) {
      // Too big to list. A part of it would show wrong neighbors and a wrong count.
      if (++seen > FOLDER_LIMITS.entries) return { kind: "too-large" };
      // A link is listed without being followed, so one that leads to an unreachable volume cannot hold up the list.
      if (!entry.name.startsWith(".") && markdownPath(entry.name) && (entry.isFile() || entry.isSymbolicLink())) names.push(entry.name);
    }
    return { kind: "names", names };
  } catch (error) {
    const code = (error as NodeJS.ErrnoException | undefined)?.code;
    if (code === "ENOENT" || code === "ENOTDIR") return { kind: "names", names: [] };
    return { kind: "error" };
  }
};

const runCustomRead = (read: ReadNames, folder: string): Promise<ScanOutcome> =>
  read(folder).then(
    (names): ScanOutcome => (names === null ? { kind: "too-large" } : { kind: "names", names }),
    (error: NodeJS.ErrnoException): ScanOutcome =>
      error?.code === "ENOENT" || error?.code === "ENOTDIR" ? { kind: "names", names: [] } : { kind: "error" },
  );

// A read of an unreachable volume can hold a file system thread for good, and saves need those threads.
// So a folder is never read twice at once, and no more than two folders are read at a time.
const reading = new Map<string, { promise: Promise<ScanOutcome>; stale: boolean }>();

/** Marks any in-flight scan of `folder` stale so callers after a folder change wait for a fresh read. */
export function invalidateFolderFiles(folder: string): void {
  const entry = reading.get(folder);
  if (entry) entry.stale = true;
}

/**
 * The Markdown files in the folder of `file`, in Finder order, with truthful failure reasons
 * distinguishing empty folders from oversized folders, timed-out scans, and read errors.
 */
export async function listFolderFilesDetailed(
  file: string,
  { read, deadline = FOLDER_LIMITS.deadline }: { read?: ReadNames; deadline?: number } = {},
): Promise<FolderFilesResult> {
  const folder = path.dirname(file);
  const started = Date.now();
  let outcome: ScanOutcome | { kind: "timeout" };
  for (;;) {
    let entry = reading.get(folder);
    if (entry?.stale) {
      const remaining = deadline - (Date.now() - started);
      if (remaining <= 0) return { kind: "timeout" };
      let waitTimer: NodeJS.Timeout | undefined;
      const settled = await Promise.race([
        entry.promise.then(() => true),
        new Promise<false>(resolve => { waitTimer = setTimeout(() => resolve(false), remaining); }),
      ]);
      clearTimeout(waitTimer);
      if (!settled) return { kind: "timeout" };
      continue;
    }
    if (!entry) {
      if (reading.size >= FOLDER_LIMITS.reads) return { kind: "error" };
      const current: { promise: Promise<ScanOutcome>; stale: boolean } = {
        stale: false,
        promise: (read ? runCustomRead(read, folder) : readNamesDetailed(folder))
          .finally(() => { if (reading.get(folder) === current) reading.delete(folder); }),
      };
      reading.set(folder, current);
      entry = current;
    }
    const remaining = deadline - (Date.now() - started);
    if (remaining <= 0) return { kind: "timeout" };
    let timer: NodeJS.Timeout | undefined;
    outcome = await Promise.race([entry.promise, new Promise<{ kind: "timeout" }>(resolve => {
      timer = setTimeout(() => resolve({ kind: "timeout" }), remaining);
    })]);
    clearTimeout(timer);
    if (outcome.kind !== "names") return outcome;
    if (!entry.stale) break;
  }
  const files = outcome.names.toSorted(compareFileNames).map(name => ({ name, path: path.join(folder, name) }));
  if (files.length === 0) return { kind: "empty" };
  const more = Math.max(0, files.length - FOLDER_LIMITS.files);
  // A very large folder shows the stretch around the document, so next and previous still work.
  const start = more ? Math.min(more, Math.max(0, locateFile(files, path.basename(file)).at - FOLDER_LIMITS.files / 2)) : 0;
  return {
    kind: "ok",
    listing: { folder: path.basename(folder) || folder, files: files.slice(start, start + FOLDER_LIMITS.files), more },
  };
}

/**
 * The Markdown files in the folder of `file`, in Finder order.
 * Null when the folder cannot be read in time or at all, which is not the same as a folder with no files.
 */
export async function listFolderFiles(
  file: string,
  options: { read?: ReadNames; deadline?: number } = {},
): Promise<FolderListing | null> {
  const result = await listFolderFilesDetailed(file, options);
  if (result.kind === "ok") return result.listing;
  if (result.kind === "empty") {
    const folder = path.dirname(file);
    return { folder: path.basename(folder) || folder, files: [], more: 0 };
  }
  return null;
}
