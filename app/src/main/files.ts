import { ENCODING_NOTICE } from "../shared/types.js";
import fs from "node:fs";
import { syncDirectory } from "./sync-directory.js";
import { siblingPath } from "./sibling-path.js";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { execFile } from "node:child_process";
import { copyMetadata, exchangeFiles, renameNoReplace } from "./file-metadata.js";

export const MARKDOWN_EXT = new Set([".md", ".markdown", ".mdown", ".mkd", ".mdx", ".txt"]);
export const isMarkdown = (p: string) => MARKDOWN_EXT.has(path.extname(p).toLowerCase());

export class FileConflictError extends Error {
  constructor(readonly recoveryPath?: string) {
    super("The file changed on disk. Use the disk version or choose Keep mine before saving." + (recoveryPath ? ` Another version was kept at ${recoveryPath}.` : ""));
  }
}

export { ENCODING_NOTICE };

export class FileEncodingError extends Error {
  constructor() { super(ENCODING_NOTICE); }
}

export function decodeDocument(bytes: Uint8Array): { text: string; readOnlyReason?: string } {
  try {
    // NULs also catch BOM-less UTF-16 that otherwise looks like valid UTF-8.
    if (bytes.includes(0)) throw new FileEncodingError();
    return { text: new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes) };
  } catch {
    return { text: new TextDecoder("utf-8", { ignoreBOM: true }).decode(bytes), readOnlyReason: ENCODING_NOTICE };
  }
}

// The 20 MB rendering gate fits below this hard read limit.
export const MAX_DOCUMENT_BYTES = 64 * 1024 * 1024;
export const READ_ONLY_NOTICE = "This file is locked or not writable.";
export const FOLDER_READ_ONLY_NOTICE = "This folder is not writable. Use Save As to save a copy.";
const HARD_LINK_NOTICE = "This file has other hard links. Use Save As to keep them intact.";

export async function documentPermissions(file: string): Promise<string | undefined> {
  const access = (name: string, mode: number) => fs.promises.access(name, mode).then(() => true, () => false);
  if (!await access(file, fs.constants.W_OK)) return READ_ONLY_NOTICE;
  if (!await access(path.dirname(file), fs.constants.W_OK | fs.constants.X_OK)) return FOLDER_READ_ONLY_NOTICE;
}

let macMounts: { expires: number; entries: Promise<{ folder: string; local: boolean }[]> } | undefined;
export function refreshMountedVolumes(): void { macMounts = undefined; }

export async function needsFilePolling(file: string): Promise<boolean> {
  if (process.platform === "win32") return true;
  if (process.platform === "darwin") {
    if (!macMounts || macMounts.expires <= Date.now()) {
      const entries = new Promise<{ folder: string; local: boolean }[]>(resolve => execFile(
        "/sbin/mount", [], { timeout: 1000, maxBuffer: 1024 * 1024 },
        (error, stdout) => resolve(error ? [] : stdout.split("\n").flatMap(line => {
          const item = /^.*? on (.*) \(([^()]*)\)$/.exec(line);
          return item ? [{ folder: item[1]!, local: item[2]!.split(", ").includes("local") }] : [];
        }).sort((a, b) => b.folder.length - a.folder.length)),
      ));
      macMounts = { entries, expires: Date.now() + 30_000 };
    }
    const mount = (await macMounts.entries).find(({ folder }) =>
      file === folder || file.startsWith(folder === "/" ? folder : folder + "/"));
    return !mount?.local;
  }
  const stat = await fs.promises.statfs(file).catch(() => null);
  // NFS, SMB, SSHFS/FUSE, 9P and AFS. Where the type is unknown, a visible file is polled.
  return !stat || [0, 0x6969, 0x517b, 0xff534d42, 0xfe534d42, 0x73757245, 0x65735546, 0x01021997, 0x5346414f].includes(stat.type >>> 0);
}

export class FileChangedDuringReadError extends Error {
  constructor() { super("This file keeps changing. Try again."); }
}

function sameFile(a: fs.Stats, b: fs.Stats): boolean {
  return a.dev === b.dev && a.ino === b.ino && a.size === b.size && a.mtimeMs === b.mtimeMs && a.ctimeMs === b.ctimeMs;
}

