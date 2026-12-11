import type { HighlightState, GitChangesStatus } from "../shared/change-highlights.js";
import type { TabLayoutState } from "../shared/tab-layout.js";
import { type RenderedHtml } from "../shared/render-tree.js";
import type { DiskChange, DocumentId, PaneId, RevisionId, RequestId, Command, DocPayload, FlushResult, Settings, SaveResult } from "../shared/types.js";
import type { DocumentEdit } from "../shared/document-edit.js";

export interface Bridge {
  setChromeVisible(visible: boolean): void;
  moveTab(id: DocumentId, pinned: boolean, before?: DocumentId): Promise<void>;
  readFindText(): Promise<string>;
  writeFindText(text: string): Promise<void>;
  onContextMenu(cb: (context: import("../shared/native-context.js").NativeContext) => void): void;
  contextMenu(context: import("../shared/native-context.js").NativeContext, id: DocumentId, heading?: string, viewImage?: boolean, copyTable?: boolean): Promise<import("../shared/native-context.js").ContextResult>;
  onLayout(cb: (layout: TabLayoutState) => void): void;
  onNavigate(cb: (id: DocumentId, target: import("../shared/types.js").DocumentLocation) => void): void;
  onClosed(cb: (id: DocumentId, remember?: boolean) => void): void;
  releaseView(id: DocumentId): void;
  activateTab(id: DocumentId): Promise<void>;
  paneMode(id: PaneId, mode: import("../shared/types.js").ViewMode): void;
  focusPane(id: PaneId): Promise<void>;
  /** The document of a restored tab that this window was only told the name of. */
  wake(id: DocumentId): Promise<DocPayload>;
  pinMounted(id: DocumentId): void;
  closeTab(id: DocumentId): Promise<boolean>;
  tabContextMenu(id: DocumentId): Promise<void>;
  platform?: string;
  ready(): Promise<{ settings: Settings; platform: string; accent: string }>;
  onDoc(cb: (doc: DocPayload) => void): void;
  onSaved(cb: (result: SaveResult) => void): void;
  onTransition(cb: (busy: boolean) => void): void;
  perfMarker(documentId: DocumentId, marker: string): void;
  documentReady(documentId: DocumentId): void;
  edit(change: DocumentEdit, documentId: DocumentId, revisionId: RevisionId): Promise<boolean>;
  editing(documentId: DocumentId): void;
  acceptDisk(value: string | number, documentId: DocumentId, automatic?: boolean, revision?: RevisionId): Promise<boolean | RevisionId>;
  changes(documentId: DocumentId, revisionId: RevisionId): Promise<HighlightState>;
  markSeen(documentId: DocumentId, revisionId: RevisionId, watchOnly?: boolean): Promise<boolean>;
  gitStatus(documentId: DocumentId): Promise<GitChangesStatus>;
  headChanges(documentId: DocumentId, enabled: boolean): Promise<GitChangesStatus>;
  onSettings(cb: (s: Settings) => void): void;
  /** A line from the app, shown as a toast. Absent in test bridges. */
  onNotice?(cb: (message: string) => void): void;
  onCommand(cb: (cmd: Command, documentId?: DocumentId) => void): void;
  onDiskChanged(cb: (change: DiskChange, documentId: DocumentId) => void): void;
  onFollow(cb: (id: DocumentId, update: import("../shared/types.js").FollowUpdate) => void): void;
  onFlushRequest(cb: (id: RequestId, documentId: DocumentId) => void): void;
  onPrintDoc(cb: (doc: DocPayload, settings: Settings) => void): void;
  flushResponse(id: RequestId, result: FlushResult): void;
  setDirty(dirty: boolean, documentId: DocumentId, revisionId: RevisionId): void;
  printReady(error?: string): void;
  mdxRanges(text: string | undefined, documentId: DocumentId, revisionId: RevisionId): Promise<import("../shared/render-core.js").MdxResult>;
  nextBlocks(stream: number, documentId: DocumentId): Promise<import("../shared/block-update.js").BlockUpdate>;
  renderBlocks(text: string | undefined, documentId: DocumentId, revisionId: RevisionId): Promise<import("../shared/render-core.js").RenderedBlocks>;
  renderFragment(text: string, documentId: DocumentId, revisionId: RevisionId): Promise<RenderedHtml>;
  save(text: string, forceDialog: boolean, documentId: DocumentId, recreate?: boolean): Promise<SaveResult | null>;
  setReviewLocked(id: DocumentId, locked: boolean, revision: RevisionId): Promise<boolean>;
  onReviewLock?(cb: (id: DocumentId, locked: boolean) => void): void;
  saveCopy(text: string, documentId: DocumentId): Promise<string | null>;
  proseCounts(text: string, selection: import("./source-edit.js").SourceSelection | undefined, mdx: boolean, id: DocumentId, revision: RevisionId, selectedText?: string): Promise<import("../shared/prose-count.js").ProseCounts | null>;
  menuCommands(): Promise<import("../shared/commands.js").MenuCommand[]>;
  invokeMenu(id: string): Promise<void>;
  renderClipboard(text: string, id: DocumentId, revision: RevisionId): Promise<import("../shared/types.js").RenderedBlock[]>;
  checkLocalLinks(id: DocumentId, revision: RevisionId): Promise<import("../shared/link-check-result.js").LinkCheckResult>;
  pasteMarkdown(documentId: DocumentId): Promise<import("../shared/html-to-markdown.js").MarkdownPaste | null>;
  readImageStatus(url: string, documentId: DocumentId): Promise<"missing" | "blocked">;
  writeClipboard(text: string, html?: string): Promise<void>;
  pickImage(documentId: DocumentId): Promise<string | null>;
  insertDroppedImage(file: File, documentId: DocumentId): Promise<string | null | undefined>;
  saveImage(bytes: Uint8Array, ext: string, documentId: DocumentId): Promise<string | null>;
  prepareDragExport(text: string, documentId: DocumentId, revisionId: RevisionId, format: "html" | "pdf"): Promise<{ token: string; name: string; expiresAt: number } | null>;
  startDragExport(documentId: DocumentId, revisionId: RevisionId, token: string): void;
  exportPdf(text: string, documentId: DocumentId): Promise<void>;
  exportHtml(text: string, documentId: DocumentId): Promise<void>;
  print(text: string, documentId: DocumentId): Promise<void>;
  onQuicklyResults(cb: (request: number, matches: import("../shared/open-quickly.js").QuicklyMatch[]) => void): () => void;
  quicklyQuery(query: string, scope: import("../shared/open-quickly.js").QuicklyScope, request: number): Promise<import("../shared/open-quickly.js").QuicklyMatch[]>;
  quicklyClose(): void;
  quicklyOpen(path: string, otherPane: boolean): Promise<boolean>;
  /** The Markdown files beside a document, or null when the folder cannot be read. Absent in test bridges. */
  folderFiles?(documentId: DocumentId): Promise<import("../shared/folder-files.js").FolderListing | null>;
  onFolderChanged?(cb: (documentId: DocumentId) => void): void;
  onHeadChanged?(cb: (documentId: DocumentId) => void): void;
  openDialog(): Promise<void>;
  openPath(p: string, intent?: "read" | "edit", inPlace?: boolean, documentId?: DocumentId, logicalPath?: string): Promise<boolean>;
  openLink(href: string, intent?: "read" | "edit", newTab?: boolean, documentId?: DocumentId, keyboard?: boolean): Promise<boolean>;
  setSettings(patch: Partial<Settings>): Promise<void>;
  /** Whether Markdown files already open here, or null when this copy cannot tell. Absent in test bridges. */
  defaultAppStatus?(): Promise<boolean | null>;
  command(cmd: Command, documentId?: DocumentId): void;
  hide(): void;
  pathForFile(f: File): string;
}

declare global {
  interface Window {
    simplemd: Bridge;
  }
}

export const bridge = (): Bridge => window.simplemd;
