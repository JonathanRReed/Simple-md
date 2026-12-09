import { Worker } from "node:worker_threads";
import { MAX_LINK_CHECK_CHARS, isLinkCheckResult, type LinkCheckResult } from "../shared/link-check-result.js";

let active: Worker | undefined;

export async function checkLinks(text: string, file: string | null, mdx: boolean, logicalPath?: string): Promise<LinkCheckResult> {
  // A blocked filesystem call can outlive termination. Keep at most one checker alive.
  if (active || text.length > MAX_LINK_CHECK_CHARS) return { issues: [], incomplete: true };
  const worker = active = new Worker(new URL("./local-link-worker.mjs", import.meta.url), { workerData: { text, file, mdx, logicalPath } });
  const { promise, resolve, reject } = Promise.withResolvers<LinkCheckResult>();
  const timer = setTimeout(() => resolve({ issues: [], incomplete: true }), 2500);
  const release = () => { if (active === worker) active = undefined; };
  worker.once("message", value => {
    release();
    if (isLinkCheckResult(value)) resolve(value);
    else reject(new Error("Invalid link check response."));
  });
  worker.once("error", reject);
  worker.once("exit", () => {
    release();
    reject(new Error("The link checker stopped."));
  });
  worker.unref();
  try { return await promise; }
  finally {
    clearTimeout(timer);
    void worker.terminate().catch(() => {});
    worker.unref();
  }
}
