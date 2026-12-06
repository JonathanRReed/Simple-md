/** The window, document and revision a render stream was opened for. */
export interface StreamOwner { sender: number; documentId: number; revisionId: number }

/**
 * The worker continues one stream at a time and numbers its streams from one again after a
 * restart. An owner gets a number that is never used twice, and only that owner can continue
 * the stream.
 */
export class StreamOwners {
  private sequence = 0;
  private live: { token: number; stream: number; owner: StreamOwner | undefined } | undefined;

  /** The worker stream that can still be continued. */
  get stream(): number | undefined { return this.live?.stream; }

  /** Replaces the live stream, as the worker does. Returns the number its owner continues it with. */
  open(stream: number, owner?: StreamOwner): number {
    this.live = { token: ++this.sequence, stream, owner };
    return this.live.token;
  }

  /**
   * The worker stream to continue. Undefined when the stream ended, was replaced, or was opened
   * for a revision the document has left. Throws for a stream that belongs to another window or
   * document, and leaves that stream untouched.
   */
  claim(token: number, owner?: StreamOwner): number | undefined {
    const live = this.live;
    if (live?.token !== token) return undefined;
    if (live.owner?.sender !== owner?.sender || live.owner?.documentId !== owner?.documentId) throw new Error("This render stream belongs to another document.");
    if (live.owner?.revisionId !== owner?.revisionId) { this.live = undefined; return undefined; }
    return live.stream;
  }

  /** The worker reported the end of this stream. */
  finish(stream: number): void { if (this.live?.stream === stream) this.live = undefined; }

  /** The document closed or moved to another window. */
  release(documentId: number): void { if (this.live?.owner?.documentId === documentId) this.live = undefined; }

  /** The worker is gone, and its stream with it. */
  reset(): void { this.live = undefined; }
}
