import { FOLLOW_CAP, FOLLOW_CHUNK_CAP } from "./cli-protocol.js";

const RENDER_INTERVAL = 125;
type Publish = (text: string, done: boolean) => Promise<void>;

/** Retain one unsaved snapshot and deliver it to at most one render at a time. */
export class FollowInput {
  private text = "";
  private bytes = 0;
  private lastText = "";
  private nextRender = 0;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private rendering = false;
  private ending = false;
  private finished = false;
  private publish?: Publish;

  constructor(private readonly complete: (error?: unknown) => void) {}

  subscribe(publish: Publish): void {
    this.publish = publish;
    this.schedule();
  }

  receive(chunk: string): void {
    const bytes = Buffer.byteLength(chunk);
    if (this.ending || !bytes || bytes > FOLLOW_CHUNK_CAP || chunk.includes("\0")) throw new Error("Invalid follow chunk.");
    if (this.bytes + bytes > FOLLOW_CAP) throw new Error("Follow input exceeds 1 MiB.");
    this.bytes += bytes;
    this.text += chunk;
    this.schedule();
  }

  end(): void {
    this.ending = true;
    this.schedule();
  }

  private schedule(): void {
    if (!this.publish || this.timer || this.rendering || this.finished || !this.ending && this.text === this.lastText) return;
    this.timer = setTimeout(() => {
      this.timer = undefined;
      void this.flush();
    }, Math.max(0, this.nextRender - performance.now()));
  }

  private async flush(): Promise<void> {
    this.rendering = true;
    const text = this.text, done = this.ending;
    try {
      await this.publish!(text, done);
      this.nextRender = performance.now() + RENDER_INTERVAL;
      this.lastText = text;
      if (done) { this.finished = true; this.complete(); }
    } catch (error) {
      this.finished = true;
      this.complete(error);
    } finally {
      this.rendering = false;
      this.schedule();
    }
  }
}
