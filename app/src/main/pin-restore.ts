/**
 * The pinned files of a launch, each loaded on its own. A slow or missing pin holds up neither
 * the document the user asked for nor the other pins. Results are handed out in pin order.
 */
export class PinRestore<T> {
  private readonly slots: { file: string; state: "loading" | "ready" | "done"; value?: T }[];
  /** Resolves when every pin has loaded or failed. It never rejects. */
  readonly settled: Promise<void>;

  constructor(files: readonly string[], load: (file: string) => Promise<T | undefined>) {
    this.slots = files.map(file => ({ file, state: "loading" }));
    this.settled = Promise.all(this.slots.map(async slot => {
      let value: T | undefined;
      // A pin that cannot be loaded is not restored. It stays pinned for the next launch.
      try { value = await load(slot.file); } catch { value = undefined; }
      if (slot.state !== "loading") return;
      if (value === undefined) slot.state = "done";
      else { slot.state = "ready"; slot.value = value; }
    })).then(() => {});
  }

  /** The pins that have loaded and were not handed out yet, in pin order. It never waits. */
  takeReady(): { file: string; value: T }[] {
    const ready = this.slots.filter(slot => slot.state === "ready");
    for (const slot of ready) slot.state = "done";
    return ready.map(slot => ({ file: slot.file, value: slot.value! }));
  }

  /** The last loaded pin that was not handed out, for a launch that asked for no document. */
  last(): string | undefined {
    return this.slots.findLast(slot => slot.state === "ready")?.file;
  }

  /** Leaves this pin to an ordinary open. */
  skip(file: string): void {
    for (const slot of this.slots) if (slot.file === file) { slot.state = "done"; slot.value = undefined; }
  }
}
