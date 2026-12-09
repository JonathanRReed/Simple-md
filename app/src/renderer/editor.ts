import { livePreviewOff } from "../shared/live-preview.js";
import { githubStrikethrough, inlineTransaction, type FormatKind } from "./inline-commands.js";
export type { FormatKind } from "./inline-commands.js";
import { listKeymap, markdownEditingKeymap, mdxCommentTokens, wrapSelectionInput, writingKeymap } from "./editor-bindings.js";
import type { BlockCommand } from "./block-commands.js";
import { tableEdit, type TableCommand } from "./table-source.js";
import { sourceTransaction, sourceSelection, sourcePosition, editorLineStart, type EditorPos } from "./source-transaction.js";
import { writingFolding, runFold, type FoldCommand } from "./folding.js";
import { insertSource, type SourceOffset, type SourceSelection } from "./source-edit.js";
import { pasteLink } from "./paste-context.js";
import { deriveOutline, type OutlineItem } from "./outline-model.js";
import type { SourceAnchor } from "./scroll-sync.js";
import type { TextChange } from "../shared/document-edit.js";
import type { MarkdownPaste } from "../shared/html-to-markdown.js";
import { changeMarks, setChangeMarks } from "./change-marks.js";
import type { BlockChanges } from "../shared/change-highlights.js";
import { retainEditorState, writingHistory } from "./editor-history.js";
import { spellingReplacement, spellingScope } from "./spelling.js";
import type { ContextResult, NativeContext } from "../shared/native-context.js";
import type { MdxResult } from "../shared/render-core.js";
import { mdxRangesField, mdxSyntax, setMdxRanges } from "./mdx-syntax.js";
import { editorMdxRanges } from "./mdx-positions.js";
import { closeBrackets } from "@codemirror/autocomplete";
import { historyField, isolateHistory, redo, undo } from "@codemirror/commands";
import { html } from "@codemirror/lang-html";
import { markdown, markdownLanguage } from "@codemirror/lang-markdown";
import { languages } from "@codemirror/language-data";
import { bracketMatching, ensureSyntaxTree, foldState, syntaxTree, indentOnInput, syntaxHighlighting } from "@codemirror/language";
import { SearchQuery, setSearchQuery, openSearchPanel, search, findNext, findPrevious, gotoLine } from "@codemirror/search";
import { Compartment, EditorState, Prec, Transaction } from "@codemirror/state";
import { EditorView, drawSelection, dropCursor, keymap, lineNumbers } from "@codemirror/view";
import { classHighlighter } from "@lezer/highlight";
import { type EditMode } from "../shared/types.js";
import { type LiveHost, clearLiveCache, frontmatterExtension, liveExtension } from "./live.js";
import { tableKeymap } from "./tables.js";
import { codeFont } from "./code-font.js";
import { headingLabel } from "./editor-headings.js";
import { editorFindCount } from "./editor-find-count.js";
import { editorText } from "./editor-text.js";
import { byteText, parseByteText, restoreByteText } from "./byte-text.js";
import { metadataEnd } from "./metadata.js";

// Load markdown-it only when a block command needs it. The render worker parses MDX.
let blockCommands: typeof import("./block-commands.js") | undefined;
let blockCommandsLoading: Promise<typeof import("./block-commands.js")> | undefined;
export function loadBlockCommands(): Promise<typeof import("./block-commands.js")> {
  return blockCommandsLoading ??= import("./block-commands.js").then(module => blockCommands = module);
}

export interface EditorSnapshot {
  state: EditorState;
  scroll: ReturnType<EditorView["scrollSnapshot"]>;
  /** The lines that were drawn. Live decorates these first when the tab comes back. */
  viewport?: { from: number; to: number };
}

export interface EditorOptions {
  text: string;
  filename?: string;
  isMdx?(): boolean;
  snapshot?: EditorSnapshot;
  mdx?: MdxResult;
  parseMdx?(source: string): Promise<MdxResult | null>;
  onBlockError?(): void;
  mode: EditMode;
  host: LiveHost;
  /** Wrap long lines in Source and Side by side. Default on. Live always wraps. */
  sourceWrap?: boolean;
  /** Line numbers in Source and Side by side. Default off. Live never shows them. */
  sourceLineNumbers?: boolean;
  /** Modal vim key bindings; applies in every edit mode. Default off. */
  vim?: boolean;
  onChange(text: string, changes?: readonly TextChange[]): void;
  onSelectionChange?(): void;
  onScroll(): void;
  onOutlineChange?(): void;
  onLiveFallback?(off: boolean): void;
  onImages(files: File[], dropped: boolean): Promise<string | null>;
  onImageNotInserted?(markdown: string): void;
}

