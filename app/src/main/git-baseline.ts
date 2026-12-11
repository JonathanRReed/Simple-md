import { perfMark } from "./perf.js";
import { git } from "./git-runner.js";
import { watch as watchFs, type FSWatcher } from "node:fs";
import fs from "node:fs/promises";
import path from "node:path";
import { readRegularFile } from "./files.js";

perfMark("git-module-loaded");

export type GitBaseline = { available: true; text: string } | { available: false; reason: string };
const MAX_GIT_BYTES = 25 * 1024 * 1024;
const HEAD_WATCH_DEBOUNCE_MS = 150;

const baselines = new Map<string, { version: string; text: string }>();

interface ResolvedGitDirs {
  folder: string;
  gitDir: string;
  commonDir: string;
}

const readGitMetadata = (name: string) =>
  readRegularFile(name, 4096, true).then(bytes => bytes.toString("utf8").trimEnd());

function parseSymbolicRef(head: string): string | undefined {
  const ref = /^ref: (refs\/[\w./@+-]+)$/.exec(head)?.[1];
  if (!ref || ref.includes("..")) return undefined;
  return ref;
}

async function resolveGitDirs(file: string): Promise<ResolvedGitDirs | undefined> {
  try {
    for (let folder = path.dirname(file); ; folder = path.dirname(folder)) {
      const dotGit = path.join(folder, ".git");
      const marker = await fs.lstat(dotGit).catch((error: NodeJS.ErrnoException) => {
        if (error.code === "ENOENT") return null;
        throw error;
      });
      if (marker) {
        const location = marker.isFile() ? /^gitdir: (.+)$/.exec(await readGitMetadata(dotGit))?.[1] : undefined;
        if (!marker.isDirectory() && !location) return undefined;
        const gitDir = location ? path.resolve(folder, location) : dotGit;
        const common = await readGitMetadata(path.join(gitDir, "commondir")).catch((error: NodeJS.ErrnoException) => {
          if (error.code === "ENOENT") return gitDir;
          throw error;
        });
        const commonDir = path.resolve(gitDir, common);
        return { folder, gitDir, commonDir };
      }
      if (folder === path.dirname(folder)) return undefined;
    }
  } catch {
    return undefined;
  }
}

async function gitVersion(file: string): Promise<string | undefined> {
  const stamp = async (name: string) => {
    const stat = await fs.stat(name).catch((error: NodeJS.ErrnoException) => {
      if (error.code === "ENOENT") return null;
      throw error;
    });
    return stat ? [stat.dev, stat.ino, stat.uid, stat.size, stat.mtimeMs, stat.ctimeMs].join(":") : "";
  };
  try {
    const dirs = await resolveGitDirs(file);
    if (!dirs) return undefined;
    const { folder, gitDir, commonDir } = dirs;
    if (await stamp(path.join(commonDir, "reftable"))) return undefined;
    const head = await readGitMetadata(path.join(gitDir, "HEAD"));
    const ref = parseSymbolicRef(head);
    if (head.startsWith("ref:") && !ref) return undefined;
    const stamps = await Promise.all([
      stamp(folder), stamp(gitDir), stamp(path.join(commonDir, "config")),
      stamp(path.join(commonDir, "packed-refs")),
      ref ? stamp(path.join(commonDir, ref)) : "",
      ref && gitDir !== commonDir ? stamp(path.join(gitDir, ref)) : "",
    ]);
    return JSON.stringify([gitDir, commonDir, head, stamps]);
  } catch { return undefined; }
}

async function findWatchableDir(
  targetFile: string,
  stopAt: string,
): Promise<{ dir: string; watchName: string; exact: boolean } | undefined> {
  let dir = path.dirname(targetFile);
  let watchName = path.basename(targetFile);
  let exact = true;
  for (;;) {
    const isDir = await fs.stat(dir).then(stat => stat.isDirectory(), () => false);
    if (isDir) return { dir, watchName, exact };
    if (dir === stopAt || dir === path.dirname(dir)) return undefined;
    watchName = path.basename(dir);
    dir = path.dirname(dir);
    exact = false;
  }
}

/**
 * Watches the enclosing Git repository's HEAD, packed-refs, and active symbolic ref file
 * using pure filesystem lookups (handling worktrees and submodules without spawning Git).
 * Re-attaches automatically when HEAD switches branches and debounces bursts.
 */