/**
 * Names one version of a file from `stat` alone. Two equal signatures mean the same bytes.
 * Volumes whose timestamps stop at whole milliseconds or seconds cannot tell two quick writes of
 * one size apart, so they get no signature and are always read.
 */
export function fileSignature(stat: fs.Stats | null): string | undefined {
  if (!stat || (stat.mtimeMs % 1 === 0 && stat.ctimeMs % 1 === 0)) return undefined;
  return `${stat.dev}:${stat.ino}:${stat.size}:${stat.mtimeMs}:${stat.ctimeMs}`;
}

/** True only when the file provably still holds the bytes that produced `signature`. */
export async function unchangedSince(file: string, signature: string | undefined): Promise<boolean> {
  return signature !== undefined && fileSignature(await fs.promises.stat(file).catch(() => null)) === signature;
}

export async function readStableFile(file: string, maxBytes = MAX_DOCUMENT_BYTES, noFollow = false): Promise<{ bytes: Buffer; stat: fs.Stats }> {
  for (let attempt = 0; attempt < 3; attempt++) {
    const handle = await fs.promises.open(file, fs.constants.O_RDONLY | fs.constants.O_NONBLOCK | (noFollow ? fs.constants.O_NOFOLLOW : 0));
    try {
      const stat = await handle.stat();
      if (stat.isDirectory()) throw Object.assign(new Error("Cannot open a directory. Choose a text file."), { code: "EISDIR" });
      if (!stat.isFile()) throw new Error("Only regular files can be opened.");
      if (stat.size > maxBytes) throw new Error(`File exceeds the ${maxBytes / 1024 / 1024} MB read limit.`);
      // One buffer sized from stat, with one spare byte so growth during the read is noticed.
      const buffer = Buffer.allocUnsafe(stat.size + 1);
      let total = 0;
      while (total < buffer.length) {
        const { bytesRead } = await handle.read(buffer, total, buffer.length - total, null);
        if (!bytesRead) break;
        total += bytesRead;
      }
      const after = await handle.stat();
      const named = await fs.promises.stat(file).catch((err: unknown) => {
        if (err instanceof Error && "code" in err && err.code === "ENOENT") return null;
        throw err;
      });
      if (named && total === stat.size && sameFile(stat, after) && sameFile(after, named)) return { bytes: buffer.subarray(0, total), stat };
    } finally { await handle.close(); }
  }
  throw new FileChangedDuringReadError();
}

export async function readRegularFile(file: string, maxBytes = MAX_DOCUMENT_BYTES, noFollow = false): Promise<Buffer> {
  return (await readStableFile(file, maxBytes, noFollow)).bytes;
}

export async function readDocument(file: string): Promise<{ text: string; readOnlyReason?: string; signature?: string }> {
  const { bytes, stat } = await readStableFile(file);
  const doc = { ...decodeDocument(bytes), signature: fileSignature(stat) };
  if (doc.readOnlyReason) return doc;
  return { ...doc, readOnlyReason: await documentPermissions(file) };
}

/**
 * `readDocument` without waiting, for the file named at launch: the event loop does not turn
 * again until the window is on screen. It looks once. Undefined when the file is larger than
 * `maxBytes` or changed while it was read, so the ordinary read decides what the user is told.
 */
export function readDocumentSync(file: string, maxBytes: number): { text: string; readOnlyReason?: string; signature?: string; stat: fs.Stats } | undefined {
  const fd = fs.openSync(file, fs.constants.O_RDONLY | fs.constants.O_NONBLOCK);
  let bytes: Buffer;
  let stat: fs.Stats;
  try {
    stat = fs.fstatSync(fd);
    if (!stat.isFile() || stat.size > maxBytes) return undefined;
    const buffer = Buffer.allocUnsafe(stat.size + 1);
    let total = 0;
    while (total < buffer.length) {
      const bytesRead = fs.readSync(fd, buffer, total, buffer.length - total, null);
      if (!bytesRead) break;
      total += bytesRead;
    }
    const named = fs.statSync(file, { throwIfNoEntry: false });
    if (!named || total !== stat.size || !sameFile(stat, fs.fstatSync(fd)) || !sameFile(stat, named)) return undefined;
    bytes = buffer.subarray(0, total);
  } finally { fs.closeSync(fd); }
  const doc = { ...decodeDocument(bytes), signature: fileSignature(stat), stat };
  if (doc.readOnlyReason) return doc;
  try { fs.accessSync(file, fs.constants.W_OK); }
  catch { return { ...doc, readOnlyReason: READ_ONLY_NOTICE }; }
  try { fs.accessSync(path.dirname(file), fs.constants.W_OK | fs.constants.X_OK); }
  catch { return { ...doc, readOnlyReason: FOLDER_READ_ONLY_NOTICE }; }
  return doc;
}