export interface Heading {
  level: number;
  text: string;
  pos: EditorPos;
}

export interface EditorHandle {
  contextMenu(context: NativeContext, request: () => Promise<ContextResult>): Promise<void>;
  getText(): string;
  snapshot(): EditorSnapshot;
  setChanges(changes: BlockChanges): void;
  scrollToLine(line: number): void;
  setMdx(source: string, result: MdxResult): void;
  /** Replaces the document while keeping the cursor and scroll position near where they were. */
  setText(text: string, addToHistory?: boolean): void;
  setEditable(editable: boolean, pauseInsertions?: boolean): void;
  cancelInsertions(): void;
  hasPendingImage(): boolean;
  setMode(mode: EditMode): void;
  setVim(on: boolean): void;
  setSourceLayout(wrap: boolean, lineNumbers: boolean): void;
  focus(): void;
  refreshLayout(): void;
  format(kind: FormatKind): void;
  block(command: BlockCommand): void;
  table(command: TableCommand): void;
  inTable(): boolean;
  fold(command: FoldCommand): void;
  sourceSelection(): SourceSelection<SourceOffset>;
  /** `caret` is an offset into the inserted text. Without it the caret goes after the text. */
  insertAsync(getText: () => Promise<string | MarkdownPaste | null>, caret?: number, image?: boolean): Promise<void>;
  replace(): void;
  goToLine(): void;
  selection(): string;
  find(text?: string): void;
  findNext(backwards?: boolean): void;
  undo(): void;
  redo(): void;
  headings(): Heading[];
  outlineItems(levels: number): OutlineItem<EditorPos>[];
  outlineOffset(pos: EditorPos): number;
  goTo(pos: EditorPos): void;
  goToSourceLine(line: number): void;
  scrollFraction(): number;
  sourceAnchor(): SourceAnchor;
  restoreAnchor(anchor: SourceAnchor, placeCaret?: boolean): void;
  scroller: HTMLElement;
  destroy(): void;
}

const IMAGE_TYPES = /^image\/(png|jpe?g|gif|webp|svg\+xml|avif)$/;

