import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { parseOpenUrl } from "./cli-protocol.js";
import { isMarkdown } from "./files.js";
import { opensInSource } from "../shared/open-policy.js";

export type OpenRequest = { kind: "file"; path: string } | ({ kind: "url" } & ReturnType<typeof parseOpenUrl>);

export function urlOpenRequest(value: string, failed: (error: unknown) => void): OpenRequest[] {
  try { return [{ kind: "url", ...parseOpenUrl(value) }]; }
  catch (error) { failed(error); return []; }
}

export function openArgs(argv: readonly string[], cwd: string, failed: (error: unknown) => void, isFile: (file: string) => boolean = file => { try { return fs.statSync(file).isFile(); } catch { return false; } }): OpenRequest[] {
  let literal = false;
  return argv.slice(1).flatMap((arg): OpenRequest[] => {
    if (arg === "--") { literal = true; return []; }
    if (!literal && arg.startsWith("-")) return [];
    if (/^simplemd:/i.test(arg)) return urlOpenRequest(arg, failed);
    let file: string;
    if (/^file:/i.test(arg)) {
      try {
        const url = new URL(arg);
        if (!/^file:\//i.test(arg) || url.hostname || url.search || url.hash) return [];
        file = fileURLToPath(url);
      } catch { return []; }
    } else file = path.resolve(cwd, arg);
    return (isMarkdown(file) || opensInSource(file)) && isFile(file) ? [{ kind: "file", path: file }] : [];
  });
}
/** Events arriving during drain join its tail. Each request runs in arrival order. */
export class OpenRequests {
  private pending: OpenRequest[] = [];
  private ready = false;
  private tail: Promise<void> = Promise.resolve();
  constructor(private readonly open: (request: OpenRequest) => Promise<unknown>, private readonly failed: (error: unknown) => void = console.error) {}
  add(requests: readonly OpenRequest[]): void {
    for (const request of requests) {
      if (!this.ready) this.pending.push(request);
      else this.enqueue(request);
    }
  }
  private enqueue(request: OpenRequest): void { this.tail = this.tail.then(async () => { await this.open(request); }).catch(this.failed); }
  async start(): Promise<void> {
    this.ready = true;
    for (const request of this.pending.splice(0)) this.enqueue(request);
    while (true) { const tail = this.tail; await tail; if (tail === this.tail) return; }
  }
  get size(): number { return this.pending.length; }
}
