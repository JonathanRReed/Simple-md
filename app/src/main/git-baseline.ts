import { perfMark } from "./perf.js";
import { git } from "./git-runner.js";
import fs from "node:fs/promises";
import path from "node:path";
import { readRegularFile } from "./files.js";

perfMark("git-module-loaded");

export type GitBaseline = { available: true; text: string } | { available: false; reason: string };
const MAX_GIT_BYTES = 25 * 1024 * 1024;


const baselines = new Map<string, { version: string; text: string }>();

async function gitVersion(file: string): Promise<string | undefined> {
  const metadata = (name: string) => readRegularFile(name, 4096, true).then(bytes => bytes.toString("utf8").trimEnd());
  const stamp = async (name: string) => {
    const stat = await fs.stat(name).catch(error => { if (error.code === "ENOENT") return null; throw error; });
    return stat ? [stat.dev, stat.ino, stat.uid, stat.size, stat.mtimeMs, stat.ctimeMs].join(":") : "";
  };
  try {
    for (let folder = path.dirname(file); ; folder = path.dirname(folder)) {
      const dotGit = path.join(folder, ".git");
      const marker = await fs.lstat(dotGit).catch(error => { if (error.code === "ENOENT") return null; throw error; });
      if (marker) {
        const location = marker.isFile() ? /^gitdir: (.+)$/.exec(await metadata(dotGit))?.[1] : undefined;
        if (!marker.isDirectory() && !location) return;
        const gitDir = location ? path.resolve(folder, location) : dotGit;
        const common = await metadata(path.join(gitDir, "commondir")).catch(error => {
          if (error.code === "ENOENT") return gitDir;
          throw error;
        });
        const commonDir = path.resolve(gitDir, common);
        if (await stamp(path.join(commonDir, "reftable"))) return;
        const head = await metadata(path.join(gitDir, "HEAD"));
        const ref = /^ref: (refs\/[\w./@+-]+)$/.exec(head)?.[1];
        if (head.startsWith("ref:") && (!ref || ref.includes(".."))) return;
        const stamps = await Promise.all([
          stamp(folder), stamp(gitDir), stamp(path.join(commonDir, "config")),
          stamp(path.join(commonDir, "packed-refs")),
          ref ? stamp(path.join(commonDir, ref)) : "",
          ref && gitDir !== commonDir ? stamp(path.join(gitDir, ref)) : "",
        ]);
        return JSON.stringify([gitDir, commonDir, head, stamps]);
      }
      if (folder === path.dirname(folder)) return;
    }
  } catch { return undefined; }
}

export async function readGitBaseline(file: string | null): Promise<GitBaseline> {
  if (!file) return { available: false, reason: "Save the file in a Git repository first." };
  try {
    const canonical = await fs.realpath(file);
    const previous = baselines.get(canonical);
    const version = await gitVersion(canonical);
    if (version !== undefined && version === previous?.version) return { available: true, text: previous.text };
    const baseline = await readHead(canonical);
    if (!baseline.available && baseline.reason === "Git did not respond within 2 seconds." && previous) {
      return { available: true, text: previous.text };
    }
    if (baseline.available && version !== undefined && version === await gitVersion(canonical)) {
      baselines.delete(canonical);
      baselines.set(canonical, { version, text: baseline.text });
      if (baselines.size > 64) baselines.delete(baselines.keys().next().value!);
      let bytes = 0;
      for (const [key, value] of [...baselines].reverse()) {
        bytes += value.text.length * 2;
        if (bytes > 32 * 1024 * 1024) baselines.delete(key);
      }
    } else if (!baseline.available) baselines.delete(canonical);
    return baseline;
  } catch { return { available: false, reason: "The file is unavailable." }; }
}

async function readHead(canonical: string): Promise<GitBaseline> {
  const unusable = (error: unknown): GitBaseline | undefined => {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") return { available: false, reason: "Git is unavailable." };
    if (error instanceof Error && /unknown option.*no-lazy-fetch/.test(error.message)) return { available: false, reason: "This Git version cannot safely read HEAD. Update Git to use change highlights." };
    if (error instanceof Error && /dubious ownership/i.test(error.message)) return { available: false, reason: "Git does not trust the owner of this repository." };
    if (error instanceof Error && "killed" in error && error.killed) return { available: false, reason: "Git did not respond within 2 seconds." };
    return undefined;
  };
  // The usual case costs one process. Git finds the repository from the file's own folder and reads the name
  // literally, relative to that folder. It refuses when the folder is outside the work tree or HEAD is missing,
  // and the output limit is the size limit. Any failure goes on to the steps below, which name the reason.
  try { return { available: true, text: await git(["show", `HEAD:./${path.basename(canonical)}`], path.dirname(canonical)) }; }
  catch (error) {
    const reason = unusable(error);
    if (reason) return reason;
  }
  let root: string;
  try { root = (await git(["rev-parse", "--show-toplevel"], path.dirname(canonical))).trimEnd(); }
  catch (error) { return unusable(error) ?? { available: false, reason: "This file is not in a Git repository." }; }
  const relative = path.relative(root, canonical);
  if (!relative || relative === ".." || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative)) return { available: false, reason: "This file is outside the Git repository." };
  try { await git(["rev-parse", "--verify", "HEAD"], root); }
  catch (error) { return unusable(error) ?? { available: false, reason: "This repository has no HEAD commit." }; }
  const literal = relative.split(path.sep).join("/");
  const object = `HEAD:${literal}`;
  let size: number;
  try { size = Number((await git(["cat-file", "-s", object], root)).trim()); }
  catch (error) {
    const reason = unusable(error);
    if (reason) return reason;
    try { await git(["--literal-pathspecs", "ls-files", "--error-unmatch", "--", literal], root); }
    catch (failure) { return unusable(failure) ?? { available: false, reason: "This file is untracked." }; }
    return { available: false, reason: "This file has no readable version in HEAD." };
  }
  if (!Number.isSafeInteger(size) || size < 0) return { available: false, reason: "Git returned an invalid object size." };
  if (size > MAX_GIT_BYTES) return { available: false, reason: "The HEAD version exceeds the 25 MB Git read limit." };
  try { return { available: true, text: await git(["show", object], root) }; }
  catch (error) {
    if (error instanceof Error && "killed" in error && error.killed) return { available: false, reason: "Git did not respond within 2 seconds." };
    if (error instanceof Error && "code" in error && error.code === "ERR_CHILD_PROCESS_STDIO_MAXBUFFER") return { available: false, reason: "The HEAD version exceeds the 25 MB Git read limit." };
    return { available: false, reason: "Git could not read the HEAD version." };
  }
}
