import fs from "node:fs";
import { moveDocumentFile } from "./file-actions.js";
import { FirstAutosave } from "../shared/first-autosave.js";
import type { ChangeBaseline, GitChangesStatus } from "../shared/change-highlights.js";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { makeRevisionId, type DiskChange, type DocumentId, type OpenIntent, type RevisionId, type SaveResult } from "../shared/types.js";
import { DocumentQueue } from "./lifecycle.js";
import { ENCODING_NOTICE, FileChangedDuringReadError, FileConflictError, fileSignature, readDocument, readDiskText, unchangedSince, watchDocument, writeAtomic, type DocumentWatcher } from "./files.js";

const missing = (error: unknown): boolean => error instanceof Error && "code" in error && ["ENOENT", "ENOTDIR"].includes(String(error.code));
const exists = (file: string): Promise<boolean> => fs.promises.stat(file).then(() => true, () => false);

/** Milliseconds: the wait after a folder event, the time a file must have been left alone, the least time between two early reports, and the settle time. */
export const PROBE = { lead: 10, quiet: 25, gap: 100, settle: 80 };

export interface ProbeInput {
  /** The settle time after the last event for this file has passed. */
  settled: boolean;
  /** Whether stat shows another version than the last one read. Undefined where stat cannot tell. */
  changed: boolean | undefined;
  size: number;
  /** Zero when the last version read was empty. */
  previousSize: number;
  /** Milliseconds since the file was last written, by its own modification time. */
  age: number;
  /** Milliseconds since a change was last reported. */
  sinceReport: number;
  /** Milliseconds this change has waited to be read. */
  pending: number;
  /** Live follow only: the longest a writer that never pauses may hold back an update. */
  maxWait?: number;
}
export type ProbeAction = { read: true; early: boolean } | { read: false; retry?: number; settled?: boolean };

/** Decides what one look at a watched file may do. Early looks are fast and cautious. The settled look reads whatever is there. */
export function probeAction(input: ProbeInput): ProbeAction {
  if (input.changed === false) return { read: false };
  if (input.settled) {
    // The settle time counts from the last event that arrived. A write whose event is still on its way gets the same quiet time.
    if (input.changed && input.age >= 0 && input.age < PROBE.quiet) return { read: false, retry: PROBE.quiet - input.age, settled: true };
    return { read: true, early: false };
  }
  // Without a usable signature only the settled look reads, as every look once did.
  if (input.changed === undefined) return { read: false };
  // A file that was just emptied is nearly always a truncate before a write. A clock far ahead of ours cannot time the last write.
  if ((input.size === 0 && input.previousSize > 0) || input.age < -1000) return { read: false, retry: PROBE.settle, settled: true };
  if (input.maxWait !== undefined && input.pending >= input.maxWait) return { read: true, early: true };
  const wait = Math.max(PROBE.quiet - input.age, PROBE.gap - input.sinceReport);
  if (wait <= 0) return { read: true, early: true };
  return { read: false, retry: Math.max(1, Math.min(wait, PROBE.gap, input.maxWait === undefined ? wait : input.maxWait - input.pending)), settled: false };
}

export class DocumentSession {
  readonly firstAutosave: FirstAutosave;
  readonly saves = new DocumentQueue();
  suggestedFolder?: string;
  draftPath?: string;
  logicalPath?: string;
  revisionId = makeRevisionId(0);
  baselinePath?: string;
  baseline: ChangeBaseline | null = null;
  baselineGeneration = 0;
  gitStatus: GitChangesStatus;
  conflict = false;
  dirty = false;
  unavailableReason: string | undefined;
  /** The stat signature of the read that produced `diskText`, when one is known. */
  diskSignature: string | undefined;
  /** Told when this session opens or closes a watcher, which can cost other documents an event. */
  onWatchersChanged: (() => void) | undefined;
  onPathChanged: ((previous: string | null) => void) | undefined;
  private watcher: DocumentWatcher | undefined;
  private recheck: ((settled: boolean) => void) | undefined;
  private following = false;
  private source = watchDocument;
  private looks: Promise<void> = Promise.resolve();
  private probeTimer: ReturnType<typeof setTimeout> | undefined;
  private settleTimer: ReturnType<typeof setTimeout> | undefined;
  private armTimer: ReturnType<typeof setTimeout> | undefined;
  private lastReport = -Infinity;
  private watchGeneration = 0;
  private disposed = false;
  private unavailableSequence = 0;
  private onDiskChanged: ((change: DiskChange) => void) | undefined;
  private recoveryNotice: string | undefined;
  /** The disk change the renderer was told about and has not accepted yet. */
  private reported: { text: string; readOnlyReason?: string; message?: string; signature?: string; changeId?: number; acceptedRevision?: RevisionId } | undefined;
  private diskChangeId = 0;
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

