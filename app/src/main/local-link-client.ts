import { Worker } from "node:worker_threads";
import { MAX_LINK_CHECK_CHARS, isLinkCheckResult, type LinkCheckResult } from "../shared/link-check-result.js";

const IDLE_TIMEOUT_MS = 15_000;
const REQUEST_TIMEOUT_MS = 2500;

let worker: Worker | undefined;
let draining: Worker | undefined;
let busy = false;
let sequence = 0;
let idleTimer: NodeJS.Timeout | undefined;
let pending: { id: number; resolve: (value: LinkCheckResult) => void; reject: (error: Error) => void } | undefined;

function clearIdle(): void {
  if (!idleTimer) return;
  clearTimeout(idleTimer);
  idleTimer = undefined;
}

function terminate(target: Worker, waitForExit = false): void {
  clearIdle();
  if (worker === target) worker = undefined;
  if (waitForExit) {
    draining = target;
    target.once("exit", () => { if (draining === target) draining = undefined; });
  }
  target.unref();
  void target.terminate().catch(() => {});
}

function scheduleIdle(target: Worker): void {
  clearIdle();
  target.unref();
  idleTimer = setTimeout(() => {
    idleTimer = undefined;
    if (!busy && worker === target) terminate(target);
  }, IDLE_TIMEOUT_MS);
  idleTimer.unref();
}

function ensureWorker(): Worker {
  if (worker) return worker;
  const created = new Worker(new URL("./local-link-worker.mjs", import.meta.url));
  created.on("message", (msg: unknown) => {
    const current = pending;
    if (worker !== created || !current) return;
    if (typeof msg !== "object" || msg === null || !("id" in msg) || msg.id !== current.id) {
      pending = undefined;
      busy = false;
      terminate(created);
      current.reject(new Error("Invalid link check response."));
      return;
    }
    pending = undefined;
    busy = false;
    if ("error" in msg && typeof msg.error === "string") {
      scheduleIdle(created);
      current.reject(new Error(msg.error));
      return;
    }
    if ("value" in msg && isLinkCheckResult(msg.value)) {
      scheduleIdle(created);
      current.resolve(msg.value);
      return;
    }
    terminate(created);
    current.reject(new Error("Invalid link check response."));
  });
  created.on("error", (error) => {
    const current = pending;
    if (worker === created) {
      pending = undefined;
      busy = false;
    }
    terminate(created);
    current?.reject(error instanceof Error ? error : new Error(String(error)));
  });
  created.on("exit", () => {
    const current = pending;
    if (worker === created) {
      pending = undefined;
      busy = false;
      worker = undefined;
      clearIdle();
    }
    current?.reject(new Error("The link checker stopped."));
  });
  created.unref();
  worker = created;
  return created;
}

export function close(): void {
  const current = pending;
  pending = undefined;
  busy = false;
  if (worker) terminate(worker);
  current?.reject(new Error("The link checker stopped."));
}

export async function checkLinks(text: string, file: string | null, mdx: boolean, logicalPath?: string): Promise<LinkCheckResult> {
  // A blocked filesystem call can outlive termination. Keep at most one checker alive.
  if (busy || draining || text.length > MAX_LINK_CHECK_CHARS) return { issues: [], incomplete: true };
  clearIdle();
  busy = true;
  const target = ensureWorker();
  target.ref();
  const id = ++sequence;
  const { promise, resolve, reject } = Promise.withResolvers<LinkCheckResult>();
  pending = { id, resolve, reject };
  const timer = setTimeout(() => {
    if (pending?.id !== id) return;
    pending = undefined;
    busy = false;
    terminate(target, true);
    resolve({ issues: [], incomplete: true });
  }, REQUEST_TIMEOUT_MS);
  timer.unref();
  try {
    target.postMessage({ id, text, file, mdx, logicalPath });
    return await promise;
  } finally {
    clearTimeout(timer);
    if (pending?.id === id) {
      pending = undefined;
      busy = false;
      if (worker === target) scheduleIdle(target);
    }
  }
}
