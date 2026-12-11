import fs from "node:fs";
import { moveDocumentFile } from "./file-actions.js";
import { FirstAutosave } from "../shared/first-autosave.js";
import { MAX_EDIT_CHANGES } from "../shared/document-edit.js";
import { isDocumentText } from "./ipc-input.js";
import type { ChangeBaseline, GitChangesStatus } from "../shared/change-highlights.js";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { makeRevisionId, type DiskChange, type DocumentId, type FlushResult, type OpenIntent, type RevisionId, type SaveResult } from "../shared/types.js";
import { markdownPath } from "../shared/open-quickly.js";
import { invalidateFolderFiles } from "./folder-files.js";
import { DocumentQueue } from "./lifecycle.js";
import { ENCODING_NOTICE, MAX_DOCUMENT_BYTES, FileChangedDuringReadError, FileConflictError, documentPermissions, fileSignature, needsFilePolling, readDocument, readDiskText, unchangedSince, watchDocument, writeAtomic, type DocumentWatcher } from "./files.js";

const IGNORED_RENAME = /^\.|(?:\.bak|~|\.swp|\.tmp|\.orig)$/i;

const missing = (error: unknown): boolean => error instanceof Error && "code" in error && ["ENOENT", "ENOTDIR"].includes(String(error.code));
const exists = (file: string): Promise<boolean> => fs.promises.stat(file).then(() => true, () => false);
const fileIdentity = (stat: fs.Stats) => `${stat.dev}:${stat.ino}:${stat.size}:${stat.mtimeMs}`;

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
  autosaveHeld = false;
  private beforeReload?: string;
  private reload?: { text: string; before: string; diskText: string | null; signature?: string };
  private publishedVersion = 0;
  private pollTimer?: ReturnType<typeof setInterval>;
  pollingReady?: Promise<void>;
  private rearmWatcher?: () => void;
  onExternalPathChanged?: (previous: string, previousDisplay: string) => void;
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
  /** A file was added to, renamed in or removed from a watched folder. */
  onFolderChanged?: () => void;
  /** Told when the watched Git HEAD baseline changed. */
  onHeadChanged?: () => void;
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
  private lockedForReview = false;
  private stopHeadWatch: (() => void) | undefined;
  private headWatchPath: string | undefined;
  private headWatchReady: Promise<void> | undefined;
  private headWatchGeneration = 0;
  private headRefreshInFlight = false;
  private headRefreshQueued = false;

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
  get baseUrl(): string | null { return this.path ? new URL(".", pathToFileURL(this.path)).href : null; }
  get encoding(): "utf8" | "unsupported" { return this.readOnlyReason === ENCODING_NOTICE ? "unsupported" : "utf8"; }
  stdinStreaming = false;
  stdinBaseline?: string;
  get reviewLocked(): boolean { return this.lockedForReview; }
  get canAutosave(): boolean { return this.firstAutosave.allowed && !this.autosaveHeld && !this.reload && !this.readOnlyReason && !this.reviewLocked; }

  setReviewLocked(locked: boolean): boolean {
    if (this.disposed || locked && (!this.path || this.dirty || this.text !== this.diskText || this.conflict || this.saving)) return false;
    this.lockedForReview = locked;
    return true;
  }
  get recoveryText(): string | undefined {
    if (this.stdinStreaming) return;
    if (this.path === null && this.dirty && this.text.length > 0) return this.text;
    const baseline = this.reload ? this.reload.diskText : this.diskText ?? this.stdinBaseline;
    if (this.text !== (baseline ?? "") || this.unavailableReason && this.encoding === "utf8" && this.text) return this.text;
  }
  get lineEndings() {
    const counts = { lf: 0, crlf: 0, cr: 0 };
    for (const match of this.text.matchAll(/\r\n|\r|\n/g)) counts[match[0] === "\r\n" ? "crlf" : match[0] === "\r" ? "cr" : "lf"]++;
    return { ...counts, bom: this.text.startsWith("\uFEFF"), dominant: counts.crlf > counts.lf && counts.crlf > counts.cr ? "\r\n" : counts.cr > counts.lf && counts.cr > counts.crlf ? "\r" : "\n" };
  }

  edit(text: string, revisionId: RevisionId, deliberate = false): boolean {
    // Flushes of an unchanged locked buffer still let the tab close or move between windows.
    if (this.reviewLocked) return this.isCurrent(revisionId) && text === this.text;
    return this.applyEdit(text, revisionId, deliberate);
  }

  private applyEdit(text: string, revisionId: RevisionId, deliberate = false): boolean {
    if (this.disposed || revisionId < this.revisionId || (revisionId === this.revisionId && text !== this.text)) return false;
    if (revisionId > this.revisionId) {
      if (this.reload?.text === text) {
        this.beforeReload = this.reload.before;
        this.reload = undefined;
      } else {
        this.interruptReload();
        if (text !== this.diskText && text === this.beforeReload) this.autosaveHeld = true;
      }
    }
    if (text === this.diskText) {
      this.firstAutosave.baseline(text);
      this.autosaveHeld = false;
    }
    else {
      if (deliberate) this.firstAutosave.confirm();
      this.firstAutosave.edit(text);
    }
    this.text = text;
    this.revisionId = revisionId;
    this.dirty = !!this.unavailableReason || text !== (this.diskText ?? "");
    return true;
  }

  editDelta(value: unknown, revisionId: RevisionId, deliberate = false): boolean {
    if (this.reviewLocked || this.disposed || revisionId !== this.revisionId + 1 ||
        !value || typeof value !== "object" || !("baseRevision" in value) || value.baseRevision !== this.revisionId ||
        !("baseLength" in value) || value.baseLength !== this.text.length ||
        !("changes" in value) || !Array.isArray(value.changes) || !value.changes.length || value.changes.length > MAX_EDIT_CHANGES) return false;

    let text = "", cursor = 0;
    for (const change of value.changes as unknown[]) {
      if (!change || typeof change !== "object" || !("from" in change) || !("to" in change) || !("insert" in change)) return false;
      const { from, to, insert } = change;
      if (typeof from !== "number" || !Number.isSafeInteger(from) || from < cursor ||
          typeof to !== "number" || !Number.isSafeInteger(to) || to < from || to > this.text.length ||
          typeof insert !== "string" || text.length + from - cursor + insert.length > MAX_DOCUMENT_BYTES) return false;
      text += this.text.slice(cursor, from) + insert;
      cursor = to;
    }
    if (text.length + this.text.length - cursor > MAX_DOCUMENT_BYTES) return false;
    text += this.text.slice(cursor);
    return isDocumentText(text) && this.edit(text, revisionId, deliberate);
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
    const alias = this.logicalPath;
    const renames = new Set<string | undefined>();
    const generation = this.watchGeneration;
    const live = () => generation === this.watchGeneration;
    // The last version this watch read to the end, whether or not it was new.
    let seen = this.diskSignature;
    let seenLength = this.diskText?.length ?? 0;
    let publication = this.publishedVersion;
    let lastStat: fs.Stats | null = null;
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
      const candidates = settled && !this.saving ? [...renames] : [];
      if (settled && !this.saving) renames.clear();
      if (publication !== this.publishedVersion) {
        publication = this.publishedVersion;
        seen = this.diskSignature;
        seenLength = this.diskText?.length ?? 0;
      }
      const resolved = alias && await fs.promises.realpath(alias).catch(() => undefined);
      if (!live()) return;
      if (resolved && resolved !== file && !this.saving) {
        this.followPath(resolved, alias);
        return;
      }
      const inspect = alias && !resolved ? alias : file;
      const stat = await fs.promises.stat(inspect).catch(() => null);
      if (!live()) return;
      if (stat && this.following && !this.saving) {
        if (this.watcher?.attached === false || (followedInode !== undefined && stat.ino !== followedInode)) {
          this.watcher?.follow(true);
        }
        followedInode = stat.ino;
      } else if (!stat) {
        followedInode = -1;
      }
      if (!stat && settled && !alias && !this.saving && (seen || lastStat) && (!this.unavailableReason || candidates.length)) {
        const identity = seen?.split(":").slice(0, 4).join(":") ?? fileIdentity(lastStat!);
        const match = async (candidate: string | undefined) => {
          if (candidate === undefined || candidate === file) return false;
          if (IGNORED_RENAME.test(path.basename(candidate))) return false;
          const next = await fs.promises.lstat(candidate).catch(() => null);
          return next?.isFile() && fileIdentity(next) === identity &&
            (seen !== undefined || (await readDocument(candidate).catch(() => null))?.text === this.diskText);
        };
        // Some watcher backends report only the old name. Inspect siblings only if needed.
        const find = async (names: Iterable<string | undefined>) => {
          for (const candidate of names) {
            if (!live()) return;
            if (await match(candidate)) return candidate;
          }
        };
        const found = await find(candidates) ?? await find((await fs.promises.readdir(path.dirname(file)).catch(() => []))
          .map(name => path.join(path.dirname(file), name)));
        if (!live()) return;
        if (found && !await exists(file) && live() && !this.saving) { this.followPath(found); return; }
      }
      if (stat) lastStat = stat;
      // A replacement can leave a short gap with no file. Let it settle before calling the file missing.
      if (!stat && !settled) { if (!this.unavailableReason || renames.size) settleLater(); return; }
      const now = Date.now();
      const signature = fileSignature(stat);
      const differs = !stat ? true : signature === undefined ? undefined : signature !== seen;
      if (differs === false && !this.unavailableReason) {
        pendingSince = undefined;
        if (settled && this.encoding !== "unsupported") {
          const reason = await documentPermissions(file);
          if (live() && reason !== this.readOnlyReason) {
            this.readOnlyReason = reason;
            changed({ kind: "permissions", readOnlyReason: reason });
          }
        }
        return;
      }
      const age = stat ? now - stat.mtimeMs : Infinity;
      if (!this.following) {
        if (!settled) { settleLater(); return; }
        if (age >= 0 && age < PROBE.settle) { settleLater(PROBE.settle - age); return; }
      }
      if (this.unavailableReason) {
        // The buffer already says the file is gone. Only a settled look that finds a file changes that.
        if (stat) { if (settled) await read(false, stat); else settleLater(); }
        return;
      }
      pendingSince ??= now;
      const action = probeAction({
        settled, changed: differs, size: stat?.size ?? 0, previousSize: seenLength,
        age, sinceReport: now - this.lastReport, pending: now - pendingSince,
        maxWait: this.following && stat ? Math.min(2000, Math.max(120, stat.size / 2048)) : undefined,
      });
      if (action.read) await read(action.early, stat);
      else if (action.settled) settleLater(action.retry);
      else if (action.retry !== undefined) this.probeTimer = setTimeout(() => check(false), action.retry);
    };
    const read = async (early: boolean, stat: fs.Stats | null): Promise<void> => {
      const observedPublication = this.publishedVersion;
      let latest: Awaited<ReturnType<typeof readDocument>>;
      try { latest = await readDocument(stat ? file : alias ?? file); }
      catch (err) {
        if (!live()) return;
        // Another program is still writing. The file is there, so look again once it has had time to finish.
        if (err instanceof FileChangedDuringReadError) { settleLater(250); return; }
        // A read that began before a save or another program put the file back can still report it missing. Believe the disk.
        const back = missing(err) && await exists(alias ?? file);
        if (!live()) return;
        if (back) queued = true; else this.unavailable(err);
        return;
      }
      if (!live()) return;
      if (observedPublication !== this.publishedVersion) { queued = true; return; }
      if (early && !this.following) { settleLater(); return; }
      const { text, readOnlyReason, signature } = latest;
      // A save publishes its file before it returns, and the saved text only becomes the known disk text then.
      // Compare after it has finished, so the document's own save is never taken for another program's change.
      if (this.saving) {
        // The save schedules the next look once it has finished.
        return;
      }
      // An early look can catch a multibyte character half written. Only the settled look may call the file unreadable.
      if (early && readOnlyReason === ENCODING_NOTICE && this.readOnlyReason !== ENCODING_NOTICE) { settleLater(); return; }
      seen = signature;
      seenLength = text.length;
      pendingSince = undefined;
      const permissionsChanged = readOnlyReason !== this.readOnlyReason;
      this.readOnlyReason = readOnlyReason;
      if (text === this.diskText && !this.unavailableReason) {
        this.diskSignature = signature;
        // The renderer may still hold an earlier change that the disk no longer has. Tell it the disk is back.
        if (this.reported !== undefined && this.reported.text !== text) this.report(text, readOnlyReason, signature);
        else if (permissionsChanged) changed({ kind: "permissions", readOnlyReason });
        if (!this.recoveryNotice && readOnlyReason !== ENCODING_NOTICE) this.conflict = false;
        return;
      }
      this.report(text, readOnlyReason, signature);
    };
    const arm = (attempt: number) => {
      if (!live()) return;
      try {
        this.watcher = this.source(alias ?? file, () => check(true), PROBE.settle, {
          resolved: file, hint: () => check(false), lead: PROBE.lead,
          renamed: candidate => {
            // Hidden names are a save's temporary files, and the note's own name is a save landing. Neither changes the list.
            const name = candidate === undefined ? undefined : path.basename(candidate);
            if (name === undefined || !name.startsWith(".") && markdownPath(name) && ![file, alias].some(own => own && path.basename(own).normalize("NFC") === name.normalize("NFC"))) {
              invalidateFolderFiles(path.dirname(file));
              if (alias) invalidateFolderFiles(path.dirname(alias));
              this.onFolderChanged?.();
            }
            if (alias) return;
            if (renames.size >= 128) renames.delete(renames.values().next().value!);
            renames.add(candidate);
            if (this.unavailableReason && candidate !== undefined && !IGNORED_RENAME.test(path.basename(candidate))) settleLater();
          },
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
    let pollingGeneration = 0;
    const updatePolling = async () => {
      const current = ++pollingGeneration;
      clearInterval(this.pollTimer);
      if (this.pollingReady) await this.pollingReady;
      const stillWatching = () => live() && current === pollingGeneration;
      if (stillWatching() && await needsFilePolling(file).catch(() => false) && stillWatching()) {
        this.pollTimer = setInterval(() => { if (this.following) check(true); }, 4000);
        this.pollTimer.unref?.();
      }
    };
    this.recheck = check;
    this.rearmWatcher = () => {
      clearTimeout(this.armTimer);
      this.watcher?.close();
      this.watcher = undefined;
      arm(0);
      void updatePolling();
      check(true);
    };
    void updatePolling();
    arm(0);
    check(true);
  }

  /** Looks at the file again. It costs one stat unless the file changed, so it is safe to call for every open document. */
  revalidate(rearm = false): void {
    if (rearm) this.rearmWatcher?.();
    else this.recheck?.(true);
  }

  private followPath(next: string, alias?: string): void {
    const previous = this.path!;
    const previousDisplay = this.displayPath!;
    this.path = next;
    this.logicalPath = alias;
    this.onPathChanged?.(previous);
    this.markSeen();
    this.gitStatus = { available: true, active: false };
    this.onExternalPathChanged?.(previous, previousDisplay);
    if (this.baseline?.kind === "head" && this.path) void this.startWatchingHead(this.baselinePath ?? this.path);
    if (this.onDiskChanged) this.watch(this.onDiskChanged);
  }

  get diskChange(): DiskChange | undefined {
    if (this.unavailableReason) return { kind: "unavailable", message: this.unavailableReason, readOnlyReason: this.readOnlyReason };
    const incoming = this.conflict && this.reported;
    if (incoming) return { kind: "text", text: incoming.text, readOnlyReason: incoming.readOnlyReason, message: incoming.message, changeId: incoming.changeId };
  }

  flushBuffer(): FlushResult {
    const unavailable = !!this.unavailableReason;
    const dirty = unavailable && this.encoding === "utf8" || this.text !== (this.diskText ?? "");
    const incoming = this.diskChange;
    return { documentId: this.documentId, revisionId: this.revisionId, text: this.text, dirty,
      conflict: this.conflict && (this.reviewLocked || dirty || incoming?.kind !== "text" || !!incoming.message), unavailable };
  }

  interruptReload(): boolean {
    if (!this.reload) return false;
    const { text, diskText, signature } = this.reload;
    const incomingSignature = this.diskSignature;
    this.diskText = diskText;
    this.diskSignature = signature;
    this.dirty = this.text !== (diskText ?? "");
    this.reload = undefined;
    this.report(text, this.readOnlyReason, incomingSignature);
    return true;
  }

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

  markSeen(): void { this.stopWatchingHead(); this.baselinePath = undefined; this.baseline = null; this.baselineGeneration++; }

  setHeadBaseline(text: string): void {
    this.baselinePath ??= this.path ?? undefined;
    const target = this.baselinePath ?? this.path;
    if (target) void this.startWatchingHead(target);
    // HEAD is read again on every focus. The same text keeps its generation, so its parsed blocks stay cached.
    if (this.baseline?.kind === "head" && this.baseline.text === text) return;
    this.baseline = { kind: "head", text }; this.baselineGeneration++;
  }

  async headChanges(enabled: boolean): Promise<GitChangesStatus> {
    if (this.disposed) return this.gitStatus;
    if (!enabled) {
      this.markSeen();
      if (this.gitStatus.available) this.gitStatus = { available: true, active: false };
      return this.gitStatus;
    }
    const generation = this.baselineGeneration;
    const file = this.path;
    const target = this.baseline?.kind === "head" ? this.baselinePath ?? file : file;
    const { readGitBaseline } = await import("./git-baseline.js");
    const result = await readGitBaseline(target);
    if (this.disposed || this.path !== file || generation !== this.baselineGeneration) return this.gitStatus;
    this.gitStatus = result.available ? { available: true, active: true } : result;
    if (result.available) {
      this.setHeadBaseline(result.text);
      if (target) await this.startWatchingHead(target);
    } else {
      this.stopWatchingHead();
    }
    return this.gitStatus;
  }

  async refreshHeadChanges(): Promise<boolean> {
    if (this.disposed || this.baseline?.kind !== "head") return false;
    if (this.headRefreshInFlight) {
      this.headRefreshQueued = true;
      return false;
    }
    this.headRefreshInFlight = true;
    let changed = false;
    try {
      do {
        this.headRefreshQueued = false;
        if (this.disposed || this.baseline?.kind !== "head") break;
        const file = this.path;
        const target = this.baselinePath ?? file;
        const generation = this.baselineGeneration;
        if (!target) break;
        const { readGitBaseline } = await import("./git-baseline.js");
        const result = await readGitBaseline(target);
        if (this.disposed || this.path !== file || this.baseline?.kind !== "head" || generation !== this.baselineGeneration) break;
        if (result.available) {
          this.gitStatus = { available: true, active: true };
          if (this.baseline.text !== result.text) {
            this.setHeadBaseline(result.text);
            changed = true;
            this.onHeadChanged?.();
          }
        } else {
          this.gitStatus = result;
          this.markSeen();
          changed = true;
          this.onHeadChanged?.();
          break;
        }
      } while (this.headRefreshQueued && !this.disposed);
    } finally {
      this.headRefreshInFlight = false;
    }
    return changed;
  }

  private startWatchingHead(file: string): Promise<void> {
    if (this.disposed) return Promise.resolve();
    if (this.headWatchPath === file && (this.stopHeadWatch || this.headWatchReady)) {
      return this.headWatchReady ?? Promise.resolve();
    }
    this.stopWatchingHead();
    const generation = ++this.headWatchGeneration;
    this.headWatchPath = file;
    const ready = import("./git-baseline.js")
      .then(({ watchGitHead }) => {
        if (this.disposed || generation !== this.headWatchGeneration) return undefined;
        return watchGitHead(file, () => { void this.refreshHeadChanges(); });
      })
      .then(stop => {
        if (!stop) return;
        if (this.disposed || generation !== this.headWatchGeneration) {
          stop();
          return;
        }
        this.stopHeadWatch = stop;
      })
      .catch(() => {
        if (generation === this.headWatchGeneration) this.headWatchPath = undefined;
      })
      .finally(() => {
        if (this.headWatchReady === ready) this.headWatchReady = undefined;
      });
    this.headWatchReady = ready;
    return ready;
  }

  private stopWatchingHead(): void {
    this.headWatchGeneration++;
    this.headWatchPath = undefined;
    this.headWatchReady = undefined;
    this.headRefreshQueued = false;
    const stop = this.stopHeadWatch;
    this.stopHeadWatch = undefined;
    stop?.();
  }

  acceptDisk(value: string | number, highlight = false, revision?: RevisionId, signal?: AbortSignal): Promise<boolean | RevisionId> {
    return this.saves.run(() => this.acceptDiskNow(value, highlight, revision, signal));
  }

  private async acceptDiskNow(value: string | number, highlight: boolean, revision?: RevisionId, signal?: AbortSignal): Promise<boolean | RevisionId> {
    signal?.throwIfAborted();
    const file = this.path;
    if (!file || this.disposed) return false;
    const held = this.reported;
    const byId = typeof value === "number";
    const isDirty = () => this.dirty && !(this.reload && this.text === this.reload.diskText && !this.unavailableReason);
    if (byId) {
      if (held?.changeId !== value) return false;
      // A pane can unmount during acceptance and retry the same snapshot on its next mount.
      if (!this.conflict && held.acceptedRevision === this.revisionId &&
          (revision === this.revisionId || revision === this.revisionId - 1)) return this.revisionId;
      if (revision !== this.revisionId || (highlight && isDirty())) return false;
    }
    if (!byId && revision !== undefined && (revision !== this.revisionId || highlight && isDirty() && this.text !== this.diskText)) return false;
    const text = byId ? held!.text : value;
    // The watcher already read these bytes. When stat proves the file is unchanged since, they need no second read.
    const latest = held?.text === text && await unchangedSince(file, held.signature) ? held : await readDocument(file).catch((err: unknown) => {
      if (err instanceof Error && "code" in err && err.code === "ENOENT") return null;
      throw err;
    });
    signal?.throwIfAborted();
    if (!latest || this.path !== file || this.disposed || revision !== undefined && revision !== this.revisionId) return false;
    if (byId && (this.reported !== held || revision !== this.revisionId || (highlight && isDirty()))) return false;
    if (latest.text !== text || (byId && latest.readOnlyReason !== ENCODING_NOTICE)) {
      // Never leave the renderer holding a change it cannot accept: hand it what the disk has now.
      this.report(latest.text, latest.readOnlyReason, latest.signature);
      return false;
    }
    if (highlight && !isDirty() && !this.baseline && text !== this.text && !latest.readOnlyReason) {
      this.baseline = { kind: "watch", text: this.text };
      this.baselineGeneration++;
    }
    if ((byId || revision !== undefined) && this.text !== text) {
      this.reload = this.reload
        ? { text, before: this.reload.before, diskText: this.reload.diskText, signature: this.reload.signature }
        : { text, before: this.text, diskText: this.diskText, signature: this.diskSignature };
    } else {
      this.reload = undefined;
    }
    this.diskText = text;
    this.diskSignature = latest.signature;
    this.reported = undefined;
    this.recoveryNotice = undefined;
    this.unavailableReason = undefined;
    this.conflict = false;
    this.readOnlyReason = latest.readOnlyReason;
    this.dirty = this.text !== text;
    if (byId || this.reviewLocked && revision !== undefined) {
      if (byId || this.text !== text) this.applyEdit(text, makeRevisionId(this.revisionId + 1));
      if (!byId) return this.revisionId;
      held!.acceptedRevision = this.revisionId;
      this.reported = held;
      return this.revisionId;
    }
    return true;
  }

  save(target: string, revisionId: RevisionId, force = false, recreate = false, signal?: AbortSignal): Promise<SaveResult | null> {
    return this.saves.run(async () => {
      signal?.throwIfAborted();
      const recovery = recreate || force && target !== this.path && this.conflict;
      if (this.reviewLocked && !recovery || !this.isCurrent(revisionId) || this.encoding === "unsupported" || this.readOnlyReason && !force ||
          (this.conflict && !force && !recreate)) return null;
      if (recreate && (target !== this.path || !this.unavailableReason)) return null;
      this.saving++;
      try { return await this.publish(target, revisionId, force, recreate, signal); }
      finally { this.saving--; this.recheck?.(true); }
    });
  }

  private async publish(target: string, revisionId: RevisionId, force: boolean, recreate: boolean, signal?: AbortSignal): Promise<SaveResult | null> {
    const text = this.text;
    const unavailableSequence = this.unavailableSequence;
    let metadataCopyFailed: boolean, signature: string | undefined;
    try {
      const expected = recreate || target === this.draftPath && !force ? null : target === this.path ? this.diskText : await readDiskText(target);
      const alias = target === this.path ? this.logicalPath : undefined;
      let resolvedPath = alias ? target : undefined;
      if (this.reviewLocked && !recreate) {
        resolvedPath = expected === null ? path.join(await fs.promises.realpath(path.dirname(target)), path.basename(target))
          : await fs.promises.realpath(target);
        if (expected !== null && this.path && resolvedPath === await fs.promises.realpath(this.path).catch(() => this.path)) {
          throw new Error("Choose a different file to keep both versions.");
        }
      }
      ({ metadataCopyFailed, signature } = await writeAtomic(alias ?? target, text, expected, {
        signature: target === this.path ? this.diskSignature : undefined, resolvedPath, signal,
      }));
    } catch (err) {
      if (target !== this.path || signal?.aborted || this.disposed) throw err;
      const racing = (error: unknown) => error instanceof FileChangedDuringReadError;
      const external = await readDocument(this.logicalPath ?? target).catch((error: unknown) => {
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
    if (this.disposed) return null;
    signal?.throwIfAborted();
    const previous = this.path;
    const moved = target !== previous;
    // A watcher read that began before this save published can report the file missing after it. Believe the disk.
    const back = moved || unavailableSequence === this.unavailableSequence || await exists(target);
    if (this.disposed) return null;
    signal?.throwIfAborted();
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
    this.stdinBaseline = undefined;
    this.diskSignature = recreate ? undefined : signature;
    this.publishedVersion++;
    this.autosaveHeld = false;
    if (moved) this.readOnlyReason = undefined;
    this.reported = undefined;
    this.recoveryNotice = undefined;
    if (back) this.unavailableReason = undefined;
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
        this.logicalPath = undefined;
        if (previous !== target) {
          this.markSeen();
          this.gitStatus = { available: true, active: false };
          this.onPathChanged?.(previous);
        }
        return { moved: true, documentId: this.documentId, revisionId: this.revisionId, path: target, name: this.name, baseUrl: this.baseUrl!, text: this.text };
      } finally {
        if (this.baseline?.kind === "head" && this.path) void this.startWatchingHead(this.baselinePath ?? this.path);
        if (this.onDiskChanged) this.watch(this.onDiskChanged);
      }
    });
  }

  stopWatching(): void {
    this.watchGeneration++;
    for (const timer of [this.probeTimer, this.settleTimer, this.armTimer]) clearTimeout(timer);
    this.settleTimer = undefined;
    this.recheck = undefined;
    this.rearmWatcher = undefined;
    clearInterval(this.pollTimer);
    if (!this.watcher) return;
    this.watcher.close(); this.watcher = undefined;
    this.onWatchersChanged?.();
  }
  dispose(): void { this.disposed = true; this.markSeen(); this.stopWatching(); }
}
