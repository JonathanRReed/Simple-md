import { makeDocumentId, type DocumentId, type OpenIntent } from "../shared/types.js";
import { DocumentSession } from "./document-session.js";
import { matchesOpenPath } from "./open-path.js";
import { refreshMountedVolumes } from "./files.js";

/** Sessions being prepared coexist with the visible document until opening succeeds. */
export class DocumentRegistry {
  private readonly sessions = new Map<DocumentId, DocumentSession>();
  private nextId = 0;
  private revalidation: ReturnType<typeof setTimeout> | undefined;
  constructor(
    private readonly removed?: (id: DocumentId) => void,
    private readonly releaseRender?: (file: string | null) => void,
  ) {}

  create(file: string | null, text: string, intent: OpenIntent = "edit", reason?: string): DocumentSession {
    const session = new DocumentSession(makeDocumentId(this.nextId++), file, text, intent, reason);
    // Starting or stopping one watcher can cost the others an event. Look at every document again shortly after.
    session.onWatchersChanged = () => {
      clearTimeout(this.revalidation);
      this.revalidation = setTimeout(() => this.revalidate(), 100);
      this.revalidation.unref?.();
    };
    session.onPathChanged = previous => this.releaseUnusedRender(previous);
    this.sessions.set(session.documentId, session);
    return session;
  }
  get(id: DocumentId): DocumentSession | undefined { return this.sessions.get(id); }
  async findOpenPath(tabs: readonly DocumentId[], absolute: string, canonical: string): Promise<DocumentSession | undefined> {
    for (const id of tabs) {
      const session = this.get(id);
      if (session && await matchesOpenPath(session, absolute, canonical)) return session;
    }
  }
  /** Looks at every open file again: one stat each unless a file changed. Lost events and volumes that send none heal here. */
  revalidate(rearm = false): void {
    if (rearm) refreshMountedVolumes();
    for (const session of this.sessions.values()) session.revalidate(rearm);
  }
  remove(id: DocumentId): void {
    const session = this.sessions.get(id);
    session?.dispose();
    this.sessions.delete(id);
    this.removed?.(id);
    if (session) this.releaseUnusedRender(session.path);
  }
  private releaseUnusedRender(file: string | null): void {
    for (const session of this.sessions.values()) if (session.path === file) return;
    this.releaseRender?.(file);
  }
  dispose(): void { clearTimeout(this.revalidation); for (const session of this.sessions.values()) session.dispose(); this.sessions.clear(); }
}
