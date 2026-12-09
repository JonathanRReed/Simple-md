import type { DocumentId, FlushResult } from "../shared/types.js";

export class DocumentQueue {
  private tail: Promise<void> = Promise.resolve();
  private resumePending?: () => void;

  get paused(): boolean { return this.resumePending !== undefined; }

  run<T>(operation: () => Promise<T>): Promise<T> {
    const result = this.tail.then(operation);
    this.tail = result.then(() => {}, () => {});
    return result;
  }

  /** Wait for work already queued and hold later work until resume. */
  pause(): Promise<void> {
    const ready = this.tail;
    const gate = Promise.withResolvers<void>();
    this.resumePending = gate.resolve;
    this.tail = ready.then(() => gate.promise);
    return ready;
  }

  resume(): void {
    this.resumePending?.();
    this.resumePending = undefined;
  }
}

export async function openPreparedDocument<T>(a: {
  prepare(): Promise<T>;
  transition(operation: () => Promise<boolean>): Promise<boolean>;
  settle(): Promise<boolean>;
  refresh(prepared: T): Promise<T>;
  present(prepared: T): Promise<void>;
}): Promise<boolean> {
  const prepared = await a.prepare();
  return a.transition(async () => {
    if (!(await a.settle())) return false;
    const refreshed = await a.refresh(prepared);
    await a.present(refreshed);
    return true;
  });
}

interface SettleActions {
  documentId: DocumentId;
  autosave: boolean | (() => boolean);
  hasPath: boolean;
  allowDiscard?: boolean;
  flush(): Promise<FlushResult | null>;
  save(text: string): Promise<boolean>;
  choose(): Promise<"save" | "discard" | "cancel">;
  resolveUnavailable?(): Promise<"saved" | "discard" | "cancel">;
  resolveConflict?(): Promise<"saved" | "disk" | "copy" | "cancel">;
  resolveSaveFailure?(): Promise<"copy" | "cancel">;
}

export async function settleDocument(a: SettleActions): Promise<boolean> {
  const before = await a.flush();
  if (!before || before.documentId !== a.documentId || before.pendingImage) return false;
  const resolveChanged = async (buffer: FlushResult): Promise<boolean> => {
    if (!buffer.dirty && buffer.unavailable) return true;
    const choice = buffer.unavailable ? await a.resolveUnavailable?.() : await a.resolveConflict?.();
    if (!choice || choice === "cancel" || choice !== "saved" && a.allowDiscard === false) return false;
    const after = await a.flush();
    return after !== null && after.documentId === a.documentId && after.text === buffer.text &&
      (choice !== "disk" || !after.unavailable) &&
      (choice !== "saved" || (!after.dirty && !after.conflict && !after.unavailable));
  };
  if (before.unavailable || before.conflict) return resolveChanged(before);
  if (!before.dirty) return true;
  const autosave = typeof a.autosave === "function" ? a.autosave() : a.autosave;
  const choice = autosave && a.hasPath ? "save" : await a.choose();
  if (choice === "cancel" || choice === "discard" && a.allowDiscard === false) return false;
  if (choice === "save" && !(await a.save(before.text))) {
    const failed = await a.flush();
    if (!failed || failed.documentId !== a.documentId) return false;
    if (failed.unavailable || failed.conflict) return resolveChanged(failed);
    if (a.allowDiscard !== false && await a.resolveSaveFailure?.() === "copy") {
      const copied = await a.flush();
      return copied?.documentId === a.documentId && copied.text === failed.text;
    }
    return false;
  }
  const after = await a.flush();
  return after !== null && after.documentId === a.documentId && after.text === before.text &&
    !after.conflict && (choice === "discard" || !after.dirty);
}

export async function quitAfterSettle(a: {
  settle(): Promise<boolean>;
  cleanup(): Promise<void>;
  exit(): void;
  cancel?(): void;
}): Promise<boolean> {
  let completed = false;
  try {
    if (!(await a.settle())) return false;
    await a.cleanup();
    a.exit();
    completed = true;
    return true;
  } finally { if (!completed) a.cancel?.(); }
}

interface QuitWindow { quitFrozen?: boolean }
export function releaseQuitWindows<T extends QuitWindow>(windows: Iterable<T>, busy: (host: T, value: boolean) => void): void {
  for (const host of windows) { host.quitFrozen = false; busy(host, false); }
}
export async function settleAllWindows<T extends QuitWindow>(windows: Iterable<T>, busy: (host: T, value: boolean) => void, settle: (host: T) => Promise<boolean>): Promise<boolean> {
  const hosts = [...windows];
  for (const host of hosts) { host.quitFrozen = true; busy(host, true); }
  for (const host of hosts) if (!await settle(host)) return false;
  return true;
}
export async function prepareQuit(actions: {
  starting?: Promise<void>;
  pendingExports: ReadonlySet<Promise<void>>;
  closeRecovery(): Promise<void>;
  disposeExports(): Promise<void>;
  closeWaiters(): void;
  transport(): { drain(): Promise<void>; close(): void } | undefined;
  disposeRenderer(): Promise<void>;
  finish(): void;
  report(error: unknown): void;
}): Promise<void> {
  await actions.starting;
  const attempt = async (action: () => void | Promise<void>) => {
    try { await action(); } catch (error) { actions.report(error); }
  };
  await attempt(actions.closeRecovery);
  const pendingExports = actions.pendingExports;
  if (pendingExports.size) await attempt(async () => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    try {
      await Promise.race([
        Promise.allSettled(pendingExports),
        new Promise<never>((_resolve, reject) => {
          timer = setTimeout(() => reject(new Error("An export or print job did not finish before quit.")), 20_000);
        }),
      ]);
    } finally { clearTimeout(timer); }
  });
  await attempt(actions.disposeExports);
  await attempt(actions.closeWaiters);
  const transport = actions.transport();
  if (transport) {
    await attempt(() => transport.drain());
    await attempt(() => transport.close());
  }
  await attempt(actions.disposeRenderer);
  await attempt(actions.finish);
}

export function saveChangesPrompt(name: string, preserve: "move" | "share" | false = false) {
  return {
    type: "warning" as const,
    message: preserve ? `Save “${name}” before ${preserve === "move" ? "moving" : "sharing"}?` : `Save changes to “${name}”?`,
    detail: preserve ? "" : "Your changes will be lost if you don’t save them.",
    buttons: preserve ? ["Save", "Cancel"] : ["Save", "Don't Save", "Cancel"],
    defaultId: 0,
    cancelId: preserve ? 1 : 2,
  };
}