  get displayPath(): string | null { return this.logicalPath ?? this.path; }
  get name(): string { return this.displayPath ? path.basename(this.displayPath) : this.displayName; }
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

  /** `source` supplies the file events. Tests replace it to drive the same looks without real timing. */
  watch(changed: (change: DiskChange) => void, source = this.source): void {
    this.stopWatching();
    this.onDiskChanged = changed;
    this.source = source;
    this.reported = undefined;
    if (!this.path) return;
    const file = this.path;
    const generation = this.watchGeneration;
    const live = () => generation === this.watchGeneration;
    // The last version this watch read to the end, whether or not it was new.
    let seen = this.diskSignature;
    let seenLength = this.diskText?.length ?? 0;
    let pendingSince: number | undefined;
    let followedInode: number | undefined;
    // One look runs at a time. Looks asked for meanwhile collapse into one that follows it.
    let looking = false;
    let queued: boolean | undefined;
    const settleLater = (wait: number = PROBE.settle) => {
      this.settleTimer ??= setTimeout(() => { this.settleTimer = undefined; check(true); }, wait);
    };
    const check = (settled = true) => {
      if (looking) { queued = queued || settled; return; }
      clearTimeout(this.probeTimer);
      if (settled) { clearTimeout(this.settleTimer); this.settleTimer = undefined; }
      looking = true;
      this.looks = look(settled).catch((error: unknown) => console.error("simple-md: could not check note", error)).finally(() => {
        looking = false;
        const next = queued;
        queued = undefined;
        if (next !== undefined && live()) check(next);
      });
    };
    const look = async (settled: boolean): Promise<void> => {
      const stat = await fs.promises.stat(file).catch(() => null);
      if (!live()) return;
      // A replacement can leave a short gap with no file. Let it settle before calling the file missing.
      if (!stat && !settled) { if (!this.unavailableReason) settleLater(); return; }
      const now = Date.now();
      const signature = fileSignature(stat);
      const differs = !stat ? true : signature === undefined ? undefined : signature !== seen;
      if (differs === false && !this.unavailableReason) { pendingSince = undefined; return; }
      const age = stat ? now - stat.mtimeMs : Infinity;
      if (!this.following) {
        if (!settled) { settleLater(); return; }
        if (age >= 0 && age < PROBE.settle) { settleLater(PROBE.settle - age); return; }
      }
      if (this.unavailableReason) {
        // The buffer already says the file is gone. Only a settled look that finds a file changes that.
        if (stat) { if (settled) await read(false, stat, settled); else settleLater(); }
        return;
      }
      pendingSince ??= now;
      const action = probeAction({
        settled, changed: differs, size: stat?.size ?? 0, previousSize: seenLength,
        age, sinceReport: now - this.lastReport, pending: now - pendingSince,
        maxWait: this.following && stat ? Math.min(2000, Math.max(120, stat.size / 2048)) : undefined,
      });
      if (action.read) await read(action.early, stat, settled);
      else if (action.settled) settleLater(action.retry);
      else if (action.retry !== undefined) this.probeTimer = setTimeout(() => check(false), action.retry);
    };
    const read = async (early: boolean, stat: fs.Stats | null, settled: boolean): Promise<void> => {
      let latest: Awaited<ReturnType<typeof readDocument>>;
      try { latest = await readDocument(file); }
      catch (err) {
        if (!live()) return;
        // Another program is still writing. The file is there, so look again once it has had time to finish.
        if (err instanceof FileChangedDuringReadError) { settleLater(250); return; }
        // A read that began before a save or another program put the file back can still report it missing. Believe the disk.
        const back = missing(err) && await exists(file);
        if (!live()) return;
        if (back) queued = true; else this.unavailable(err);
        return;
      }
      if (!live()) return;
      if (early && !this.following) { settleLater(); return; }
      const { text, readOnlyReason, signature } = latest;
      // A save publishes its file before it returns, and the saved text only becomes the known disk text then.
      // Compare after it has finished, so the document's own save is never taken for another program's change.
      if (this.saving) {
        void this.saves.run(async () => {}).then(() => { if (live()) check(settled); });
        return;
      }
      // An early look can catch a multibyte character half written. Only the settled look may call the file unreadable.
      if (early && readOnlyReason === ENCODING_NOTICE && this.readOnlyReason !== ENCODING_NOTICE) { settleLater(); return; }
      seen = signature;
      seenLength = text.length;
      pendingSince = undefined;
      if (this.following && stat && stat.ino !== followedInode) {
        // The name now belongs to another file. Follow that one.
        if (followedInode !== undefined) this.watcher?.follow(true);
        followedInode = stat.ino;
      }
      const permissionsChanged = readOnlyReason !== this.readOnlyReason;
      this.readOnlyReason = readOnlyReason;
      if (text === this.diskText && !this.unavailableReason) {
        this.diskSignature = signature;
        // The renderer may still hold an earlier change that the disk no longer has. Tell it the disk is back.
        if (this.reported !== undefined && this.reported.text !== text) this.report(text, readOnlyReason, signature);
        else if (permissionsChanged) changed({ kind: "permissions", readOnlyReason });
        return;
      }
      this.report(text, readOnlyReason, signature);
    };
    const arm = (attempt: number) => {
      if (!live()) return;
      try {
        this.watcher = this.source(file, () => check(true), PROBE.settle, {
          hint: () => check(false), lead: PROBE.lead,
          failed: (error) => {
            if (!live()) return;
            console.error("simple-md: note watcher stopped", error);
            this.watcher?.close(); this.watcher = undefined;
            rearm(0);
          },
        });
        if (this.following) this.watcher.follow(true);
      } catch (err) {
        console.error("simple-md: could not watch note", err);
        rearm(attempt + 1);
      }
      this.onWatchersChanged?.();
    };
    // Without a watcher, focus and tab activation still look at the file. Keep trying to get the watcher back.
    const rearm = (attempt: number) => {
      clearTimeout(this.armTimer);
      this.armTimer = setTimeout(() => { arm(attempt); if (this.watcher) check(true); }, Math.min(30_000, 1000 * 2 ** attempt));
      this.armTimer.unref?.();
    };
    this.recheck = check;
    arm(0);
    check(true);
  }