export async function readDiskText(file: string): Promise<string | null> {
  try {
    const doc = await readDocument(file);
    if (doc.readOnlyReason) throw new Error(doc.readOnlyReason);
    return doc.text;
  } catch (err) {
    if (err instanceof Error && "code" in err && err.code === "ENOENT") return null;
    throw err;
  }
}

export async function writeAtomic(file: string, text: string, expectedText?: string | null,
  options: { signature?: string; resolvedPath?: string; signal?: AbortSignal } = {},
): Promise<{ metadataCopyFailed: boolean; signature?: string }> {
  let metadataCopyFailed = false;
  const entry = await fs.promises.lstat(file).catch((err: unknown) => {
    if (err instanceof Error && "code" in err && err.code === "ENOENT") return null;
    throw err;
  });
  const resolveTarget = entry && (entry.isSymbolicLink() || options.resolvedPath !== undefined);
  // A missing file reached through an alias is recreated in the folder the alias names.
  const target = resolveTarget ? await fs.promises.realpath(file)
    : options.resolvedPath ? path.join(await fs.promises.realpath(path.dirname(file)), path.basename(file)) : file;
  if (options.resolvedPath && target !== options.resolvedPath) throw new FileConflictError();
  const stat = entry?.isSymbolicLink() ? await fs.promises.stat(target) : entry;
  if (stat && stat.nlink > 1) throw new Error(HARD_LINK_NOTICE);
  const tmp = siblingPath(target, ".", `.${randomUUID()}.tmp`);
  const written = Buffer.from(text, "utf8");
  let displaced = false;
  try {
    // Reject encoded/binary files even if the caller did not supply a disk revision.
    const canSkipRead = process.platform !== "win32" && typeof expectedText === "string" &&
      options.signature !== undefined && fileSignature(stat) === options.signature;
    const baseline = canSkipRead ? expectedText : stat ? await readDiskText(target) : null;
    const expected = expectedText === undefined ? baseline : expectedText;
    if (expectedText !== undefined && baseline !== expectedText) throw new FileConflictError();
    const canExchange = !!stat && expected !== null && process.platform !== "win32";
    options.signal?.throwIfAborted();
    const handle = await fs.promises.open(tmp, "wx", stat ? stat.mode & 0o0777 : 0o666);
    try {
      await handle.truncate(0);
      await handle.writeFile(text, "utf8");
      if (stat) await handle.chmod(stat.mode & 0o0777);
      // The combined macOS helper fsyncs data and copied metadata together,
      // before exchange. Avoid two durable flushes for the same save.
      if (!(canExchange && process.platform === "darwin")) await handle.sync();
    } finally {
      await handle.close();
    }
    const staged = await fs.promises.stat(tmp);
    for (let attempt = 0; ; attempt++) {
      if (resolveTarget && (await fs.promises.realpath(file)) !== target) throw new FileConflictError();
      if (!entry?.isSymbolicLink()) {
        const latest = await fs.promises.lstat(file).catch((err: unknown) => {
          if (err instanceof Error && "code" in err && err.code === "ENOENT") return null;
          throw err;
        });
        if (latest?.isSymbolicLink()) throw new FileConflictError();
        if (latest && latest.nlink > 1) throw new Error(HARD_LINK_NOTICE);
      }
      // Exchange checks the displaced revision itself; only rename needs a
      // second read here. Unsupported exchanges also recheck before falling back.
      if (!canExchange && expectedText !== undefined && (await readDiskText(target)) !== expectedText) throw new FileConflictError();
      options.signal?.throwIfAborted();
      try {
        if (canExchange) {
          // Even a killed helper may have completed the exchange. Until verified,
          // the temp file may contain the only copy of another program's bytes.
          displaced = true;
          const result = await exchangeFiles(tmp, target, process.platform === "darwin").catch(async (failure: unknown) => {
            // The helper could not run, timed out or was refused. What the temporary file
            // now holds says whether the exchange happened, so a helper failure costs
            // file tags at most, never the save — and a post-swap failure over a foreign
            // write still flows into the normal rollback path below.
            const held = await readRegularFile(tmp, MAX_DOCUMENT_BYTES, true).catch(() => null);
            if (held?.equals(written)) {
              const lostMetadata = process.platform === "darwin" && await copyMetadata(target, tmp).then(() => false, () => true);
              const pending = await fs.promises.open(tmp, "r+");
              try { await pending.sync(); } finally { await pending.close(); }
              return { exchanged: false, metadataCopyFailed: lostMetadata };
            }
            if (held !== null) return { exchanged: true, metadataCopyFailed: false };
            const current = await fs.promises.lstat(tmp).catch(() => null);
            if (current && (current.dev !== staged.dev || current.ino !== staged.ino)) return { exchanged: true, metadataCopyFailed: false };
            throw failure;
          });
          metadataCopyFailed = result.metadataCopyFailed;
          if (metadataCopyFailed) console.error("simplemd: could not preserve file metadata");
          if (result.exchanged) {
            const old = await fs.promises.lstat(tmp).catch(() => null);
            const bytes = old?.isFile() ? await readRegularFile(tmp, MAX_DOCUMENT_BYTES, true).catch(() => null) : null;
            if (old?.nlink === 1 && bytes?.equals(Buffer.from(expected, "utf8"))) {
              try {
                await fs.promises.unlink(tmp);
                displaced = false;
                break;
              } catch {
                // Publication cannot finish cleanly. Restore before reporting it.
              }
            }
            if (!(await exchangeFiles(tmp, target)).exchanged) throw new Error("Could not restore the displaced file.");
            const returned = await readRegularFile(tmp, MAX_DOCUMENT_BYTES, true).catch(() => null);
            if (!returned) throw new FileConflictError(await keepForRecovery(tmp, target));
            if (returned.equals(written)) {
              await fs.promises.unlink(tmp);
              displaced = false;
              await syncDirectory(target);
              throw new FileConflictError();
            }
            // A second writer replaced our published file before rollback.
            // Put that newer version back and retain everything else as a sibling.
            if (!(await exchangeFiles(tmp, target)).exchanged) throw new Error("Could not restore the newer file.");
            const recovery = siblingPath(target, "", `.simplemd-conflict-${randomUUID()}`);
            await renameNoReplace(tmp, recovery);
            displaced = false;
            await syncDirectory(target);
            throw new FileConflictError(recovery);
          }
          displaced = false;
          // Unsupported volumes retain the comparison immediately before rename.
          if ((await readDiskText(target)) !== expected) throw new FileConflictError();
          if ((await fs.promises.lstat(target)).nlink > 1) throw new Error(HARD_LINK_NOTICE);
        }
        options.signal?.throwIfAborted();
        if (expectedText === null) {
          // Exclusive publication prevents a new draft from replacing a file that
          // appeared between the revision check and publication.
          await renameNoReplace(tmp, target);
        } else await fs.promises.rename(tmp, target);
        break;
      }
      catch (err) {
        // Windows can hold the destination briefly during concurrent renames.
        // Recheck the disk revision and symlinks after each bounded delay.
        if (process.platform !== "win32" || attempt >= 5 || !(err instanceof Error && "code" in err && ["EPERM", "EACCES", "EBUSY"].includes(String(err.code)))) throw err;
        await new Promise(resolve => setTimeout(resolve, 10 * 2 ** attempt));
      }
    }
    const published = await fs.promises.stat(target).catch(() => null);
    const signature = published && published.dev === staged.dev && published.ino === staged.ino &&
      published.size === staged.size && published.mtimeMs === staged.mtimeMs ? fileSignature(published) : undefined;
    await syncDirectory(target);
    return { metadataCopyFailed, signature };
  } catch (err) {
    if (displaced) {
      // Do not assume that an unsuccessful helper invocation did not publish.
      // Keep unknown bytes, including unreadable files, for manual recovery.
      const bytes = await readRegularFile(tmp, MAX_DOCUMENT_BYTES, true).catch(() => null);
      if (!bytes?.equals(written)) throw new FileConflictError(await keepForRecovery(tmp, target));
    }
    await fs.promises.rm(tmp, { force: true }).catch(() => {});
    throw err;
  }
}

