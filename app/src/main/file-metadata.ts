import { execFile } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

const run = promisify(execFile);
export function nativeFileHelper(): string {
  const here = path.dirname(fileURLToPath(import.meta.url));
  const executable = process.platform === "win32" ? "simplemd-helper.exe" : "simplemd-helper";
  const candidates = [
    path.join(process.resourcesPath ?? "", "native", executable),
    path.resolve(here, "../native/target/release", executable),
    path.resolve(here, "../../native/target/release", executable),
  ];
  const binary = candidates.find((candidate) => fs.existsSync(candidate));
  if (!binary) throw new Error("Build the native helper before saving: bun run build:native.");
  return binary;
}
export async function copyMetadata(source: string, target: string): Promise<void> {
  await run(nativeFileHelper(), ["--copy-metadata", source, target], { timeout: 5000, killSignal: "SIGKILL", maxBuffer: 64 * 1024 });
}

export async function exchangeFiles(source: string, target: string, metadata = false): Promise<{ exchanged: boolean; metadataCopyFailed: boolean }> {
  try {
    const { stdout } = await run(nativeFileHelper(), [metadata ? "--exchange-with-metadata" : "--exchange", source, target], { timeout: 5000, killSignal: "SIGKILL", maxBuffer: 64 * 1024 });
    return { exchanged: true, metadataCopyFailed: stdout.includes("METADATA_FAILED") };
  } catch (error) {
    if (error instanceof Error && "stderr" in error && typeof error.stderr === "string" && error.stderr.split("\n").some(line => line.startsWith("NOSWAP:"))) {
      return { exchanged: false, metadataCopyFailed: "stdout" in error && typeof error.stdout === "string" && error.stdout.includes("METADATA_FAILED") };
    }
    throw error;
  }
}

async function exclusiveRename(source: string, target: string): Promise<void> {
  try { await run(nativeFileHelper(), ["--move-no-replace", source, target], { timeout: 5000, maxBuffer: 64 * 1024 }); }
  catch (error) {
    if (error instanceof Error && "stderr" in error && typeof error.stderr === "string") {
      if (error.stderr.startsWith("NOEXCL:")) throw Object.assign(new Error(error.stderr, { cause: error }), { code: "NOEXCL" });
      if (error.stderr.startsWith("EXDEV:")) throw Object.assign(new Error(error.stderr, { cause: error }), { code: "EXDEV" });
      if (error.stderr.startsWith("EEXIST:")) throw Object.assign(new Error("The destination already exists.", { cause: error }), { code: "EEXIST" });
    }
    throw error;
  }
}

const coded = (error: unknown, codes: string[]) => error instanceof Error && "code" in error && codes.includes(String(error.code));
const sameEntry = (a: fs.Stats, b: fs.Stats | null) => !!b && a.dev === b.dev && a.ino === b.ino;

/**
 * Moves `source` to `target` only when nothing has that name. Each way of adding the name is
 * exclusive inside the kernel, so a file another program put there is never replaced.
 */
export async function renameNoReplace(source: string, target: string, io = { exclusive: exclusiveRename, link: fs.promises.link }): Promise<void> {
  try { await io.exclusive(source, target); return; }
  catch (error) {
    if (!coded(error, ["NOEXCL"])) throw error;
  }
  // The volume has no exclusive rename. A hard link also refuses an existing name, and it is the same file under a second name.
  const entry = await fs.promises.lstat(source);
  if (!entry.isFile()) throw Object.assign(new Error("This volume cannot move this item without the risk of replacing another one."), { code: "ENOTSUP" });
  try { await io.link(source, target); }
  catch (error) {
    if (!coded(error, ["EPERM", "ENOTSUP", "EOPNOTSUPP", "ENOSYS", "EMLINK"])) throw error;
    return copyExclusive(source, target, entry);
  }
  try { await fs.promises.unlink(source); }
  catch (error) {
    // The file now has both names. Take back the one this call added.
    if (sameEntry(entry, await fs.promises.lstat(target).catch(() => null))) await fs.promises.unlink(target).catch(() => {});
    throw error;
  }
}

/**
 * For volumes with neither an exclusive rename nor hard links: create the name exclusively and
 * write the bytes through that handle. Nothing is replaced. If another program takes the name or
 * writes to the new file meanwhile, its bytes stay and so does the source.
 */
async function copyExclusive(source: string, target: string, entry: fs.Stats): Promise<void> {
  const bytes = await fs.promises.readFile(source);
  const created = await fs.promises.open(target, "wx+", entry.mode & 0o7777);
  let identity: fs.Stats | undefined, foreign = false;
  try {
    identity = await created.stat();
    await created.writeFile(bytes);
    await created.utimes(entry.atime, entry.mtime);
    await created.sync();
    const check = Buffer.alloc(bytes.length + 1);
    let total = 0;
    while (total < check.length) {
      const { bytesRead } = await created.read(check, total, check.length - total, total);
      if (!bytesRead) break;
      total += bytesRead;
    }
    foreign = !check.subarray(0, total).equals(bytes) || !sameEntry(identity, await fs.promises.lstat(target).catch(() => null));
    if (foreign) throw Object.assign(new Error("The destination changed while it was being written."), { code: "EEXIST" });
    // A rename would have carried tags and other attributes along. Losing them must not fail the move.
    if (process.platform === "darwin") await copyMetadata(source, target).catch(() => {});
    await fs.promises.unlink(source);
  } catch (error) {
    // Remove only the file this call created, and only while it holds nothing but this call's bytes.
    if (identity && !foreign && sameEntry(identity, await fs.promises.lstat(target).catch(() => null))) await fs.promises.unlink(target).catch(() => {});
    throw error;
  } finally { await created.close().catch(() => {}); }
}