  /** Looks at the file again. It costs one stat unless the file changed, so it is safe to call for every open document. */
  revalidate(): void { this.recheck?.(true); }

  /** Resolves once no look at the file is running, including looks asked for while one ran. */
  async checked(): Promise<void> {
    let pending: Promise<void>;
    do { pending = this.looks; await pending; } while (pending !== this.looks);
  }

  /** A document someone is looking at follows a file that is still being written. Hidden ones wait for the writer to finish. */
  follow(on: boolean): void {
    if (on === this.following) return;
    this.following = on;
    this.watcher?.follow(on);
    // Coming into view is also the moment to notice anything the watcher missed.
    if (on) this.recheck?.(true);
  }

  private report(text: string, readOnlyReason: string | undefined, signature: string | undefined): void {
    const message = this.recoveryNotice;
    this.conflict = true;
    // One write is reported once: the renderer already holds exactly this.
    if (this.reported?.text === text && this.reported.readOnlyReason === readOnlyReason && this.reported.message === message) { this.reported.signature = signature; return; }
    const changeId = readOnlyReason === ENCODING_NOTICE ? ++this.diskChangeId : undefined;
    this.reported = { text, readOnlyReason, message, signature, changeId };
    this.lastReport = Date.now();
    this.onDiskChanged?.({ kind: "text", text, readOnlyReason, message, ...(changeId === undefined ? {} : { changeId }) });
  }

  private unavailable(error: unknown): void {
    this.unavailableSequence++;
    this.reported = undefined;
    this.unavailableReason = missing(error) ? "This file is missing or was moved." : "This file could not be read.";
    this.conflict = true;
    this.dirty = true;
    if (this.readOnlyReason !== ENCODING_NOTICE) this.readOnlyReason = undefined;
    this.onDiskChanged?.({ kind: "unavailable", message: this.unavailableReason, readOnlyReason: this.readOnlyReason });
  }

  markSeen(): void { this.baselinePath = undefined; this.baseline = null; this.baselineGeneration++; }

  setHeadBaseline(text: string): void {
    this.baselinePath ??= this.path ?? undefined;
    // HEAD is read again on every focus. The same text keeps its generation, so its parsed blocks stay cached.
    if (this.baseline?.kind === "head" && this.baseline.text === text) return;
    this.baseline = { kind: "head", text }; this.baselineGeneration++;
  }

