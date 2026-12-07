import type { OpenIntent } from "../shared/types.js";

/**
 * The document named at launch, read and sent to the render worker before the window exists.
 * `read` and `render` run inside `offer` without waiting: the event loop does not turn again
 * until the window is on screen, and the worker renders on its own thread meanwhile.
 */
export class LaunchPrefetch<Read, Render> {
  private entry: { file: string; intent: OpenIntent; read: Read; render: Promise<Render> | undefined } | undefined;
  private offered = false;

  constructor(
    private readonly read: (file: string) => Read | undefined,
    private readonly render: (file: string, read: Read, intent: OpenIntent) => Promise<Render> | undefined,
  ) {}

  /** Only the first document of a launch is prepared early. Later ones open after it has painted. */
  offer(file: string, intent: OpenIntent): boolean {
    if (this.offered) return false;
    this.offered = true;
    let read: Read | undefined;
    // A file that cannot be read here is read again by the ordinary open, which reports the error.
    try { read = this.read(file); } catch { return false; }
    if (read === undefined) return false;
    let render: Promise<Render> | undefined;
    try { render = this.render(file, read, intent); } catch { render = undefined; }
    // The open that takes this render observes its failure. Until then it is not an unhandled one.
    render?.catch(() => {});
    this.entry = { file, intent, read, render };
    return true;
  }

  /** The prepared document, once, and only for an open of the same file with the same intent. */
  take(file: string, intent: OpenIntent): { read: Read; render: Promise<Render> | undefined } | undefined {
    const entry = this.entry;
    if (!entry || entry.file !== file || entry.intent !== intent) return undefined;
    this.entry = undefined;
    return { read: entry.read, render: entry.render };
  }

  /** What was prepared and never opened, so the caller can release its render. */
  discard(): Promise<Render> | undefined {
    const render = this.entry?.render;
    this.entry = undefined;
    return render;
  }
}