export async function watchGitHead(
  filePath: string,
  onChange: () => void,
  debounceMs = HEAD_WATCH_DEBOUNCE_MS,
): Promise<() => void> {
  const canonical = await fs.realpath(filePath).catch(() => filePath);
  const dirs = await resolveGitDirs(canonical);
  if (!dirs) return () => {};

  let disposed = false;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let gitDirWatcher: FSWatcher | undefined;
  let commonDirWatcher: FSWatcher | undefined;
  let refWatcher: FSWatcher | undefined;
  let refWatchKey: string | undefined;
  let worktreeRefWatcher: FSWatcher | undefined;
  let worktreeRefWatchKey: string | undefined;
  let reftableWatcher: FSWatcher | undefined;
  let syncSequence = 0;

  const closeWatcher = (watcher: FSWatcher | undefined) => {
    try { watcher?.close(); } catch { /* ignore */ }
  };

  const schedule = () => {
    if (disposed) return;
    clearTimeout(timer);
    timer = setTimeout(() => {
      timer = undefined;
      if (!disposed) onChange();
    }, debounceMs);
    timer.unref?.();
  };

  const openWatcher = (
    dir: string,
    filter: (name: string | null) => boolean,
    handler: () => void,
  ): FSWatcher | undefined => {
    try {
      const watcher = watchFs(dir, { persistent: false }, (_event, raw) => {
        if (disposed) return;
        const name = raw === null || raw === undefined ? null : String(raw);
        if (filter(name)) handler();
      });
      watcher.on("error", () => closeWatcher(watcher));
      return watcher;
    } catch {
      return undefined;
    }
  };

  const syncRefWatcher = async (): Promise<void> => {
    const seq = ++syncSequence;
    const head = await readGitMetadata(path.join(dirs.gitDir, "HEAD")).catch(() => "");
    if (disposed || seq !== syncSequence) return;
    const ref = parseSymbolicRef(head);

    if (!ref) {
      closeWatcher(refWatcher);
      refWatcher = undefined;
      refWatchKey = undefined;
      closeWatcher(worktreeRefWatcher);
      worktreeRefWatcher = undefined;
      worktreeRefWatchKey = undefined;
      return;
    }

    const commonTarget = await findWatchableDir(path.join(dirs.commonDir, ref), dirs.commonDir);
    if (disposed || seq !== syncSequence) return;
    const nextKey = commonTarget ? `${commonTarget.dir}\0${commonTarget.watchName}\0${commonTarget.exact ? "1" : "0"}` : undefined;
    if (nextKey !== refWatchKey) {
      closeWatcher(refWatcher);
      refWatcher = undefined;
      refWatchKey = nextKey;
      if (commonTarget) {
        refWatcher = openWatcher(
          commonTarget.dir,
          name => name === null || name === commonTarget.watchName,
          () => {
            if (!commonTarget.exact) void syncRefWatcher();
            schedule();
          },
        );
      }
    }

    if (dirs.gitDir !== dirs.commonDir) {
      const wtTarget = await findWatchableDir(path.join(dirs.gitDir, ref), dirs.gitDir);
      if (disposed || seq !== syncSequence) return;
      const nextWtKey = wtTarget ? `${wtTarget.dir}\0${wtTarget.watchName}\0${wtTarget.exact ? "1" : "0"}` : undefined;
      if (nextWtKey !== worktreeRefWatchKey) {
        closeWatcher(worktreeRefWatcher);
        worktreeRefWatcher = undefined;
        worktreeRefWatchKey = nextWtKey;
        if (wtTarget) {
          worktreeRefWatcher = openWatcher(
            wtTarget.dir,
            name => name === null || name === wtTarget.watchName,
            () => {
              if (!wtTarget.exact) void syncRefWatcher();
              schedule();
            },
          );
        }
      }
    }
  };

  const sameDir = dirs.gitDir === dirs.commonDir;
  gitDirWatcher = openWatcher(
    dirs.gitDir,
    name => name === null || name === "HEAD" || (sameDir && name === "packed-refs"),
    () => {
      void syncRefWatcher();
      schedule();
    },
  );
  if (!sameDir) {
    commonDirWatcher = openWatcher(
      dirs.commonDir,
      name => name === null || name === "packed-refs",
      () => { schedule(); },
    );
  }
  const reftableDir = path.join(dirs.commonDir, "reftable");
  if (await fs.stat(reftableDir).then(stat => stat.isDirectory(), () => false)) {
    if (!disposed) {
      reftableWatcher = openWatcher(reftableDir, () => true, () => { schedule(); });
    }
  }
  await syncRefWatcher();

  return () => {
    if (disposed) return;
    disposed = true;
    clearTimeout(timer);
    timer = undefined;
    closeWatcher(gitDirWatcher);
    closeWatcher(commonDirWatcher);
    closeWatcher(refWatcher);
    closeWatcher(worktreeRefWatcher);
    closeWatcher(reftableWatcher);
    gitDirWatcher = undefined;
    commonDirWatcher = undefined;
    refWatcher = undefined;
    worktreeRefWatcher = undefined;
    reftableWatcher = undefined;
  };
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
