import { randomUUID } from "node:crypto";
import fs from "node:fs/promises";
import path from "node:path";
import { documentDeadline } from "./document-deadline.js";
import { decodeDocument, MAX_DOCUMENT_BYTES, readRegularFile } from "./files.js";
import { syncDirectory } from "./sync-directory.js";

const MAX_DRAFTS = 64;
const MAX_JOURNAL_BYTES = 512 * 1024 * 1024;
const MAX_DRAFT_BYTES = 6 * MAX_DOCUMENT_BYTES + 16 * 1024;

interface Draft { name: string; text: string; path?: string }
interface Entry { draft?: Draft; timer?: ReturnType<typeof setTimeout>; ready?: boolean }
type RecoveredDraft = Draft & { file: string };

export class RecoveryJournal {
  private readonly directory: string;
  private readonly run = randomUUID();
  private readonly entries = new Map<number, Entry>();
  private writes?: Promise<void>;
  private preparation?: Promise<void>;
  private closed = false;
  private readonly failedWrites = new Set<number>();
  private readonly stored = new Map<number, string>();

  constructor(userData: string, private readonly failed: (error: unknown) => void, private readonly delay = 2000) {
    this.directory = path.join(userData, "recovery");
  }

  update(id: number, draft: Draft | undefined): void {
    if (this.closed || !draft && !this.entries.has(id) && !this.stored.has(id)) return;
    const entry = this.entries.get(id) ?? {};
    this.entries.set(id, entry);
    entry.draft = draft;
    if (!draft) this.ready(entry);
    else if (!entry.ready && !entry.timer) entry.timer = setTimeout(() => this.ready(entry), this.delay);
  }

  private ready(entry: Entry): void {
    clearTimeout(entry.timer);
    entry.ready = true;
    this.writes ??= Promise.resolve().then(async () => {
      try {
        for (;;) {
          const next = [...this.entries].find(([, pending]) => pending.ready);
          if (!next) break;
          const [id, pending] = next;
          this.entries.delete(id);
          try {
            await this.write(id, pending.draft);
            this.failedWrites.delete(id);
          } catch (error) {
            this.failedWrites.add(id);
            this.failed(error);
          }
        }
      } finally { this.writes = undefined; }
    });
  }

  private async write(id: number, draft: Draft | undefined): Promise<void> {
    const existing = this.stored.get(id);
    if (!draft) {
      if (existing) {
        await fs.unlink(existing).then(() => syncDirectory(existing), error => {
          if (error.code !== "ENOENT") throw error;
        });
        this.stored.delete(id);
      }
      return;
    }
    const file = existing ?? path.join(this.directory, `${this.run}-${id}.json`);
    this.stored.set(id, file);
    await this.prepare();
    const data = JSON.stringify(draft);
    const size = Buffer.byteLength(data);
    const basename = path.basename(file);
    const other = (await this.files()).filter(name => name.endsWith(".json") && name !== basename);
    const limit = () => new Error("The crash recovery journal is full.");
    if (size > MAX_DRAFT_BYTES || other.length >= MAX_DRAFTS) throw limit();
    let total = size;
    for (const name of other) {
      total += (await fs.lstat(path.join(this.directory, name)).catch(error => {
        if (error.code !== "ENOENT") throw error;
      }))?.size ?? 0;
      if (total > MAX_JOURNAL_BYTES) throw limit();
    }
    await fs.mkdir(this.directory, { recursive: true, mode: 0o700 });
    const temporary = file + ".tmp";
    try {
      await fs.writeFile(temporary, data, { flag: "wx", mode: 0o600, flush: true });
      await fs.rename(temporary, file);
      await syncDirectory(file);
    } finally { await fs.rm(temporary, { force: true }); }
  }

  async flush(): Promise<boolean> {
    for (const entry of this.entries.values()) this.ready(entry);
    await this.writes;
    return this.failedWrites.size === 0;
  }

  async readPrevious(sourceBudgetMs = 2000): Promise<RecoveredDraft[]> {
    await this.prepare();
    const files = await this.files();
    const drafts: RecoveredDraft[] = [];
    const active = new Set(this.stored.values());
    const sourceDeadline = Date.now() + sourceBudgetMs;
    let total = 0;
    for (const entry of files) {
      if (drafts.length >= MAX_DRAFTS) break;
      if (entry.startsWith(this.run) || !entry.endsWith(".json")) continue;
      const file = path.join(this.directory, entry);
      if (active.has(file)) continue;
      try {
        const stat = await fs.lstat(file);
        if (!stat.isFile() || stat.size > MAX_DRAFT_BYTES || process.platform !== "win32" && (stat.mode & 0o077) !== 0) continue;
        if (total + stat.size > MAX_JOURNAL_BYTES) continue;
        const draft: Partial<Draft> | null = JSON.parse((await readRegularFile(file, stat.size, true)).toString("utf8"));
        if (!draft || typeof draft.name !== "string" || typeof draft.text !== "string") continue;
        const source = typeof draft.path === "string" && path.isAbsolute(draft.path) ? draft.path : undefined;
        const remaining = sourceDeadline - Date.now();
        if (source && remaining > 0) {
          const disk = await documentDeadline(readRegularFile(source, MAX_DOCUMENT_BYTES, true), undefined, Math.min(500, remaining))
            .then(decodeDocument, () => undefined);
          if (disk && !disk.readOnlyReason && disk.text === draft.text) {
            await fs.rm(file, { force: true });
            continue;
          }
        }
        total += stat.size;
        drafts.push({ file, name: draft.name, text: draft.text, ...(source ? { path: source } : {}) });
      } catch (error) { this.failed(error); }
    }
    return drafts;
  }

  restore(id: number, draft: RecoveredDraft): void {
    this.stored.set(id, draft.file);
  }

  async consume(drafts: readonly { file: string }[]): Promise<void> {
    for (const { file } of drafts) await fs.rm(file, { force: true });
    if (drafts.length) await syncDirectory(drafts[0]!.file);
  }

  async close(): Promise<void> {
    this.closed = true;
    for (const entry of this.entries.values()) clearTimeout(entry.timer);
    try {
      await this.writes;
      await this.consume([...this.stored.values()].map(file => ({ file })));
      if ((await this.files()).length === 0) {
        await fs.rmdir(this.directory).catch(error => { if (!["ENOENT", "ENOTEMPTY"].includes(error.code)) throw error; });
      }
    } catch (error) {
      this.closed = false;
      for (const entry of this.entries.values()) this.ready(entry);
      throw error;
    }
    this.entries.clear();
  }

  private prepare(): Promise<void> {
    // No checkpoint can be in progress until this run has removed abandoned staging files.
    return this.preparation ??= this.files().then(async files => {
      for (const file of files) if (file.endsWith(".tmp")) await fs.rm(path.join(this.directory, file), { force: true });
    }).catch(error => {
      this.preparation = undefined;
      throw error;
    });
  }

  private async files(): Promise<string[]> {
    const files = await fs.readdir(this.directory).catch(error => {
      if (error.code === "ENOENT") return [];
      throw error;
    });
    return files.filter(file => /^[a-f0-9-]{36}-\d+\.json(?:\.tmp)?$/.test(file));
  }
}
