import { configDefaults, type UserSettings } from "./config-schema.js";
export type DocumentId = number & { readonly __brand: "DocumentId" };
export type PaneId = number & { readonly __brand: "PaneId" };
export type RevisionId = number & { readonly __brand: "RevisionId" };
export type RequestId = number & { readonly __brand: "RequestId" };

const validId = (value: unknown): value is number => typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
export const isDocumentId = (value: unknown): value is DocumentId => validId(value);
export const isPaneId = (value: unknown): value is PaneId => validId(value);
export const isRevisionId = (value: unknown): value is RevisionId => validId(value);
export const isRequestId = (value: unknown): value is RequestId => validId(value);

export function makeDocumentId(value: number): DocumentId {
  if (!isDocumentId(value)) throw new TypeError("Invalid document ID.");
  return value;
}
export function makePaneId(value: number): PaneId {
  if (!isPaneId(value)) throw new TypeError("Invalid pane ID.");
  return value;
}
export function makeRevisionId(value: number): RevisionId {
  if (!isRevisionId(value)) throw new TypeError("Invalid revision ID.");
  return value;
}
export function makeRequestId(value: number): RequestId {
  if (!isRequestId(value)) throw new TypeError("Invalid request ID.");
  return value;
}

export type ThemeSetting = "system" | "light" | "dark";
export type EditMode = "live" | "split" | "source";
export type ViewMode = "read" | EditMode;
export type ReadingWidth = "narrow" | "normal" | "wide";
export type Typeface = "sans" | "serif";

export interface Settings extends UserSettings {
  zenMode: boolean;
  systemAccent?: string;
  zoom: number;
  // Legacy layout values remain readable for first-run migration.
  width: ReadingWidth;
  typeface: Typeface;
  recents: string[];
  pinnedPaths: string[];
  /** The empty window's offer to open Markdown files was hidden. It stays hidden. */
  defaultAppOfferDismissed: boolean;
  bounds?: { x: number; y: number; width: number; height: number };
}

export const DEFAULT_SETTINGS: Settings = {
  ...configDefaults, zenMode: false, zoom: 1, width: "normal", typeface: "serif", recents: [], pinnedPaths: [], defaultAppOfferDismissed: false,
};

export const ZOOM_MIN = 0.7;
export const ZOOM_MAX = 1.8;

/** "read" opens the reading view; "edit" goes straight into the editor. */
export type OpenIntent = "read" | "edit";

export type { RenderedBlock } from "./render-core.js";
import type { RenderedBlock } from "./render-core.js";

export interface DocPayload {
  /** A tab that was restored but never shown. It carries a name only: the window asks for the document when the tab is first shown. */
  dormant?: true;
  firstAutosaveAllowed?: boolean;
  initialMode?: EditMode;
  initialLocation?: DocumentLocation;
  savedText?: string;
  dirty?: boolean;
  revisionId: RevisionId;
  paneId: PaneId;
  stream?: number;
  followTail?: boolean;
  mdx?: import("./render-core.js").MdxResult;
  readOnlyReason?: string;
  reviewLocked?: boolean;
  documentId: DocumentId;
  path: string | null;
  /** Original spelling of a link target when path is the checked disk path. */
  logicalPath?: string;
  name: string;
  text: string;
  blocks: RenderedBlock[];
  title: string;
  intent: OpenIntent;
  /** file: URL of the document's folder with a trailing slash, for resolving relative images. */
  baseUrl: string | null;
}

export interface FollowUpdate {
  revisionId: RevisionId;
  text: string;
  done: boolean;
  blocks?: RenderedBlock[];
  mdx?: DocPayload["mdx"];
}

export const FOLLOW_NOTICE = "Reading stdin";

export const ENCODING_NOTICE = "Not a UTF-8 text file. Read only.";

export type DiskChange =
  | { kind: "text"; text: string; changeId?: number; readOnlyReason?: string; message?: string }
  | { kind: "permissions"; readOnlyReason?: string }
  | { kind: "unavailable"; message: string; readOnlyReason?: string };

export interface FlushResult {
  unavailable?: boolean;
  pendingImage?: boolean;
  revisionId: RevisionId;
  documentId: DocumentId;
  conflict: boolean;
  dirty: boolean;
  text: string;
}

export interface SaveResult {
  moved?: boolean;
  unavailableReason?: string;
  metadataCopyFailed?: boolean;
  revisionId: RevisionId;
  documentId: DocumentId;
  path: string;
  logicalPath?: string;
  name: string;
  baseUrl: string;
  text: string;
}

export type Command =
  | "share" | "copy-path" | "copy-relative-path" | "duplicate-file" | "rename-move"
  | "reopen-closed-tab" | "close-other-tabs" | "close-tabs-below" | "default-markdown-app"
  | "find-replace"
  | "go-to-line"
  | "block-heading-1"
  | "block-heading-2"
  | "block-heading-3"
  | "block-heading-4"
  | "block-heading-5"
  | "block-heading-6"
  | "block-body"
  | "block-bullet-list"
  | "block-number-list"
  | "block-task-list"
  | "block-quote"
  | "block-code-block"
  | "block-rule"
  | "block-footnote"
  | "table-row-above"
  | "table-row-below"
  | "table-column-left"
  | "table-column-right"
  | "table-delete-row"
  | "table-delete-column"
  | "table-row-up"
  | "table-row-down"
  | "table-align-left"
  | "table-align-center"
  | "table-align-right"
  | "table-align-none"
  | "table-format"
  | "table-insert-table"
  | "insert-image"
  | "copy-markdown"
  | "copy-html"
  | "copy-formatted"
  | "paste-markdown"
  | "toggle-review-lock"
  | "check-local-links"
  | "fold"
  | "unfold"
  | "fold-all"
  | "unfold-all"

  | "open-quickly"
  | "toggle-zen"
  | "toggle-pin-tab"
  | "close-pinned-tab"
  | "toggle-tab-sidebar"
  | "folder-files" | "next-folder-file" | "previous-folder-file"
  | "mark-seen"
  | "toggle-head-changes"
  | "next-change"
  | "previous-change"
  | "follow-tail"
  | "open-tasks"
  | "close-tab"
  | "move-tab-window"
  | "next-tab"
  | "previous-tab"
  | "last-active-tab"
  | "split-panes"
  | "stack-panes"
  | "focus-pane"
  | "preferences"
  | "new"
  | "save"
  | "save-as"
  | "toggle-edit"
  | "mode-read"
  | "mode-live"
  | "mode-split"
  | "mode-source"
  | "undo"
  | "redo"
  | "find-next"
  | "find-previous"
  | "find"
  | "use-selection-find"
  | "palette"
  | "outline"
  | "zoom-in"
  | "zoom-out"
  | "zoom-reset"
  | "export-pdf"
  | "export-html"
  | "print"
  | "nav-back"
  | "nav-forward"
  | "toggle-task"
  | "reveal"
  | "format-bold"
  | "format-italic"
  | "format-code"
  | "format-link"
  | "format-strike";

/** Above this many characters the Live Preview is switched off so typing stays instant. */
export const LIVE_MAX_CHARS = 250_000;
/** Above this size the footer shows no counts: a count is not worth parsing megabytes of text for. */
export const PROSE_COUNT_MAX_CHARS = 2_000_000;

export type DocumentLocation = { kind: "line"; line: number } | { kind: "heading"; heading: string; focus?: boolean } | { kind: "start" };