/** Gives bytes that cannot be accounted for a visible name beside the document, so they are not lost in a hidden file. */
async function keepForRecovery(tmp: string, target: string): Promise<string> {
  const recovery = siblingPath(target, "", `.simplemd-conflict-${randomUUID()}`);
  return renameNoReplace(tmp, recovery).then(() => recovery, () => tmp);
}

export interface DocumentWatcher {
  close(): void;
  /** Also watches the file itself, because a program that keeps it open while writing sends its folder nothing until it closes. Calling it again follows whichever file now has the name. */
  follow(on: boolean): void;
  /** True while the file-level watcher handle is actually attached. Undefined on test doubles. */
  readonly attached?: boolean;
}

export interface WatchOptions {
  /** Called shortly after any event in the folder. Something may have changed, and one stat can tell. */
  hint?: () => void;
  lead?: number;
  /** A folder watch stopped working. The caller decides when to start another. */
  failed?: (error: unknown) => void;
  /** The already-resolved path, when the caller is watching a symlink. */
  resolved?: string;
  renamed?: (file?: string) => void;
}

// Events carry the name as the volume stores it, which can differ from the opened path in case and Unicode form.
const foldName = (name: string) => name.normalize("NFC").toLowerCase();

export function watchDocument(file: string, changed: () => void, delay = 80, options: WatchOptions = {}): DocumentWatcher {
  const targets = new Set([path.resolve(file)]);
  try {
    targets.add(options.resolved ?? fs.realpathSync.native(file));
  } catch {
    // The directory watcher also handles a file recreated after deletion.
  }
  let timer: NodeJS.Timeout | undefined;
  let leading: NodeJS.Timeout | undefined;
  let followed: fs.FSWatcher | undefined;
  const hint = () => {
    if (options.hint) leading ??= setTimeout(() => { leading = undefined; options.hint?.(); }, options.lead ?? 10);
  };
  const watchers: fs.FSWatcher[] = [];
  const close = () => {
    clearTimeout(timer); clearTimeout(leading);
    for (const watcher of watchers.splice(0)) watcher.close();
    followed?.close(); followed = undefined;
  };
  const byDirectory = new Map<string, Set<string>>();
  for (const target of targets) {
    const dir = path.dirname(target);
    let names = byDirectory.get(dir);
    if (!names) { names = new Set(); byDirectory.set(dir, names); }
    names.add(foldName(path.basename(target)));
  }
  try {
    for (const [dir, names] of byDirectory) {
      const watcher = fs.watch(dir, (event, changedName) => {
        if (event === "rename") options.renamed?.(changedName === null ? undefined : path.join(dir, String(changedName)));
        if (changedName !== null && !names.has(foldName(String(changedName)))) return;
        hint();
        clearTimeout(timer);
        timer = setTimeout(changed, delay);
      });
      watchers.push(watcher);
      watcher.on("error", (error) => options.failed?.(error));
    }
  } catch (error) { close(); throw error; }
  return {
    close,
    get attached() { return followed !== undefined; },
    follow(on) {
      followed?.close(); followed = undefined;
      if (!on) return;
      try {
        const watcher = fs.watch(file, hint);
        followed = watcher;
        watcher.on("error", () => { watcher.close(); if (followed === watcher) followed = undefined; });
      } catch {
        // A missing file is reported through its folder.
      }
    },
  };
}

// Kept as the existing import point for callers and byte-level tests.
export { saveDocumentImage as saveImageNextTo } from "./image-store.js";