export function createEditor(parent: HTMLElement, opts: EditorOptions): EditorHandle {
  const initial = parseByteText(opts.text);
  const liveSlot = new Compartment();
  const layoutSlot = new Compartment();
  let sourceWrap = opts.sourceWrap ?? true, sourceLineNumbers = opts.sourceLineNumbers ?? false;
  // Live is prose: it always wraps and never has line numbers. A commit message keeps its plain layout.
  const layoutFor = (m: EditMode) => {
    const source = m !== "live" && !gitCommit;
    return [...(source && !sourceWrap ? [] : [EditorView.lineWrapping]), ...(source && sourceLineNumbers ? [lineNumbers()] : []),
      EditorView.editorAttributes.of({ "data-wrap": source && !sourceWrap ? "off" : "on", "data-line-numbers": String(source && sourceLineNumbers) })];
  };
  const historySlot = new Compartment();
  const vimSlot = new Compartment();
  const editableSlot = new Compartment();
  const edgeScrollSlot = new Compartment();
  let edgeScrollSequence = 0;
  let edgeScrollActive = false;
  let followEditorEnd = false;
  let edgeScrollQueued = false;
  let mode = opts.mode;
  let vimOn = opts.vim ?? false;
  let silent = false;
  let destroyed = false;
  let vimSeq = 0;
  let contextPosition: number | null = null;
  const findCount = editorFindCount();
  let parsedMdx = opts.mdx && !opts.snapshot ? { source: opts.text, result: opts.mdx } : undefined;
  const insertions = new Set<{ from: number; to: number; image: boolean }>();
  let insertionPause: ReturnType<typeof Promise.withResolvers<void>> | undefined;

  const gitCommit = /(?:^|[/\\])(?:COMMIT_EDITMSG|MERGE_MSG|SQUASH_MSG|TAG_EDITMSG|NOTES_EDITMSG)$/.test(opts.filename ?? "");
  let notifiedFallback = false;
  // The measured viewport of the old view and the first one of the new view differ by estimated line heights.
  const around = (viewport?: { from: number; to: number }) => viewport && { from: Math.max(0, viewport.from - 4000), to: viewport.to + 4000 };
  const liveFor = (m: EditMode, length: number, viewport?: { from: number; to: number }) => gitCommit ? [] : m === "live" && !livePreviewOff(length, m, gitCommit) ? liveExtension(opts.host, around(viewport)) : [codeFont];

  // A returning tab keeps its folds and the MDX ranges its editor had mapped through every edit.
  const retainedFolds = opts.snapshot?.state.field(foldState, false), retainedMdx = opts.snapshot?.state.field(mdxRangesField, false);
  const view = new EditorView({
    parent,
    scrollTo: opts.snapshot?.scroll,
    state: EditorState.create({
      doc: opts.snapshot?.state.doc ?? initial.text,
      selection: opts.snapshot?.state.selection,
      extensions: [
        historySlot.of([writingHistory(), ...(opts.snapshot ? [historyField.init(() => opts.snapshot!.state.field(historyField))] : [])]),
        byteText.init(() => opts.snapshot?.state.field(byteText) ?? initial.format),
        editorText,
        changeMarks,
        drawSelection(),
        dropCursor(),
        indentOnInput(),
        bracketMatching(),
        closeBrackets(),
        wrapSelectionInput,
        EditorState.allowMultipleSelections.of(true),
        // Live styles a heading just after a jump, which moves the text below it. The margin keeps the match on screen.
        search({ top: true, scrollToMatch: range => EditorView.scrollIntoView(range, { yMargin: 64 }) }),
        ...(!gitCommit ? [markdown({ base: markdownLanguage, extensions: githubStrikethrough, codeLanguages: languages, addKeymap: false, pasteURLAsLink: false, htmlTagLanguage: html({ autoCloseTags: false, matchClosingTags: false }) }), markdownEditingKeymap, syntaxHighlighting(classHighlighter)] : []),
        ...(retainedMdx ? [mdxSyntax(retainedMdx.ranges)] : opts.mdx ? [mdxSyntax(editorMdxRanges(opts.text, opts.mdx))] : []),
        frontmatterExtension,
        mdxCommentTokens(() => opts.isMdx?.() ?? /\.mdx$/i.test(opts.filename ?? "")),
        layoutSlot.of(layoutFor(mode)),
        EditorView.contentAttributes.of({ "aria-label": "Document", spellcheck: "true", autocapitalize: "sentences" }),
        spellingScope,
        keymap.of(writingKeymap),
        tableKeymap,
        listKeymap,
        writingFolding,
        ...(retainedFolds ? [foldState.init(() => retainedFolds)] : []),
        edgeScrollSlot.of([]),
        vimSlot.of([]),
        editableSlot.of([EditorState.readOnly.of(false), EditorView.editable.of(true)]),
        EditorState.transactionFilter.of(tr => !silent && tr.startState.readOnly &&
          (tr.docChanged || tr.effects.some(effect => effect.is(restoreByteText))) ? [] : tr),
        liveSlot.of(liveFor(mode, opts.snapshot?.state.doc.length ?? initial.text.length, opts.snapshot?.viewport)),
        EditorState.transactionExtender.of(tr => {
          if (!tr.docChanged || livePreviewOff(tr.startState.doc.length, mode, gitCommit) === livePreviewOff(tr.newDoc.length, mode, gitCommit)) return null;
          return { effects: liveSlot.reconfigure(liveFor(mode, tr.newDoc.length)) };
        }),
        EditorView.updateListener.of((update) => {
          if (update.docChanged) releaseEdgeScroll();
          else if (update.geometryChanged) requestEndRestore();
          findCount.update(update.view);
          if (update.docChanged) for (const range of insertions) {
            const empty = range.from === range.to;
            range.from = update.changes.mapPos(range.from, 1);
            range.to = Math.max(range.from, update.changes.mapPos(range.to, empty ? 1 : -1));
          }
          const off = livePreviewOff(update.state.doc.length, mode, gitCommit);
          if (off !== notifiedFallback) { notifiedFallback = off; opts.onLiveFallback?.(off); }
          if (update.docChanged || update.selectionSet) opts.onSelectionChange?.();
          // Undo can restore line endings without changing CodeMirror's normalized text.
          const text = update.state.field(editorText);
          if (!silent && text !== update.startState.field(editorText)) {
            opts.onChange(text.text, update.transactions.length === 1 ? text.changes : undefined);
          }
          if (update.docChanged || syntaxTree(update.startState) !== syntaxTree(update.state) || update.heightChanged) opts.onOutlineChange?.();
        }),
        EditorView.domEventHandlers({
          contextmenu(event, v) {
            contextPosition = v.posAtCoords({ x: event.clientX, y: event.clientY }) ?? v.state.selection.main.head;
            return false;
          },
          keydown(event) {
            // app.ts turns Escape in the edit view into "back to read mode", which
            // would yank vim out from under the user. Vim-handled Escapes arrive
            // already preventDefaulted (the app skips those); stop the rest here.
            if (vimOn && event.key === "Escape") event.stopPropagation();
            return false;
          },
          scroll: () => {
            const scroller = view.scrollDOM;
            if (followEditorEnd && scroller.scrollTop < scroller.scrollHeight - scroller.clientHeight - 1) requestEndRestore();
            opts.onScroll();
          },
          paste(event, v) {
            if (v.state.readOnly) return false;
            const data = event.clipboardData;
            if (!data) return false;
            const images = [...data.files].filter((f) => IMAGE_TYPES.test(f.type));
            if (images.length) {
              event.preventDefault();
              void importImages(images, null, false);
              return true;
            }
            const link = pasteLink(v.state, data.getData("text/plain").trim());
            if (!link) return false;
            event.preventDefault();
            v.dispatch(link);
            return true;
          },
          drop(event, v) {
            if (v.state.readOnly) return false;
            const images = [...(event.dataTransfer?.files ?? [])].filter((f) => IMAGE_TYPES.test(f.type));
            if (!images.length) return false;
            event.preventDefault();
            void importImages(images, v.posAtCoords({ x: event.clientX, y: event.clientY }), true);
            return true;
          },
        }),
      ],
    }),
  });

  const edgeInputs = new AbortController();
  for (const event of ["wheel", "pointerdown", "touchstart", "keydown"]) parent.addEventListener(event, releaseEdgeScroll, { capture: true, passive: true, signal: edgeInputs.signal });
  function requestEndRestore(): void {
    if (!followEditorEnd || edgeScrollQueued) return;
    edgeScrollQueued = true;
    const sequence = edgeScrollSequence;
    queueMicrotask(() => {
      edgeScrollQueued = false;
      if (destroyed || !followEditorEnd || sequence !== edgeScrollSequence) return;
      view.dispatch({ effects: EditorView.scrollIntoView(view.state.doc.length, { y: "end", yMargin: 0 }) });
    });
  }
  function releaseEdgeScroll(): void {
    if (!edgeScrollActive) return;
    followEditorEnd = false;
    const sequence = ++edgeScrollSequence;
    queueMicrotask(() => {
      if (destroyed || sequence !== edgeScrollSequence) return;
      edgeScrollActive = false;
      view.dispatch({ effects: edgeScrollSlot.reconfigure([]) });
    });
  }

  async function importImages(files: File[], at: number | null, dropped: boolean): Promise<void> {
    await insertAsync(() => opts.onImages(files, dropped), undefined, true, at);
  }

  async function insertAsync(getText: () => Promise<string | MarkdownPaste | null>, caret?: number, image = false, at: number | null = null): Promise<void> {
    if (view.state.readOnly || at === null && view.root.activeElement !== view.contentDOM) return;
    const selection = view.state.selection.main;
    const range = { from: at ?? selection.from, to: at ?? selection.to, image };
    insertions.add(range);
    try {
      const content = await getText();
      if (!content) return;
      const text = typeof content === "string" ? content : content.text;
      if (!text) return;
      while (insertionPause && insertions.has(range) && !destroyed) await insertionPause.promise;
      if (destroyed || view.state.readOnly || !insertions.has(range)) {
        if (image) opts.onImageNotInserted?.(text);
        return;
      }
      const source = view.state.field(editorText).text;
      const raw = { from: sourcePosition(view.state, range.from as EditorPos), to: sourcePosition(view.state, range.to as EditorPos) };
      const edit = insertSource(source, raw, text, typeof content !== "string" && content.table);
      // Line endings in the inserted text may have been converted, so the offset only applies on its first line.
      if (caret !== undefined && caret <= text.search(/\r|\n|$/)) edit.selection = { from: edit.changes[0]!.from + caret, to: edit.changes[0]!.from + caret };
      const transaction = sourceTransaction(view.state, edit);
      if (transaction) view.dispatch({ ...transaction, userEvent: "input.paste" });
      view.focus();
    } finally {
      insertions.delete(range);
    }
  }

  function configureVim(on: boolean): void {
    const seq = ++vimSeq;
    if (!on) {
      view.dispatch({ effects: vimSlot.reconfigure([]) });
      return;
    }
    void import("@replit/codemirror-vim").then(({ vim, getCM }) => {
      // Vim reads keys in a DOM handler. Without the highest precedence the editor keymaps answer first,
      // and normal-mode Enter, Backspace and the macOS Control keys edit the file. Keys Vim leaves
      // unmapped outside insert mode (Tab, Control-K) must not fall through to those keymaps either.
      const guard = EditorView.domEventHandlers({ keydown(event, v) {
        const state = getCM(v)?.state.vim;
        if (!state || state.insertMode || event.metaKey || event.altKey || event.isComposing) return false;
        return ["Enter", "Backspace", "Delete", "Tab"].includes(event.key) || /Mac/.test(navigator.platform) && event.ctrlKey && event.key.length === 1;
      } });
      if (!destroyed && seq === vimSeq) view.dispatch({ effects: vimSlot.reconfigure(Prec.highest([vim(), guard])) });
    });
  }
  if (vimOn) configureVim(true);
  view.dom.dataset.mode = mode;

  function inTable(): boolean {
    const position = view.state.selection.main.head;
    let node = syntaxTree(view.state).resolveInner(position, position === view.state.doc.length ? -1 : 1);
    while (node.parent && node.name !== "Table") node = node.parent;
    return node.name === "Table";
  }

  function goTo(pos: EditorPos): void {
    releaseEdgeScroll();
    view.dispatch({ selection: { anchor: pos }, effects: EditorView.scrollIntoView(pos, { y: "start", yMargin: 24 }) });
    view.focus();
  }

  return {
    scroller: view.scrollDOM,
    async contextMenu(context, request) {
      const state = view.state;
      const pos = contextPosition;
      contextPosition = null;
      const word = context.misspelledWord;
      let range: { from: number; to: number } | undefined;
      if (pos !== null && word) {
        const line = state.doc.lineAt(pos);
        let from = line.text.indexOf(word);
        while (from >= 0) {
          if (line.from + from <= pos && line.from + from + word.length >= pos) {
            range = { from: line.from + from, to: line.from + from + word.length }; break;
          }
          from = line.text.indexOf(word, from + 1);
        }
      }
      const result = await request();
      if (!destroyed && view.state.doc === state.doc && range && result?.kind === "spelling") {
        const transaction = spellingReplacement(view.state, range, word, result.replacement);
        if (transaction) { view.dispatch(transaction); view.focus(); }
      }
    },
    snapshot() {
      return { scroll: view.scrollSnapshot(), state: retainEditorState(view.state), viewport: { from: view.viewport.from, to: view.viewport.to } };
    },
    setChanges(changes) { view.dispatch({ effects: setChangeMarks.of(changes) }); },
    scrollToLine(line) { releaseEdgeScroll(); view.dispatch({ effects: EditorView.scrollIntoView(view.state.doc.line(Math.min(line + 1, view.state.doc.lines)).from, { y: "center" }) }); },
    getText: () => view.state.field(editorText).text,
    setText(text, addToHistory = false) {
      if (view.state.field(editorText).text === text) return;
      const next = parseByteText(text);
      const old = view.state.doc.toString();
      text = next.text;
      let start = 0;
      const max = Math.min(old.length, text.length);
      while (start < max && old.charCodeAt(start) === text.charCodeAt(start)) start++;
      let endOld = old.length;
      let endNew = text.length;
      while (endOld > start && endNew > start && old.charCodeAt(endOld - 1) === text.charCodeAt(endNew - 1)) {
        endOld--;
        endNew--;
      }
      silent = true;
      try {
        if (!addToHistory) view.dispatch({ effects: historySlot.reconfigure([]) });
        view.dispatch({
          changes: { from: start, to: endOld, insert: text.slice(start, endNew) },
          effects: restoreByteText.of(next.format),
          // Disk reloads reset history; task changes remain undoable.
          annotations: [Transaction.addToHistory.of(addToHistory), isolateHistory.of("full")],
        });
        if (!addToHistory) view.dispatch({ effects: historySlot.reconfigure(writingHistory()) });
      } finally {
        silent = false;
      }
      clearLiveCache();
    },
    setMdx(source, result) {
      parsedMdx = { source, result };
      view.dispatch({ effects: setMdxRanges.of(editorMdxRanges(source, result)) });
    },
    setEditable(editable, pauseInsertions) {
      if (pauseInsertions) insertionPause ??= Promise.withResolvers<void>();
      else {
        insertionPause?.resolve();
        insertionPause = undefined;
      }
      view.dispatch({ effects: editableSlot.reconfigure([EditorState.readOnly.of(!editable), EditorView.editable.of(editable)]) });
    },
    cancelInsertions() { insertions.clear(); },
    hasPendingImage() { return [...insertions].some(range => range.image); },
    setMode(next) {
      mode = next;
      view.dom.dataset.mode = next;
      view.dispatch({ effects: [liveSlot.reconfigure(liveFor(next, view.state.doc.length, view.viewport)), layoutSlot.reconfigure(layoutFor(next))] });
      view.requestMeasure();
    },
    setVim(on) {
      vimOn = on;
      configureVim(on);
    },
    setSourceLayout(wrap, numbers) {
      if (wrap === sourceWrap && numbers === sourceLineNumbers) return;
      sourceWrap = wrap; sourceLineNumbers = numbers;
      view.dispatch({ effects: layoutSlot.reconfigure(layoutFor(mode)) });
      view.requestMeasure();
    },
    focus: () => view.focus(),
    refreshLayout: () => view.requestMeasure(),
    format(kind) {
      if (view.state.readOnly || view.root.activeElement !== view.contentDOM) return;
      const state = view.state;
      const apply = (mdx?: MdxResult) => {
        const transaction = inlineTransaction(view.state, kind, mdx && editorMdxRanges(state.field(editorText).text, mdx));
        if (transaction) view.dispatch(transaction);
      };
      const isMdx = () => opts.isMdx?.() ?? /\.mdx$/i.test(opts.filename ?? "");
      if (kind === "link" || kind === "code" || state.selection.ranges.every(range => range.empty) || !isMdx()) { apply(); return; }
      const text = state.field(editorText).text;
      if (parsedMdx?.source === text) { apply(parsedMdx.result); return; }
      const current = () => !destroyed && !view.state.readOnly && view.root.activeElement === view.contentDOM &&
        view.state.doc === state.doc && view.state.selection.eq(state.selection) && view.state.field(editorText).text === text && isMdx();
      void opts.parseMdx?.(text).then(result => {
        if (!current()) return;
        if (!result) { opts.onBlockError?.(); return; }
        parsedMdx = { source: text, result };
        apply(result);
      }).catch(() => { if (current()) opts.onBlockError?.(); });
    },
    block(command) {
      if (view.state.readOnly || view.root.activeElement !== view.contentDOM) return;
      const canRun = () => !destroyed && !view.state.readOnly && view.root.activeElement === view.contentDOM;
      const run = ({ blockEdit }: typeof import("./block-commands.js"), mdx?: MdxResult) => {
        if (!canRun()) return;
        const state = view.state, selection = sourceSelection(state);
        if (command === "footnote") selection.from = selection.to = sourcePosition(state, state.selection.main.head as EditorPos);
        const spec = sourceTransaction(state, blockEdit(state.field(editorText).text, selection, command, mdx));
        if (spec) view.dispatch(spec);
      };
      const isMdx = opts.isMdx?.() ?? /\.mdx$/i.test(opts.filename ?? "");
      if (!isMdx) {
        if (blockCommands) run(blockCommands);
        else void loadBlockCommands().then(module => run(module));
        return;
      }
      const state = view.state, text = state.field(editorText).text;
      const current = () => canRun() && view.state.doc === state.doc && view.state.selection.eq(state.selection)
        && view.state.field(editorText).text === text && (opts.isMdx?.() ?? true);
      if (blockCommands && parsedMdx?.source === text) { run(blockCommands, parsedMdx.result); return; }
      const result = parsedMdx?.source === text ? parsedMdx.result : opts.parseMdx?.(text);
      void Promise.all([loadBlockCommands(), result]).then(([module, mdx]) => {
        if (!current()) return;
        if (!mdx) { opts.onBlockError?.(); return; }
        parsedMdx = { source: text, result: mdx };
        run(module, mdx);
      }).catch(() => { if (current()) opts.onBlockError?.(); });
    },
    table(command) {
      if (view.state.readOnly || view.root.activeElement !== view.contentDOM || command !== "insert-table" && !inTable()) return;
      const head = sourcePosition(view.state, view.state.selection.main.head as EditorPos);
      const selection = command === "insert-table" ? sourceSelection(view.state) : { from: head, to: head };
      const spec = sourceTransaction(view.state, tableEdit(view.state.field(editorText).text, selection, command));
      if (spec) { view.dispatch(spec); view.focus(); }
    },
    inTable,
    fold(command) { releaseEdgeScroll(); runFold(view, command); view.focus(); },
    sourceSelection: () => sourceSelection(view.state),
    insertAsync,
    replace() { releaseEdgeScroll(); view.focus(); openSearchPanel(view); view.dom.querySelector<HTMLInputElement>('[name="replace"]')?.focus(); },
    goToLine() { releaseEdgeScroll(); gotoLine(view); },
    selection() { const range = view.state.selection.main; return view.state.sliceDoc(range.from, range.to); },
    find(text) {
      releaseEdgeScroll();
      if (text) view.dispatch({ effects: setSearchQuery.of(new SearchQuery({ search: text, literal: true })) });
      view.focus();
      openSearchPanel(view);
    },
    findNext(backwards = false) { releaseEdgeScroll(); (backwards ? findPrevious : findNext)(view); },
    undo: () => { if (!view.state.readOnly) void undo(view); },
    redo: () => { if (!view.state.readOnly) void redo(view); },
    outlineItems(levels) {
      const headings: OutlineItem<EditorPos>[] = [];
      const blocks: OutlineItem<EditorPos>[] = [];
      const frontmatterEnd = metadataEnd(view.state);
      // Read the existing incremental tree. Unlike the command palette, the rail must never force parsing.
      syntaxTree(view.state).iterate({ enter(ref) {
        if (ref.name === "Document") return;
        if (ref.from < frontmatterEnd) return false;
        if (ref.node.parent?.name === "Document") blocks.push({ key: String(ref.from), text: `Section ${blocks.length + 1}`, level: 0, target: ref.from as EditorPos });
        const match = /^(?:ATXHeading|SetextHeading)(\d)$/.exec(ref.name);
        if (!match) return /^(?:Blockquote|BulletList|OrderedList|ListItem)$/.test(ref.name) ? undefined : false;
        const text = headingLabel(view.state.doc, ref.node);
        if (text) headings.push({ key: String(ref.from), text, level: Number(match[1]), target: ref.from as EditorPos });
        return false;
      } });
      return deriveOutline(headings, blocks, levels);
    },
    outlineOffset(pos) {
      return view.lineBlockAt(pos).top + view.documentTop - view.scrollDOM.getBoundingClientRect().top + view.scrollDOM.scrollTop;
    },
    headings() {
      const found: Heading[] = [];
      // The closing --- of frontmatter makes the parser see a setext heading; it is not part of the outline.
      const frontmatterEnd = metadataEnd(view.state);
      const tree = ensureSyntaxTree(view.state, view.state.doc.length, 100);
      tree?.iterate({
        enter(ref) {
          const m = /^(?:ATXHeading|SetextHeading)(\d)$/.exec(ref.name);
          if (!m) return;
          if (ref.from < frontmatterEnd) return false;
          const text = headingLabel(view.state.doc, ref.node);
          if (text) found.push({ level: Number(m[1]), text, pos: ref.from as EditorPos });
          return false;
        },
      });
      return found;
    },
    goTo,
    goToSourceLine(line) { goTo(editorLineStart(view.state.doc, line)); },
    sourceAnchor() {
      const scroller = view.scrollDOM;
      if (scroller.scrollTop <= 1) return { kind: "start" };
      if (scroller.scrollTop >= scroller.scrollHeight - scroller.clientHeight - 1) return { kind: "end" };
      const top = scroller.getBoundingClientRect().top - view.documentTop;
      const block = view.lineBlockAtHeight(top);
      return { kind: "line", line: view.state.doc.lineAt(block.from).number - 1, offset: Math.max(0, Math.min(1, (top - block.top) / Math.max(1, block.height))) };
    },
    restoreAnchor(anchor, placeCaret = false) {
      const sequence = ++edgeScrollSequence;
      if (placeCaret) {
        const state = view.state;
        view.requestMeasure({
          read: () => {
            if (view.state.doc !== state.doc || view.state.selection !== state.selection) return undefined;
            const height = view.scrollDOM.clientHeight;
            const max = Math.max(0, view.contentHeight - height);
            const line = anchor.kind === "line" ? view.state.doc.line(Math.min(view.state.doc.lines, anchor.line + 1)) : null;
            const block = line && view.lineBlockAt(line.from);
            const top = anchor.kind === "end" ? max : anchor.kind === "line" && block ? Math.min(max, block.top + anchor.offset * block.height) : 0;
            const head = view.lineBlockAt(state.selection.main.head);
            if (head.bottom > top && head.top < top + height) return undefined;
            return line?.from ?? view.lineBlockAtHeight(top).from;
          },
          write: pos => {
            if (pos === undefined) return;
            queueMicrotask(() => {
              if (!destroyed && sequence === edgeScrollSequence && view.state.doc === state.doc && view.state.selection === state.selection) view.dispatch({ selection: { anchor: pos } });
            });
          },
        });
      }
      if (anchor.kind !== "line") {
        const kind = anchor.kind, position = kind === "start" ? 0 : view.state.doc.length;
        edgeScrollActive = true;
        followEditorEnd = kind === "end";
        // Scroll targets run after CodeMirror has measured the new viewport and
        // mounted its virtualized end. A measure-write runs too early after wrapping.
        const handler = EditorView.scrollHandler.of((current, range, target) => {
          if (sequence !== edgeScrollSequence || range.head !== position || target.y !== kind) return false;
          current.scrollDOM.scrollTop = kind === "start" ? 0 : current.scrollDOM.scrollHeight;
          if (kind === "start") releaseEdgeScroll();
          return true;
        });
        view.dispatch({ effects: [edgeScrollSlot.reconfigure(handler), EditorView.scrollIntoView(position, { y: kind, yMargin: 0 })] });
        return;
      }
      followEditorEnd = false;
      const pos = editorLineStart(view.state.doc, anchor.line + 1);
      const effects = [EditorView.scrollIntoView(pos, { y: "start", yMargin: 0 })];
      if (edgeScrollActive) { edgeScrollActive = false; effects.push(edgeScrollSlot.reconfigure([])); }
      view.dispatch({ effects });
      view.requestMeasure({
        read: () => {
          const block = view.lineBlockAt(pos);
          const base = view.documentTop - view.scrollDOM.getBoundingClientRect().top + view.scrollDOM.scrollTop;
          return base + block.top + anchor.offset * block.height;
        },
        write: top => { view.scrollDOM.scrollTop = top; },
      });
    },
    scrollFraction() {
      const s = view.scrollDOM;
      const room = s.scrollHeight - s.clientHeight;
      return room > 0 ? s.scrollTop / room : 0;
    },
    destroy: () => {
      destroyed = true;
      insertionPause?.resolve();
      edgeInputs.abort();
      findCount.destroy();
      ++vimSeq;
      view.destroy();
    },
  };
}
