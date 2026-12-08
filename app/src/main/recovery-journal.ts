import { randomUUID } from "node:crypto";
import fs from "node:fs/promises";
import path from "node:path";
import { syncDirectory } from "./sync-directory.js";

interface Draft { name: string; text: string }
interface Entry { draft?: Draft; timer?: ReturnType<typeof setTimeout> }
type RecoveredDraft = Draft & { file: string };

export class RecoveryJournal {
  private readonly directory: string;
  private readonly run = randomUUID();
  private readonly entries = new Map<number, Entry>();
  private writes = Promise.resolve();
  private readonly failedWrites = new Set<number>();
  private readonly stored = new Set<number>();

  constructor(userData: string, private readonly failed: (error: unknown) => void, private readonly delay = 2000) {
    this.directory = path.join(userData, "recovery");
  }

  update(id: number, draft: Draft | undefined): void {
    const entry = this.entries.get(id) ?? {};
    this.entries.set(id, entry);
    entry.draft = draft;
    if (!draft) this.write(id, entry);
    else if (!entry.timer) entry.timer = setTimeout(() => this.write(id, entry), this.delay);
  }

  private write(id: number, entry: Entry): void {
    clearTimeout(entry.timer);
    this.entries.delete(id);
    const draft = entry.draft;
    if (!draft && !this.stored.delete(id)) return;
    if (draft) this.stored.add(id);
    const file = path.join(this.directory, `${this.run}-${id}.json`);
    this.writes = this.writes.then(async () => {
      if (!draft) {
        await fs.unlink(file).then(() => syncDirectory(file), error => {
          if (error.code !== "ENOENT") throw error;
        });
        return;
      }
      await fs.mkdir(this.directory, { recursive: true, mode: 0o700 });
      const temporary = file + ".tmp";
      try {
        await fs.writeFile(temporary, JSON.stringify(draft), { flag: "wx", mode: 0o600, flush: true });
        await fs.rename(temporary, file);
        await syncDirectory(file);
      } finally { await fs.rm(temporary, { force: true }); }
    }).then(() => { this.failedWrites.delete(id); }, error => {
      this.failedWrites.add(id);
      this.failed(error);
    });
  }

  async flush(): Promise<boolean> {
    for (const [id, entry] of this.entries) this.write(id, entry);
    await this.writes;
    return this.failedWrites.size === 0;
  }

  async readPrevious(): Promise<RecoveredDraft[]> {
    const files = await this.files();
    const drafts: RecoveredDraft[] = [];
    for (const entry of files) {
      if (entry.startsWith(this.run) || !entry.endsWith(".json")) continue;
      const file = path.join(this.directory, entry);
      try {
        const stat = await fs.lstat(file);
        if (!stat.isFile() || stat.size > 384 * 1024 * 1024 || process.platform !== "win32" && (stat.mode & 0o077) !== 0) continue;
        const draft: Partial<Draft> | null = JSON.parse(await fs.readFile(file, "utf8"));
        if (draft && typeof draft.name === "string" && typeof draft.text === "string") drafts.push({ file, name: draft.name, text: draft.text });
      } catch (error) { this.failed(error); }
    }
    return drafts;
  }

  async consume(drafts: readonly RecoveredDraft[]): Promise<void> {
    for (const { file } of drafts) await fs.rm(file, { force: true });
    if (drafts.length) await syncDirectory(drafts[0]!.file);
  }

  async close(): Promise<void> {
    for (const entry of this.entries.values()) clearTimeout(entry.timer);
    this.entries.clear();
    await this.writes;
    for (const file of await this.files()) {
      if (file.startsWith(this.run)) await fs.rm(path.join(this.directory, file), { force: true });
    }
    if ((await this.files()).length === 0) {
      await fs.rmdir(this.directory).catch(error => { if (!["ENOENT", "ENOTEMPTY"].includes(error.code)) throw error; });
    }
  }

  private async files(): Promise<string[]> {
    const files = await fs.readdir(this.directory).catch(error => {
      if (error.code === "ENOENT") return [];
      throw error;
    });
    return files.filter(file => /^[a-f0-9-]{36}-\d+\.json(?:\.tmp)?$/.test(file));
  }
}
