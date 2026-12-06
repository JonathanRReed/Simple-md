import fs from "node:fs";
import { moveDocumentFile, type Destination } from "./file-actions.js";
import { FirstAutosave } from "../shared/first-autosave.js";
import type { ChangeBaseline, GitChangesStatus } from "../shared/change-highlights.js";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { makeRevisionId, type DiskChange, type DocumentId, type OpenIntent, type RevisionId, type SaveResult } from "../shared/types.js";
import { DocumentQueue } from "./lifecycle.js";
import { ENCODING_NOTICE, FileChangedDuringReadError, FileConflictError, readDocument, readDiskText, watchDocument, writeAtomic } from "./files.js";

const missing = (error: unknown): boolean => error instanceof Error && "code" in error && ["ENOENT", "ENOTDIR"].includes(String(error.code));
const exists = (file: string): Promise<boolean> => fs.promises.stat(file).then(() => true, () => false);

export class DocumentSession {
  readonly firstAutosave: FirstAutosave;
  readonly saves = new DocumentQueue();
  suggestedFolder?: string;
  draftPath?: string;
  revisionId = makeRevisionId(0);
  baselinePath?: string;
  baseline: ChangeBaseline | null = null;
  baselineGeneration = 0;
  gitStatus: GitChangesStatus;
  conflict = false;
  dirty = false;
  unavailableReason: string | undefined;
  private watcher: { close(): void } | undefined;
  private retryTimer: ReturnType<typeof setTimeout> | undefined;
  private watchGeneration = 0;
  private disposed = false;
  private unavailableSequence = 0;
  private onDiskChanged: ((change: DiskChange) => void) | undefined;
  private recoveryNotice: string | undefined;
  /** The text of a disk change the renderer was told about and has not accepted yet. */
  private reported: string | undefined;
  private saving = 0;

  constructor(
    readonly documentId: DocumentId,
    public path: string | null,
    public text: string,
    public intent: OpenIntent = "edit",
    public readOnlyReason?: string,
    public diskText: string | null = path ? text : null,
    public displayName = "Untitled",
  ) {
    this.firstAutosave = new FirstAutosave(text, !!path && intent === "read");
    this.gitStatus = path ? { available: true, active: false } : { available: false, reason: "Save the file in a Git repository first." };
  }

  get name(): string { return this.path ? path.basename(this.path) : this.displayName; }
  get baseUrl(): string | null { return this.path ? pathToFileURL(path.dirname(this.path)).href.replace(/\/?$/, "/") : null; }
  get encoding(): "utf8" | "unsupported" { return this.readOnlyReason === ENCODING_NOTICE ? "unsupported" : "utf8"; }
  get lineEndings() {
    const counts = { lf: 0, crlf: 0, cr: 0 };
    for (const match of this.text.matchAll(/\r\n|\r|\n/g)) counts[match[0] === "\r\n" ? "crlf" : match[0] === "\r" ? "cr" : "lf"]++;
    return { ...counts, bom: this.text.startsWith("\uFEFF"), dominant: counts.crlf > counts.lf && counts.crlf > counts.cr ? "\r\n" : counts.cr > counts.lf && counts.cr > counts.crlf ? "\r" : "\n" };
  }

  edit(text: string, revisionId: RevisionId, deliberate = false): boolean {
    if (this.disposed || revisionId < this.revisionId || (revisionId === this.revisionId && text !== this.text)) return false;
    if (text === this.diskText) this.firstAutosave.baseline(text);
    else {
      if (deliberate) this.firstAutosave.confirm();
      this.firstAutosave.edit(text);
    }
    this.text = text;
    this.revisionId = revisionId;
    this.dirty = !!this.unavailableReason || text !== (this.diskText ?? "");
    return true;
  }

  isCurrent(revisionId: RevisionId): boolean { return !this.disposed && revisionId === this.revisionId; }

  /** A render result has authority only while its source revision is still current. */
  async render<T>(revisionId: RevisionId, prepare: () => Promise<T>): Promise<T> {
    if (!this.isCurrent(revisionId)) throw new Error("Stale document revision.");
    const result = await prepare();
    if (!this.isCurrent(revisionId)) throw new Error("Stale document revision.");
    return result;
  }

  watch(changed: (change: DiskChange) => void): void {
    this.stopWatching();
    this.onDiskChanged = changed;
    this.reported = undefined;
    if (!this.path) return;
    const file = this.path;
    const generation = this.watchGeneration;
    let checkSequence = 0;
    const check = () => {
      clearTimeout(this.retryTimer);
      const sequence = ++checkSequence;
      void readDocument(file).then(({ text, readOnlyReason }) => {
        if (generation !== this.watchGeneration || sequence !== checkSequence) return;
        // A save publishes its file before it returns, and the saved text only becomes the known disk text then.
        // Compare after it has finished, so the document's own save is never taken for another program's change.
        if (this.saving) {
          void this.saves.run(async () => {}).then(() => { if (generation === this.watchGeneration && sequence === checkSequence) check(); });
          return;
        }
        const permissionsChanged = readOnlyReason !== this.readOnlyReason;
        this.readOnlyReason = readOnlyReason;
        if (text === this.diskText && !this.unavailableReason) {
          // The renderer may still hold an earlier change that the disk no longer has. Tell it the disk is back.
          if (this.reported !== undefined && this.reported !== text) this.report(text, readOnlyReason);
          else if (permissionsChanged) changed({ kind: "permissions", readOnlyReason });
          return;
        }
        this.report(text, readOnlyReason);
      }).catch((err) => {
        if (generation !== this.watchGeneration || sequence !== checkSequence) return;
        // Another program is still writing. The file is there, so look again once it has had time to finish.
        if (err instanceof FileChangedDuringReadError) { this.retryTimer = setTimeout(check, 250); return; }
        // A read that began before a save or another program put the file back can still report it missing. Believe the disk.
        void (missing(err) ? exists(file) : Promise.resolve(false)).then(back => {
          if (generation !== this.watchGeneration || sequence !== checkSequence) return;
          if (back) check(); else this.unavailable(err);
        });
      });
    };
    try { this.watcher = watchDocument(file, check); check(); }
    catch (err) { console.error("simple-md: could not watch note", err); }
  }

