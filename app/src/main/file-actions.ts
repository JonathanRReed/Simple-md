import fs from "node:fs";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { readRegularFile, writeAtomic, FileConflictError } from "./files.js";
import { moveNoReplace } from "./file-metadata.js";
import { syncDirectory } from "./sync-directory.js";
import { siblingPath } from "./sibling-path.js";
import { git } from "./git-runner.js";

export function saveSuggestion(name: string, folder: string): string {
  return path.join(folder, path.extname(name) ? name : `${name}.md`);
}
export function duplicateSuggestion(file: string): string {
  const ext = path.extname(file);
  return path.join(path.dirname(file), `${path.basename(file, ext)} copy${ext}`);
}
export async function relativeGitPath(file: string): Promise<string | null> {
  try {
    const folder = await fs.promises.realpath(path.dirname(file));
    const root = (await git(["rev-parse", "--show-toplevel"], folder)).trimEnd();
    const relative = path.relative(root, path.join(folder, path.basename(file)));
    return relative && relative !== ".." && !relative.startsWith(`..${path.sep}`) && !path.isAbsolute(relative) ? relative : null;
  } catch { return null; }
}
export function hasRelativeResources(text: string): boolean {
  // Inline links/images, definitions and HTML resources. A warning may be conservative.
  return /(?:\]\(\s*<?|^\s*\[[^\]]+\]:\s*<?|\b(?:src|href)\s*=\s*["'])(?![a-z][a-z\d+.-]*:|\/|#|>|["']|\s)([^\s)>"']+)/im.test(text);
}
export type Destination = { kind: "absent" } | { kind: "existing"; bytes: Buffer; dev: number; ino: number; mtimeMs: number; ctimeMs: number };
export async function destinationState(file: string): Promise<Destination> {
  const stat = await fs.promises.lstat(file).catch((error: unknown) => {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") return null;
    throw error;
  });
  if (!stat) return { kind: "absent" };
  if (!stat.isFile()) throw new Error("Choose a regular file destination.");
  return { kind: "existing", bytes: await readRegularFile(file), dev: stat.dev, ino: stat.ino, mtimeMs: stat.mtimeMs, ctimeMs: stat.ctimeMs };
}
async function checkDestination(file: string, expected: Destination): Promise<void> {
  const latest = await destinationState(file);
  if (latest.kind !== expected.kind || latest.kind === "existing" && expected.kind === "existing" &&
      (latest.dev !== expected.dev || latest.ino !== expected.ino || latest.mtimeMs !== expected.mtimeMs || latest.ctimeMs !== expected.ctimeMs || !latest.bytes.equals(expected.bytes))) throw new FileConflictError();
}
export async function moveDocumentFile(source: string, target: string, text: string, rename = moveNoReplace): Promise<void> {
  if (source === target) return;
  const bytes = await readRegularFile(source);
  if (!bytes.equals(Buffer.from(text, "utf8"))) throw new FileConflictError();
  const stat = await fs.promises.lstat(source);
  if (stat.isSymbolicLink()) throw new Error("Move the original file instead of its symbolic link.");
  const destination = await fs.promises.lstat(target).catch((error: unknown) => {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") return null;
    throw error;
  });
  if (destination) {
    const occupied = "The destination already exists. Choose an unused name.";
    if (stat.dev !== destination.dev || stat.ino !== destination.ino) throw new Error(occupied);
    const name = path.basename(source), renamed = path.basename(target);
    const sameFolder = await fs.promises.realpath(path.dirname(source)) === await fs.promises.realpath(path.dirname(target));
    const entries = sameFolder ? await fs.promises.readdir(path.dirname(source)) : [];
    if (!sameFolder || name === renamed || name.toLowerCase() !== renamed.toLowerCase() || entries.includes(renamed)) throw new Error(occupied);
    // A case-insensitive filesystem names the same entry through both paths.
    const temporary = siblingPath(source, ".", `.${randomUUID()}.rename`);
    await rename(source, temporary);
    try { await rename(temporary, target); }
    catch (error) {
      try { await moveNoReplace(temporary, source); }
      catch (restoreError) { throw new Error(`Restore the original file from ${temporary}.`, { cause: restoreError }); }
      throw error;
    }
  } else {
    await rename(source, target);
    await syncDirectory(source);
  }
  await syncDirectory(target);
}

export async function duplicateDocumentFile(target: string, text: string, expected: Destination): Promise<void> {
  await checkDestination(target, expected);
  await writeAtomic(target, text, expected.kind === "existing" ? expected.bytes.toString("utf8") : null);
}

export async function copyRelativePath(file: string, copy: (value: string) => void, notice: (message: string) => void): Promise<void> {
  const relative = await relativeGitPath(file);
  if (relative) copy(relative);
  else notice("This file is not in a Git repository.");
}