  async acceptDisk(value: string | number, highlight = false, revision?: RevisionId): Promise<boolean | RevisionId> {
    const file = this.path;
    if (!file || this.disposed) return false;
    const held = this.reported;
    const byId = typeof value === "number";
    if (byId) {
      if (held?.changeId !== value) return false;
      // A pane can unmount during acceptance and retry the same snapshot on its next mount.
      if (!this.conflict && held.acceptedRevision === this.revisionId &&
          (revision === this.revisionId || revision === this.revisionId - 1)) return this.revisionId;
      if (revision !== this.revisionId || (highlight && this.dirty)) return false;
    }
    const text = byId ? held!.text : value;
    // The watcher already read these bytes. When stat proves the file is unchanged since, they need no second read.
    const latest = held?.text === text && await unchangedSince(file, held.signature) ? held : await readDocument(file).catch((err: unknown) => {
      if (err instanceof Error && "code" in err && err.code === "ENOENT") return null;
      throw err;
    });
    if (!latest || this.path !== file || this.disposed) return false;
    if (byId && (this.reported !== held || revision !== this.revisionId || (highlight && this.dirty))) return false;
    if (latest.text !== text || (byId && latest.readOnlyReason !== ENCODING_NOTICE)) {
      // Never leave the renderer holding a change it cannot accept: hand it what the disk has now.
      this.report(latest.text, latest.readOnlyReason, latest.signature);
      return false;
    }
    if (highlight && !this.dirty && !this.baseline && text !== this.text && !latest.readOnlyReason) {
      this.baseline = { kind: "watch", text: this.text };
      this.baselineGeneration++;
    }
    this.diskText = text;
    this.diskSignature = latest.signature;
    this.reported = undefined;
    this.recoveryNotice = undefined;
    this.unavailableReason = undefined;
    this.conflict = false;
    this.readOnlyReason = latest.readOnlyReason;
    if (byId) {
      this.edit(text, makeRevisionId(this.revisionId + 1));
      held!.acceptedRevision = this.revisionId;
      this.reported = held;
      return this.revisionId;
    }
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
      this.report(external.text, external.readOnlyReason, external.signature);
      return null;
    }
    const previous = this.path;
    const moved = target !== previous;
    if (moved) {
      this.logicalPath = undefined;
      this.markSeen();
      this.gitStatus = { available: true, active: false };
    }
    this.path = target;
    if (moved) this.onPathChanged?.(previous);
    this.draftPath = undefined;
    this.firstAutosave.confirm();
    this.diskText = text;
    this.diskSignature = undefined;
    this.reported = undefined;
    this.recoveryNotice = undefined;
    // A watcher read that began before this save published can report the file missing after it. Believe the disk.
    if (moved || unavailableSequence === this.unavailableSequence || await exists(target)) this.unavailableReason = undefined;
    this.conflict = !!this.unavailableReason;
    this.dirty = !!this.unavailableReason || this.text !== text;
    if (moved && this.onDiskChanged) this.watch(this.onDiskChanged);
    return { documentId: this.documentId, revisionId, path: target, logicalPath: this.logicalPath, name: this.name, baseUrl: this.baseUrl!, text, metadataCopyFailed, unavailableReason: this.unavailableReason };
  }

  move(target: string): Promise<SaveResult> {
    return this.saves.run(async () => {
      if (!this.path) throw new Error("Save the file before moving it.");
      if (this.dirty || this.conflict || this.unavailableReason) throw new Error("The document changed. Save it and try again.");
      const previous = this.path;
      this.stopWatching();
      try {
        await moveDocumentFile(previous, target, this.text);
        this.path = target;
        if (previous !== target) this.onPathChanged?.(previous);
        this.logicalPath = undefined;
        return { moved: true, documentId: this.documentId, revisionId: this.revisionId, path: target, name: this.name, baseUrl: this.baseUrl!, text: this.text };
      } finally { if (this.onDiskChanged) this.watch(this.onDiskChanged); }
    });
  }

  stopWatching(): void {
    this.watchGeneration++;
    for (const timer of [this.probeTimer, this.settleTimer, this.armTimer]) clearTimeout(timer);
    this.settleTimer = undefined;
    this.recheck = undefined;
    if (!this.watcher) return;
    this.watcher.close(); this.watcher = undefined;
    this.onWatchersChanged?.();
  }
  dispose(): void { this.disposed = true; this.markSeen(); this.stopWatching(); }
}