  private report(text: string, readOnlyReason: string | undefined): void {
    this.reported = text;
    this.conflict = true;
    this.onDiskChanged?.({ kind: "text", text, readOnlyReason, message: this.recoveryNotice });
  }

  private unavailable(error: unknown): void {
    this.unavailableSequence++;
    this.unavailableReason = missing(error) ? "This file is missing or was moved." : "This file could not be read.";
    this.conflict = true;
    this.dirty = true;
    if (this.readOnlyReason !== ENCODING_NOTICE) this.readOnlyReason = undefined;
    this.onDiskChanged?.({ kind: "unavailable", message: this.unavailableReason, readOnlyReason: this.readOnlyReason });
  }

  markSeen(): void { this.baselinePath = undefined; this.baseline = null; this.baselineGeneration++; }

  setHeadBaseline(text: string): void { this.baselinePath ??= this.path ?? undefined; this.baseline = { kind: "head", text }; this.baselineGeneration++; }

  async acceptDisk(text: string, highlight = false): Promise<boolean> {
    if (!this.path) return false;
    const latest = await readDocument(this.path).catch((err: unknown) => {
      if (err instanceof Error && "code" in err && err.code === "ENOENT") return null;
      throw err;
    });
    if (!latest) return false;
    if (latest.text !== text) {
      // Never leave the renderer holding a change it cannot accept: hand it what the disk has now.
      if (latest.text !== this.reported) this.report(latest.text, latest.readOnlyReason);
      return false;
    }
    if (highlight && !this.dirty && !this.baseline && text !== this.text && !latest.readOnlyReason) {
      this.baseline = { kind: "watch", text: this.text };
      this.baselineGeneration++;
    }
    this.diskText = text;
    this.reported = undefined;
    this.recoveryNotice = undefined;
    this.unavailableReason = undefined;
    this.conflict = false;
    this.readOnlyReason = latest.readOnlyReason;
    return true;
  }

  save(target: string, revisionId: RevisionId, force = false, recreate = false): Promise<SaveResult | null> {
    return this.saves.run(async () => {
      if (!this.isCurrent(revisionId) || this.readOnlyReason || (this.conflict && !force && !recreate)) return null;
      if (recreate && (target !== this.path || !this.unavailableReason)) return null;
      this.saving++;
      try { return await this.publish(target, revisionId, force, recreate); }
      finally { this.saving--; }
    });
  }

  private async publish(target: string, revisionId: RevisionId, force: boolean, recreate: boolean): Promise<SaveResult | null> {
    const text = this.text;
    const unavailableSequence = this.unavailableSequence;
    let metadataCopyFailed: boolean;
    try {
      const expected = recreate || target === this.draftPath && !force ? null : target === this.path ? this.diskText : await readDiskText(target);
      ({ metadataCopyFailed } = await writeAtomic(target, text, expected));
    } catch (err) {
      if (target !== this.path) throw err;
      const racing = (error: unknown) => error instanceof FileChangedDuringReadError;
      const external = await readDocument(target).catch((error: unknown) => {
        // A file that is mid-write is a conflict, not a missing file. The watcher delivers its text once it settles.
        if (racing(error)) this.conflict = true;
        else this.unavailable(error);
        return null;
      });
      if (!external) { if (recreate) throw err; return null; }
      if (!(err instanceof FileConflictError) && !racing(err)) throw err;
      if (err instanceof FileConflictError && err.recoveryPath) this.recoveryNotice = err.message;
      this.report(external.text, external.readOnlyReason);
      return null;
    }
    const moved = target !== this.path;
    if (moved) {
      this.markSeen();
      this.gitStatus = { available: true, active: false };
    }
    this.path = target;
    this.draftPath = undefined;
    this.firstAutosave.confirm();
    this.diskText = text;
    this.reported = undefined;
    this.recoveryNotice = undefined;
    // A watcher read that began before this save published can report the file missing after it. Believe the disk.
    if (moved || unavailableSequence === this.unavailableSequence || await exists(target)) this.unavailableReason = undefined;
    this.conflict = !!this.unavailableReason;
    this.dirty = !!this.unavailableReason || this.text !== text;
    if (moved && this.onDiskChanged) this.watch(this.onDiskChanged);
    return { documentId: this.documentId, revisionId, path: target, name: this.name, baseUrl: this.baseUrl!, text, metadataCopyFailed, unavailableReason: this.unavailableReason };
  }

  move(target: string, expected: Destination): Promise<SaveResult> {
    return this.saves.run(async () => {
      if (!this.path) throw new Error("Save the file before moving it.");
      if (this.dirty || this.conflict || this.unavailableReason) throw new Error("The document changed. Save it and try again.");
      const previous = this.path;
      this.stopWatching();
      try {
        await moveDocumentFile(previous, target, this.text, expected);
        this.path = target;
        return { moved: true, documentId: this.documentId, revisionId: this.revisionId, path: target, name: this.name, baseUrl: this.baseUrl!, text: this.text };
      } finally { if (this.onDiskChanged) this.watch(this.onDiskChanged); }
    });
  }

  stopWatching(): void { this.watchGeneration++; clearTimeout(this.retryTimer); this.watcher?.close(); this.watcher = undefined; }
  dispose(): void { this.disposed = true; this.markSeen(); this.stopWatching(); }
}
