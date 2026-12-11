import { ByteCache, CacheBudget } from "./byte-cache.js";
import type { MdxRange, MdxParseError, MdxRanges } from "./mdx-ranges.js";
import { mapMdxPreview, type MdxPreview } from "./mdx-preview.js";
import type { Token } from "markdown-it";
import GithubSlugger from "github-slugger";
import { addHeadingIds, createMarkdownParser, headingId, markdownHeadingText } from "./markdown-parser.js";
import { FRAGMENT_PREFIX } from "./sanitizer-policy.js";
import { FOOTNOTE_LABEL_ID } from "./github-extensions.js";
import { prepareMath } from "./github-math.js";
import { BLOCKED_LINK_TITLE, documentRenderDirectory, resolveAuthorUrl, type UrlContext } from "./url-resolver.js";
import { serializeRenderNode, type RenderedHtml, type RenderNode } from "./render-tree.js";
import { documentTitle, splitFrontmatter } from "./document-title.js";
import { renderFrontmatter } from "./frontmatter.js";
export type { RenderedHtml } from "./render-tree.js";

export interface RenderServices {
  cacheBudget?: CacheBudget;
  prepareHighlighting?(tokens: Token[]): Promise<void | ReadonlySet<string>>;
  highlight?(code: string, language: string): string;
  dirname?(filePath: string): string;
  urls?(baseDir: string | undefined, discoverRoot: boolean): UrlContext;
  hash?(text: string): string;
  byteLength?(text: string): number;
  mark?(name: string): void;
}
const MAX_HIGHLIGHT_CHARS = 100_000;
const LANGUAGE_ALIASES: Record<string, string> = { gitignore: "ini" };
function utf8ByteLength(text: string): number {
  let bytes = 0;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    if (c < 0x80) bytes++;
    else if (c < 0x800) bytes += 2;
    else if (c >= 0xd800 && c <= 0xdbff && text.charCodeAt(i + 1) >= 0xdc00 && text.charCodeAt(i + 1) <= 0xdfff) { bytes += 4; i++; }
    else bytes += 3;
  }
  return bytes;
}
// This scanner only decides cache/block boundaries. It grants no HTML privileges;
// the DOM parser and DOMPurify still parse and sanitize the entire author unit.
function groupRawWrappers(groups: Token[][]): Token[][] {
  const result: Token[][] = [];
  let pending: Token[] = [];
  const stack: string[] = [];
  const voidTags = new Set(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"]);
  const rawTextTags = new Set(["script", "style", "textarea", "title", "xmp", "iframe", "noembed", "noframes", "plaintext"]);
  for (const group of groups) {
    // A loop, not an argument spread: one huge list or table has more tokens than a call can take.
    for (const token of group) pending.push(token);
    for (const token of group) {
      if (token.type !== "html_block") continue;
      const tags = /<!--[\s\S]*?(?:-->|$)|<![^>]*(?:>|$)|<\/?([a-z][a-z0-9:-]*)\b(?:[^"'<>]|"[^"]*"|'[^']*')*(?:>|$)/gi;
      for (const match of token.content.matchAll(tags)) {
        const name = match[1]?.toLowerCase();
        if (!name) continue;
        const closing = match[0].startsWith("</");
        const top = stack.at(-1);
        if (top && rawTextTags.has(top) && !(closing && name === top)) continue;
        if (closing) {
          const index = stack.lastIndexOf(name);
          if (index >= 0) stack.splice(index);
        } else if (!voidTags.has(name)) stack.push(name);
      }
    }
    if (!stack.length) { result.push(pending); pending = []; }
  }
  if (pending.length) result.push(pending);
  return result;
}

export interface RenderedDoc extends RenderedHtml { title: string }
export interface RenderedBlock extends RenderedHtml {
  key: string;
  fingerprint?: string;
  /** Zero-based, end-exclusive source lines, including frontmatter offset. */
  sourceRange: [number, number];
  itemRanges?: [number, number][];
}
export interface MdxResult { ranges: MdxRange[]; error?: MdxParseError }
export interface RenderedBlocks { title: string; blocks: RenderedBlock[]; mdx?: MdxResult; stream?: number }
const resolveLang = (info: string) => {
  const raw = info.trim().split(/\s+/)[0]?.toLowerCase() ?? "";
  return LANGUAGE_ALIASES[raw] ?? raw;
};

export function highlightLanguage(token: Token): string {
  if (token.type !== "fence" || token.content.length > MAX_HIGHLIGHT_CHARS || token.info.trim() === "math") return "";
  const language = resolveLang(token.info);
  return language === "mermaid" ? "" : language;
}

const BLOCK_BATCH_BYTES = 64 * 1024;
type HighlightJob = { fences: Token[]; render(): RenderedBlock | undefined };
type DeferredHighlight = { jobs: HighlightJob[]; mdxFences: Token[]; onPatchesComplete?: () => void };

const escapeHtml = (s: string) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

export function createRenderCore(services: RenderServices = {}) {
  const directory = (filePath: string | null) =>
    filePath && services.dirname ? services.dirname(filePath) : documentRenderDirectory(filePath);
  let highlighting = true;
  const md = createMarkdownParser((code, rawLang) => {
    const lang = resolveLang(rawLang);
    if (lang === "mermaid") return `<pre class="mermaid">${escapeHtml(code)}</pre>`;
    if (!lang || code.length > MAX_HIGHLIGHT_CHARS) return "";
    return highlighting ? services.highlight?.(code, lang) ?? "" : "";
  });

  type CoreState = InstanceType<typeof md.core.State>;
  type CoreRuleFn = (state: CoreState) => void;
  type CoreRuleEntry = { name: string; enabled: boolean; fn: CoreRuleFn };
  const coreRules = (md.core.ruler as unknown as { __rules__: CoreRuleEntry[] }).__rules__;
  const footnoteTailRule = coreRules.find((rule) => rule.name === "footnoteTail")?.fn;
  if (footnoteTailRule) {
    md.core.ruler.at("footnoteTail", (state) => {
      if (!state.env.footnotes) return;
      footnoteTailRule(state);
    });
  }

  const previewNodes = new WeakMap<Token, RenderNode>();
  md.inline.ruler.before("text", "mdx_preview", (state, silent) => {
    if (state.src.charCodeAt(state.pos) !== 64) return false;
    const nodes = (state.env as RenderEnv).mdxNodes;
    if (!nodes) return false;
    const end = state.src.indexOf("END@", state.pos);
    if (end < 0) return false;
    const marker = state.src.slice(state.pos, end + 4);
    const node = nodes.get(marker);
    if (!node) return false;
    if (!silent) {
      const token = state.push("mdx_preview", "", 0);
      token.meta = { mdx: node };
      previewNodes.set(token, node);
    }
    state.pos += marker.length;
    return true;
  });
  md.block.ruler.before("paragraph", "mdx_preview", (state, line, _end, silent) => {
    const marker = state.src.slice(state.bMarks[line]! + state.tShift[line]!, state.eMarks[line]!).trim();
    const node = (state.env as RenderEnv).mdxNodes?.get(marker);
    if (!node) return false;
    if (!silent) {
      const token = state.push("mdx_preview", "", 0);
      token.meta = { mdx: node };
      previewNodes.set(token, node);
      token.map = [line, line + 1];
    }
    state.line = line + 1;
    return true;
  });
  md.renderer.rules.mdx_preview = (tokens, idx) => {
    // Created by mapMdxPreview in this process. Validate once at the worker boundary.
    const node = previewNodes.get(tokens[idx]!);
    return node ? serializeRenderNode(node) : "";
  };

  const defaultFence = md.renderer.rules.fence!;
  md.renderer.rules.fence = (tokens, idx, options, env, self) => {
    const html = defaultFence(tokens, idx, options, env, self);
    const lang = resolveLang(tokens[idx]!.info);
    if (lang === "mermaid" || tokens[idx]!.info.trim() === "math") return html;
    const label = lang ? ` data-lang="${escapeHtml(lang)}"` : "";
    return `<div class="code-block"${label}><button class="copy-code" type="button" aria-label="Copy code">Copy</button>${html}</div>`;
  };

  md.renderer.rules.code_inline = (tokens, idx) =>
    `<code dir="ltr">${escapeHtml(tokens[idx]!.content)}</code>`;

  const DIR_BLOCKS = new Set([
    "paragraph_open",
    "heading_open",
    "bullet_list_open",
    "ordered_list_open",
    "blockquote_open",
    "table_open",
  ]);

  // Each top-level block takes the direction of its own first strong character, so
  // Arabic or Hebrew paragraphs read right to left beside English ones.
  md.core.ruler.push("block_direction", (state) => {
    for (let i = 0; i < state.tokens.length; i++) {
      const tok = state.tokens[i]!;
      if (tok.level === 0 && DIR_BLOCKS.has(tok.type)) tok.attrSet("dir", "auto");
    }
  });

  addHeadingIds(md);

  md.core.ruler.push("urls", (state) => {
    const env = state.env as RenderEnv;
    const context = env.urls;
    const rootContext = () => {
      if (!env.rootReady) Object.assign(context, services.urls?.(env.baseDir, true));
      env.rootReady = true;
    };
    let hasHtmlBlock = env.hasHtmlBlock === true;
    let authorTokens = env.authorTokens;
    let rootTriggerTokens = env.rootTriggerTokens;
    let groupAuthor = false;
    let groupRoot = false;
    const visit = (tokens: Token[]): { author: boolean; root: boolean } => {
      let foundAuthor = false;
      let foundRoot = false;
      for (let i = 0; i < tokens.length; i++) {
        const tok = tokens[i]!;
        const type = tok.type;
        if (type === "html_block" || type === "html_inline" || type === "mdx_preview") {
          rootContext();
          foundAuthor = true;
          foundRoot = true;
          if (type === "html_block") hasHtmlBlock = true;
          (authorTokens ??= new Set()).add(tok);
          (rootTriggerTokens ??= new Set()).add(tok);
        }
        const attr = type === "image" ? "src" : type === "link_open" ? "href" : null;
        if (attr) {
          const original = String(tok.attrGet(attr) ?? "");
          if (original.length > 0 && original.charCodeAt(0) === 47 && original.charCodeAt(1) !== 47) {
            rootContext();
            foundRoot = true;
            (rootTriggerTokens ??= new Set()).add(tok);
          }
          const resolved = resolveAuthorUrl(original, attr === "src" ? "resource" : "anchor", context);
          if (resolved !== null) tok.attrSet(attr, resolved);
          else {
            tok.attrs = tok.attrs?.filter(([name]) => name !== attr) ?? null;
            if (attr === "href") tok.attrSet("title", BLOCKED_LINK_TITLE);
          }
        }
        if (tok.children) {
          const child = visit(tok.children);
          if (child.author) {
            foundAuthor = true;
            (authorTokens ??= new Set()).add(tok);
          }
          if (child.root) {
            foundRoot = true;
            (rootTriggerTokens ??= new Set()).add(tok);
          }
        }
      }
      return { author: foundAuthor, root: foundRoot };
    };
    const res = visit(state.tokens);
    groupAuthor = res.author;
    groupRoot = res.root;
    env.hasHtmlBlock = hasHtmlBlock;
    env.authorTokens = authorTokens;
    env.rootTriggerTokens = rootTriggerTokens;
    env.lastUrlsAuthor = groupAuthor;
    env.lastUrlsRoot = groupRoot;
  });

  const inlineRuleIndex = coreRules.findIndex((rule) => rule.name === "inline");
  const headingRuleIndex = coreRules.findIndex((rule) => rule.name === "heading_ids");
  const preInlineRules = coreRules.slice(0, inlineRuleIndex).filter((r) => r.enabled).map((r) => r.fn);
  const postInlineRules = coreRules.slice(inlineRuleIndex).filter((r) => r.enabled).map((r) => r.fn);
  const postInlineBeforeHeading = coreRules.slice(inlineRuleIndex, headingRuleIndex).filter((r) => r.enabled).map((r) => r.fn);
  const postInlineAfterHeading = coreRules.slice(headingRuleIndex + 1).filter((r) => r.enabled).map((r) => r.fn);

  type RenderEnv = {
    urls: UrlContext;
    baseDir?: string;
    footnoteLabelId?: string;
    mdxNodes?: Map<string, RenderNode>;
    rootReady?: boolean;
    hasHtmlBlock?: boolean;
    authorTokens?: Set<Token>;
    rootTriggerTokens?: Set<Token>;
    lastUrlsAuthor?: boolean;
    lastUrlsRoot?: boolean;
  } & Record<PropertyKey, unknown>;

  type PreInlineHeading = { slugText: string; id: string; isH1: boolean; h1Title?: string };
  type PreInlineBlock = {
    blockKey: string;
    cacheKey: string;
    entry: CacheEntry;
    hasFence: boolean;
    author: boolean;
    neededRoot: boolean;
    resolvedWithRoot: boolean;
    headings?: PreInlineHeading[];
    variants?: PreInlineBlock[];
  };
  type RetainedPreInline = {
    highlighted: boolean;
    refsSig: string;
    urlsJson: string;
    baseUrlsJson: string;
    rootUrlsJson?: string;
    blocks: Map<string, PreInlineBlock>;
  };
  type DirtyBlockMeta = {
    block: RenderedBlock;
    baseKey: string;
    cacheKey: string;
    occ: number;
    headings?: PreInlineHeading[];
    neededRoot: boolean;
    preInlineSig?: string;
  };
  type RetainedDirtyWindow = {
    body: string;
    lineStarts: Int32Array;
    raw: string | undefined;
    offset: number;
    frontmatterBlock?: RenderedBlock;
    highlighted: boolean;
    urlsJson: string;
    baseUrlsJson: string;
    rootUrlsJson?: string;
    rootReady: boolean;
    firstRootTriggerBlock: number;
    rootTriggerCount: number;
    title: string;
    firstH1BlockIndex: number;
    blocks: DirtyBlockMeta[];
    baseKeyCounts: Map<string, number>;
    cacheKeyCounts: Map<string, number>;
    headingIds: Set<string>;
  };

  const hash = services.hash ?? defaultHash;
  const byteLength = services.byteLength ?? utf8ByteLength;
  // Cache resolved tokens, since document context changes heading ids, references and footnotes.
  const cacheBudget = services.cacheBudget ?? new CacheBudget();
  const blockCache = new ByteCache<CacheEntry>(cacheBudget);
  // The fingerprint covers the URL context, so it is kept with the context it was computed for.
  type CacheEntry = { rendered: RenderedHtml; bytes: number; htmlBytes: number; fingerprint?: string; fingerprintUrls?: string };
  // A sequential re-render of a document larger than the evictable budget would evict each
  // block just before it is needed. The last completed render of each open document is
  // therefore held here, counted as retained bytes, until the document is released.
  const retainedBlocks = new Map<string, { entry: CacheEntry; documents: number }>();
  const retainedDocuments = new Map<string, Map<string, CacheEntry>>();
  const retainedPreInline = new Map<string, RetainedPreInline>();
  const retainedWindows = new Map<string, RetainedDirtyWindow>();
  const MAX_RETAINED_DOCUMENTS = 16;
  const ENTRY_BYTES = 256;
  const MAX_DIRTY_BLOCKS = 64;
  const MAX_DIRTY_LINES = 512;
  const work = { documentsParsed: 0, blocksRendered: 0, fingerprintsHashed: 0, dirtyWindowHits: 0 };

  function retainDocument(document: string, next: Map<string, CacheEntry> | undefined, preInline?: RetainedPreInline, dirtyWindow?: RetainedDirtyWindow): void {
    const previous = retainedDocuments.get(document);
    retainedDocuments.delete(document);
    retainedPreInline.delete(document);
    retainedWindows.delete(document);
    if (next) {
      for (const [key, entry] of next) {
        const held = retainedBlocks.get(key);
        if (held) { held.documents++; continue; }
        blockCache.delete(key);
        retainedBlocks.set(key, { entry, documents: 1 });
        cacheBudget.retain(entry.bytes + ENTRY_BYTES);
      }
      retainedDocuments.set(document, next);
      if (preInline) retainedPreInline.set(document, preInline);
      if (dirtyWindow) retainedWindows.set(document, dirtyWindow);
    }
    for (const key of previous?.keys() ?? []) {
      const held = retainedBlocks.get(key)!;
      if (--held.documents) continue;
      retainedBlocks.delete(key);
      cacheBudget.retain(-(held.entry.bytes + ENTRY_BYTES));
      // An edited block returns to the evictable cache for undo. A closed document
      // returns only while it fits, so it cannot evict what open documents use.
      if (next || cacheBudget.bytes + held.entry.bytes + ENTRY_BYTES <= cacheBudget.maxBytes) blockCache.set(key, held.entry, held.entry.bytes);
    }
    if (retainedDocuments.size > MAX_RETAINED_DOCUMENTS) retainDocument(retainedDocuments.keys().next().value!, undefined);
  }

  function retainKeyForDocument(docMap: Map<string, CacheEntry>, key: string, entry: CacheEntry): void {
    if (docMap.has(key)) return;
    docMap.set(key, entry);
    const held = retainedBlocks.get(key);
    if (held) {
      held.documents++;
    } else {
      blockCache.delete(key);
      retainedBlocks.set(key, { entry, documents: 1 });
      cacheBudget.retain(entry.bytes + ENTRY_BYTES);
    }
  }

  function unretainKeyForDocument(docMap: Map<string, CacheEntry>, key: string): void {
    if (!docMap.delete(key)) return;
    const held = retainedBlocks.get(key);
    if (!held || --held.documents) return;
    retainedBlocks.delete(key);
    cacheBudget.retain(-(held.entry.bytes + ENTRY_BYTES));
    blockCache.set(key, held.entry, held.entry.bytes);
  }

  function buildLineStarts(text: string): Int32Array {
    let count = 1;
    let pos = -1;
    while ((pos = text.indexOf("\n", pos + 1)) !== -1) count++;
    const starts = new Int32Array(count);
    starts[0] = 0;
    let idx = 1;
    pos = -1;
    while ((pos = text.indexOf("\n", pos + 1)) !== -1) starts[idx++] = pos + 1;
    return starts;
  }

  function findLineForOffset(lineStarts: Int32Array, offset: number): number {
    let lo = 0;
    let hi = lineStarts.length - 1;
    while (lo < hi) {
      const mid = (lo + hi + 1) >>> 1;
      if (lineStarts[mid]! <= offset) lo = mid;
      else hi = mid - 1;
    }
    return lo;
  }

  function countNewlines(text: string, start: number, end: number): number {
    let count = 0;
    let pos = start;
    while ((pos = text.indexOf("\n", pos)) !== -1 && pos < end) {
      count++;
      pos++;
    }
    return count;
  }

  const singleSlugger = new GithubSlugger();
  function baseSlugOf(slugText: string): string {
    singleSlugger.reset();
    return singleSlugger.slug(slugText);
  }

  function diffCharBounds(prev: string, next: string): { prefix: number; prevEnd: number; nextEnd: number } {
    const prevLen = prev.length;
    const nextLen = next.length;
    const minLen = prevLen < nextLen ? prevLen : nextLen;
    let prefix = 0;
    const CHUNK = 16384;
    while (prefix + CHUNK <= minLen && prev.slice(prefix, prefix + CHUNK) === next.slice(prefix, prefix + CHUNK)) prefix += CHUNK;
    while (prefix < minLen && prev.charCodeAt(prefix) === next.charCodeAt(prefix)) prefix++;
    const maxSuffix = minLen - prefix;
    let suffix = 0;
    while (suffix + CHUNK <= maxSuffix && prev.slice(prevLen - suffix - CHUNK, prevLen - suffix) === next.slice(nextLen - suffix - CHUNK, nextLen - suffix)) suffix += CHUNK;
    while (suffix < maxSuffix && prev.charCodeAt(prevLen - suffix - 1) === next.charCodeAt(nextLen - suffix - 1)) suffix++;
    return { prefix, prevEnd: prevLen - suffix, nextEnd: nextLen - suffix };
  }

  function shiftBlock(block: RenderedBlock, lineDelta: number): RenderedBlock {
    const itemRanges = block.itemRanges;
    let shiftedItems: [number, number][] | undefined;
    if (itemRanges) {
      shiftedItems = new Array<[number, number]>(itemRanges.length);
      for (let i = 0; i < itemRanges.length; i++) {
        const pair = itemRanges[i]!;
        shiftedItems[i] = [pair[0] + lineDelta, pair[1] + lineDelta];
      }
    }
    return {
      ...block,
      sourceRange: [block.sourceRange[0] + lineDelta, block.sourceRange[1] + lineDelta],
      ...(shiftedItems ? { itemRanges: shiftedItems } : {}),
    };
  }

  function findFirstH1Title(metas: DirtyBlockMeta[]): { index: number; title: string } {
    for (let i = 0; i < metas.length; i++) {
      const headings = metas[i]!.headings;
      if (!headings) continue;
      for (let h = 0; h < headings.length; h++) {
        if (headings[h]!.isH1) return { index: i, title: headings[h]!.h1Title ?? "" };
      }
    }
    return { index: -1, title: "" };
  }

  async function computeTitleFromH1(clean: string, raw: string | undefined, filePath: string | null, hasH1: boolean, h1Title: string): Promise<string> {
    if (raw !== undefined) {
      const titleTokens: Token[] = [];
      if (hasH1) {
        const st = new md.core.State("", md, {});
        const h1Open = new st.Token("heading_open", "h1", 1);
        const h1Inline = new st.Token("inline", "", 0);
        const h1Text = new st.Token("text", "", 0);
        h1Text.content = h1Title;
        h1Inline.children = [h1Text];
        titleTokens.push(h1Open, h1Inline);
      }
      return documentTitle(clean, filePath, titleTokens);
    }
    return h1Title || (filePath ? filePath.split(/[/\\]/).pop()!.replace(/\.[^.]*$/, "") : "Untitled");
  }

  function assembleDirtyWindowBlocks(rw: RetainedDirtyWindow): RenderedBlock[] {
    const out: RenderedBlock[] = new Array(rw.blocks.length + (rw.frontmatterBlock ? 1 : 0));
    let idx = 0;
    if (rw.frontmatterBlock) out[idx++] = rw.frontmatterBlock;
    for (let i = 0; i < rw.blocks.length; i++) out[idx++] = rw.blocks[i]!.block;
    return out;
  }

  async function tryDirtyWindowRender(
    clean: string,
    body: string,
    raw: string | undefined,
    offset: number,
    filePath: string | null,
    docKey: string,
    highlighted: boolean,
    isMdx: boolean,
    baseDir: string | undefined,
    initialUrlsJson: string,
  ): Promise<RenderedBlocks | null> {
    if (isMdx) return null;
    const rw = retainedWindows.get(docKey);
    if (!rw) return null;
    const docMap = retainedDocuments.get(docKey);
    if (!docMap) return null;
    if (rw.highlighted !== highlighted || rw.raw !== raw || rw.offset !== offset || rw.baseUrlsJson !== initialUrlsJson) return null;
    let rootUrls: UrlContext | undefined;
    if (rw.rootReady) {
      rootUrls = services.urls?.(baseDir, true) ?? {};
      if (JSON.stringify(rootUrls) !== rw.rootUrlsJson) return null;
    }
    if (body.indexOf("\r") !== -1 || body.indexOf("\0") !== -1) return null;

    if (body === rw.body) {
      services.mark?.("parse-start");
      work.documentsParsed++;
      work.dirtyWindowHits++;
      services.mark?.("parse-end");
      return { title: rw.title, blocks: assembleDirtyWindowBlocks(rw) };
    }

    const prevBlocks = rw.blocks;
    if (!prevBlocks.length || !body.length) return null;

    const { prefix, prevEnd } = diffCharBounds(rw.body, body);
    const prevLineStarts = rw.lineStarts;
    const dirtyLineStart = Math.max(0, findLineForOffset(prevLineStarts, prefix) - 1);
    const diffEndLine = prevEnd > prefix ? findLineForOffset(prevLineStarts, prevEnd - 1) : findLineForOffset(prevLineStarts, prefix);
    const dirtyLineEnd = Math.min(prevLineStarts.length, diffEndLine + 2);

    // Binary search first block with bodyEnd > dirtyLineStart.
    let lo = 0;
    let hi = prevBlocks.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (prevBlocks[mid]!.block.sourceRange[1] - offset <= dirtyLineStart) lo = mid + 1;
      else hi = mid;
    }
    const firstAffected = lo;

    // Binary search first block with bodyStart >= dirtyLineEnd.
    lo = firstAffected;
    hi = prevBlocks.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (prevBlocks[mid]!.block.sourceRange[0] - offset < dirtyLineEnd) lo = mid + 1;
      else hi = mid;
    }
    const lastAffected = lo;

    // Pad by 1 retained neighbor block on each side to catch setext headings, list/table continuations, fences, etc.
    const startBlock = Math.max(0, firstAffected - 1);
    const endBlock = Math.min(prevBlocks.length, lastAffected + 1);
    if (endBlock - startBlock > MAX_DIRTY_BLOCKS) return null;

    // If root URLs differ from base URLs, require an earlier untouched block before startBlock to keep rootReady=true.
    if (rw.rootReady && rw.rootUrlsJson !== rw.baseUrlsJson) {
      if (rw.firstRootTriggerBlock < 0 || startBlock <= rw.firstRootTriggerBlock) return null;
    }

    const sliceStartLine = prevBlocks[startBlock]!.block.sourceRange[0] - offset;
    const sliceStartChar = prevLineStarts[sliceStartLine]!;
    if (sliceStartChar > prefix) return null;

    let prevSliceEndLine: number;
    let prevSliceEndChar: number;
    let nextSliceEndChar: number;
    if (endBlock === prevBlocks.length) {
      prevSliceEndLine = prevLineStarts.length;
      prevSliceEndChar = rw.body.length;
      nextSliceEndChar = body.length;
    } else {
      prevSliceEndLine = prevBlocks[endBlock]!.block.sourceRange[0] - offset;
      prevSliceEndChar = prevLineStarts[prevSliceEndLine]!;
      if (prevSliceEndChar < prevEnd) return null;
      nextSliceEndChar = prevSliceEndChar + (body.length - rw.body.length);
      if (nextSliceEndChar < sliceStartChar) return null;
      if (nextSliceEndChar > sliceStartChar && body.charCodeAt(nextSliceEndChar - 1) !== 10) return null;
    }

    const oldSliceNewlines = countNewlines(rw.body, sliceStartChar, prevSliceEndChar);
    const newSliceNewlines = countNewlines(body, sliceStartChar, nextSliceEndChar);
    if (oldSliceNewlines > MAX_DIRTY_LINES || newSliceNewlines > MAX_DIRTY_LINES) return null;
    const lineDelta = newSliceNewlines - oldSliceNewlines;

    const dirtySlice = body.slice(sliceStartChar, nextSliceEndChar);
    // Bail out immediately if link-reference definitions or footnotes could be introduced or modified.
    if (dirtySlice.includes("]:") || dirtySlice.includes("[^")) return null;

    const sliceEnv: RenderEnv = {
      baseDir,
      urls: rw.rootReady ? { ...(rootUrls ?? services.urls?.(baseDir, true) ?? {}) } : (services.urls?.(baseDir, false) ?? {}),
      ...(rw.rootReady ? { rootReady: true } : {}),
    };
    const sliceState = new md.core.State(dirtySlice, md, sliceEnv);
    for (let i = 0; i < preInlineRules.length; i++) preInlineRules[i]!(sliceState);
    if (sliceEnv.references && Object.keys(sliceEnv.references).length > 0) return null;
    if (sliceEnv.footnotes) return null;

    const preGrouped = groupTokens(sliceState.tokens);
    if (preGrouped.hasHtmlBlock) return null;
    const slicePreSigs = new Array<string>(preGrouped.balancedGroups.length);
    for (let i = 0; i < preGrouped.balancedGroups.length; i++) slicePreSigs[i] = preInlineSignature(preGrouped.balancedGroups[i]!);

    for (let i = 0; i < postInlineRules.length; i++) postInlineRules[i]!(sliceState);
    if (sliceEnv.footnotes || sliceEnv.hasHtmlBlock) return null;
    if (!rw.rootReady && sliceEnv.rootReady) return null;
    if (JSON.stringify(sliceEnv.urls) !== rw.urlsJson) return null;
    if (groupCodeDepthDelta(sliceState.tokens) !== 0) return null;

    const postGrouped = groupTokens(sliceState.tokens);
    if (postGrouped.hasHtmlBlock) return null;
    const groups = postGrouped.balancedGroups;

    // Collect old and new headings to verify GithubSlugger uniqueness across the entire document.
    const oldHeadings: PreInlineHeading[] = [];
    for (let b = startBlock; b < endBlock; b++) {
      const hs = prevBlocks[b]!.headings;
      if (hs) for (let h = 0; h < hs.length; h++) oldHeadings.push(hs[h]!);
    }

    type CandidateGroup = {
      group: Token[];
      baseKey: string;
      cacheKey: string;
      hasFence: boolean;
      author: boolean;
      neededRoot: boolean;
      sourceRange: [number, number];
      itemRanges?: [number, number][];
      headings?: PreInlineHeading[];
      preInlineSig?: string;
    };
    const candidates: CandidateGroup[] = new Array(groups.length);
    const newHeadings: PreInlineHeading[] = [];
    const authorTokens = sliceEnv.authorTokens;
    const rootTriggerTokens = sliceEnv.rootTriggerTokens;
    const lineOffset = offset + sliceStartLine;
    let prevCandidateEnd = -1;

    for (let g = 0; g < groups.length; g++) {
      const group = groups[g]!;
      let hasFence = false;
      let author = false;
      let neededRoot = false;
      let firstLine = Infinity;
      let lastLine = -Infinity;
      let itemRanges: [number, number][] | undefined;
      let groupHeadings: PreInlineHeading[] | undefined;
      for (let t = 0; t < group.length; t++) {
        const token = group[t]!;
        const type = token.type;
        if (type === "fence") hasFence = true;
        else if (type === "list_item_open") {
          itemRanges ??= [];
          if (token.map) itemRanges.push([lineOffset + token.map[0], lineOffset + token.map[1]]);
        } else if (type === "heading_open") {
          const inline = group[t + 1];
          const isH1 = token.tag === "h1";
          const heading: PreInlineHeading = {
            slugText: markdownHeadingText(inline),
            id: String(token.attrGet("id") ?? ""),
            isH1,
            ...(isH1 ? { h1Title: headingTitleText(inline) } : {}),
          };
          (groupHeadings ??= []).push(heading);
          newHeadings.push(heading);
        }
        if (authorTokens && !author && authorTokens.has(token)) author = true;
        if (rootTriggerTokens && !neededRoot && rootTriggerTokens.has(token)) neededRoot = true;
        if (token.map) {
          if (token.map[0] < firstLine) firstLine = token.map[0];
          if (token.map[1] > lastLine) lastLine = token.map[1];
        }
      }
      if (firstLine === Infinity || firstLine < prevCandidateEnd || lastLine < firstLine) return null;
      prevCandidateEnd = lastLine;
      const baseKey = hash(JSON.stringify(tokenState(group)) + (author ? rw.urlsJson : ""));
      const cacheKey = hasFence ? `${highlighted ? "highlight" : "plain"}:${baseKey}` : baseKey;
      candidates[g] = {
        group,
        baseKey,
        cacheKey,
        hasFence,
        author,
        neededRoot,
        sourceRange: [lineOffset + firstLine, lineOffset + lastLine],
        ...(itemRanges ? { itemRanges } : {}),
        ...(groupHeadings ? { headings: groupHeadings } : {}),
        ...(slicePreSigs.length === groups.length ? { preInlineSig: slicePreSigs[g] } : {}),
      };
    }

    // Verify heading slug isolation so no heading ID outside or inside the dirty window can collide or shift.
    if (oldHeadings.length || newHeadings.length) {
      let identicalHeadings = oldHeadings.length === newHeadings.length;
      if (identicalHeadings) {
        for (let i = 0; i < oldHeadings.length; i++) {
          if (oldHeadings[i]!.id !== newHeadings[i]!.id || oldHeadings[i]!.slugText !== newHeadings[i]!.slugText) {
            identicalHeadings = false;
            break;
          }
        }
      }
      if (!identicalHeadings) {
        const oldIds = new Set<string>();
        for (let i = 0; i < oldHeadings.length; i++) oldIds.add(oldHeadings[i]!.id);
        const outsideHas = (id: string) => rw.headingIds.has(id) && !oldIds.has(id);
        const hasOutsideDuplicate = (base: string) => {
          let k = 1;
          while (oldIds.has(FRAGMENT_PREFIX + base + "-" + k)) k++;
          return outsideHas(FRAGMENT_PREFIX + base + "-" + k);
        };
        for (let i = 0; i < oldHeadings.length; i++) {
          const oh = oldHeadings[i]!;
          const oldSlug = oh.id.startsWith(FRAGMENT_PREFIX) ? oh.id.slice(FRAGMENT_PREFIX.length) : oh.id;
          const oldBase = baseSlugOf(oh.slugText);
          if (oldBase !== oldSlug) return null;
          if (hasOutsideDuplicate(oldBase)) return null;
          const m = /^(.+)-(\d+)$/.exec(oldSlug);
          if (m && rw.headingIds.has(FRAGMENT_PREFIX + m[1]!)) return null;
        }
        for (let i = 0; i < newHeadings.length; i++) {
          const nh = newHeadings[i]!;
          const newSlug = nh.id.startsWith(FRAGMENT_PREFIX) ? nh.id.slice(FRAGMENT_PREFIX.length) : nh.id;
          const newBase = baseSlugOf(nh.slugText);
          if (outsideHas(nh.id)) return null;
          if (outsideHas(FRAGMENT_PREFIX + newBase)) return null;
          if (hasOutsideDuplicate(newBase)) return null;
          const m = /^(.+)-(\d+)$/.exec(newSlug);
          if (m && rw.headingIds.has(FRAGMENT_PREFIX + m[1]!)) return null;
        }
      }
    }

    // Verify padded left and right neighbor blocks survived identically across the dirty boundary.
    const hasLeftNeighbor = startBlock > 0 && startBlock < firstAffected;
    const hasRightNeighbor = endBlock < prevBlocks.length && endBlock - 1 >= lastAffected;
    const minNeeded = (hasLeftNeighbor ? 1 : 0) + (hasRightNeighbor ? 1 : 0);
    if (candidates.length < minNeeded) return null;
    if (hasLeftNeighbor) {
      const leftCand = candidates[0]!;
      const leftPrev = prevBlocks[startBlock]!;
      if (leftCand.baseKey !== leftPrev.baseKey ||
          leftCand.sourceRange[0] !== leftPrev.block.sourceRange[0] ||
          leftCand.sourceRange[1] !== leftPrev.block.sourceRange[1]) return null;
    }
    if (hasRightNeighbor) {
      const rightCand = candidates[candidates.length - 1]!;
      const rightPrev = prevBlocks[endBlock - 1]!;
      if (rightCand.baseKey !== rightPrev.baseKey ||
          rightCand.sourceRange[0] !== rightPrev.block.sourceRange[0] + lineDelta ||
          rightCand.sourceRange[1] !== rightPrev.block.sourceRange[1] + lineDelta) return null;
    }

    // Verify duplicate baseKey (~seen) numbering will not shift any tail block.
    const oldKeyCounts = new Map<string, number>();
    const firstOldOcc = new Map<string, number>();
    for (let b = startBlock; b < endBlock; b++) {
      const meta = prevBlocks[b]!;
      const prevC = oldKeyCounts.get(meta.baseKey);
      if (prevC === undefined) {
        oldKeyCounts.set(meta.baseKey, 1);
        firstOldOcc.set(meta.baseKey, meta.occ);
      } else {
        oldKeyCounts.set(meta.baseKey, prevC + 1);
      }
    }
    const newKeyCounts = new Map<string, number>();
    for (let g = 0; g < candidates.length; g++) {
      const k = candidates[g]!.baseKey;
      newKeyCounts.set(k, (newKeyCounts.get(k) ?? 0) + 1);
    }
    for (const [k, oldC] of oldKeyCounts) {
      const newC = newKeyCounts.get(k) ?? 0;
      if (oldC !== newC) {
        const prefixC = firstOldOcc.get(k)!;
        const tailC = (rw.baseKeyCounts.get(k) ?? 0) - prefixC - oldC;
        if (tailC > 0) return null;
      }
    }
    for (const k of newKeyCounts.keys()) {
      if (!oldKeyCounts.has(k) && (rw.baseKeyCounts.get(k) ?? 0) > 0) return null;
    }

    // All hazard checks passed! Commit the localized render.
    services.mark?.("parse-start");
    work.documentsParsed++;
    work.dirtyWindowHits++;
    services.mark?.("parse-end");

    services.mark?.("highlight-prepare-start");
    await prepareMath(sliceState.tokens);
    if (highlighted) await services.prepareHighlighting?.(sliceState.tokens);
    services.mark?.("highlight-prepare-end");
    highlighting = highlighted;

    services.mark?.("html-serialize-start");
    const localSeen = new Map<string, number>();
    const preInlineDoc = retainedPreInline.get(docKey);
    const newMetas: DirtyBlockMeta[] = new Array(candidates.length);
    const addedCacheKeys = new Map<string, { count: number; entry: CacheEntry }>();
    const removedCacheKeys = new Map<string, number>();
    for (let b = startBlock; b < endBlock; b++) {
      const ck = prevBlocks[b]!.cacheKey;
      removedCacheKeys.set(ck, (removedCacheKeys.get(ck) ?? 0) + 1);
    }

    for (let g = 0; g < candidates.length; g++) {
      const cand = candidates[g]!;
      const entry = renderEntry(cand.group, sliceEnv, rw.urlsJson, cand.cacheKey, cand.author, highlighted);
      const prevAdd = addedCacheKeys.get(cand.cacheKey);
      if (prevAdd) prevAdd.count++;
      else addedCacheKeys.set(cand.cacheKey, { count: 1, entry });

      const basePrefix = firstOldOcc.get(cand.baseKey) ?? 0;
      const localIdx = localSeen.get(cand.baseKey) ?? 0;
      localSeen.set(cand.baseKey, localIdx + 1);
      const occ = basePrefix + localIdx;
      const block: RenderedBlock = {
        key: occ ? `${cand.baseKey}~${occ}` : cand.baseKey,
        fingerprint: entry.fingerprint,
        ...entry.rendered,
        urls: sliceEnv.urls,
        sourceRange: cand.sourceRange,
        ...(cand.itemRanges ? { itemRanges: cand.itemRanges } : {}),
      };
      newMetas[g] = {
        block,
        baseKey: cand.baseKey,
        cacheKey: cand.cacheKey,
        occ,
        ...(cand.headings ? { headings: cand.headings } : {}),
        neededRoot: cand.neededRoot,
        ...(cand.preInlineSig !== undefined ? { preInlineSig: cand.preInlineSig } : {}),
      };
      if (preInlineDoc && cand.preInlineSig !== undefined) {
        storePreInlineBlock(preInlineDoc.blocks, cand.preInlineSig, {
          blockKey: cand.baseKey,
          cacheKey: cand.cacheKey,
          entry,
          hasFence: cand.hasFence,
          author: cand.author,
          neededRoot: cand.neededRoot,
          resolvedWithRoot: rw.rootReady,
          ...(cand.headings ? { headings: cand.headings } : {}),
        });
      }
    }
    services.mark?.("html-serialize-end");

    // Delta-update retained cache entries & CacheBudget accounting.
    for (const [ck, { count, entry }] of addedCacheKeys) {
      const prevCount = rw.cacheKeyCounts.get(ck) ?? 0;
      rw.cacheKeyCounts.set(ck, prevCount + count);
      if (prevCount === 0) retainKeyForDocument(docMap, ck, entry);
    }
    for (const [ck, count] of removedCacheKeys) {
      const nextCount = (rw.cacheKeyCounts.get(ck) ?? 0) - count;
      if (nextCount <= 0) {
        rw.cacheKeyCounts.delete(ck);
        unretainKeyForDocument(docMap, ck);
      } else {
        rw.cacheKeyCounts.set(ck, nextCount);
      }
    }

    // Update baseKeyCounts and headingIds.
    for (const [k, oldC] of oldKeyCounts) {
      const nextC = (rw.baseKeyCounts.get(k) ?? 0) - oldC;
      if (nextC <= 0) rw.baseKeyCounts.delete(k);
      else rw.baseKeyCounts.set(k, nextC);
    }
    for (const [k, newC] of newKeyCounts) {
      rw.baseKeyCounts.set(k, (rw.baseKeyCounts.get(k) ?? 0) + newC);
    }
    for (let i = 0; i < oldHeadings.length; i++) rw.headingIds.delete(oldHeadings[i]!.id);
    for (let i = 0; i < newHeadings.length; i++) rw.headingIds.add(newHeadings[i]!.id);

    // Build spliced DirtyBlockMeta array and output RenderedBlock array.
    const blockDelta = newMetas.length - (endBlock - startBlock);
    const totalBodyBlocks = prevBlocks.length + blockDelta;
    const nextBlocks: DirtyBlockMeta[] = new Array(totalBodyBlocks);
    const outOffset = rw.frontmatterBlock ? 1 : 0;
    const outBlocks: RenderedBlock[] = new Array(totalBodyBlocks + outOffset);
    if (rw.frontmatterBlock) outBlocks[0] = rw.frontmatterBlock;

    for (let i = 0; i < startBlock; i++) {
      const m = prevBlocks[i]!;
      nextBlocks[i] = m;
      outBlocks[i + outOffset] = m.block;
    }
    for (let i = 0; i < newMetas.length; i++) {
      const m = newMetas[i]!;
      nextBlocks[startBlock + i] = m;
      outBlocks[startBlock + i + outOffset] = m.block;
    }
    if (lineDelta === 0) {
      for (let i = endBlock; i < prevBlocks.length; i++) {
        const m = prevBlocks[i]!;
        nextBlocks[i + blockDelta] = m;
        outBlocks[i + blockDelta + outOffset] = m.block;
      }
    } else {
      for (let i = endBlock; i < prevBlocks.length; i++) {
        const m = prevBlocks[i]!;
        const shifted = shiftBlock(m.block, lineDelta);
        const updated: DirtyBlockMeta = { ...m, block: shifted };
        nextBlocks[i + blockDelta] = updated;
        outBlocks[i + blockDelta + outOffset] = shifted;
      }
    }

    // Update lineStarts incrementally.
    const charDelta = body.length - rw.body.length;
    const nextLineStarts = new Int32Array(prevLineStarts.length + lineDelta);
    nextLineStarts.set(prevLineStarts.subarray(0, sliceStartLine + 1), 0);
    let lineIdx = sliceStartLine + 1;
    let nlPos = sliceStartChar;
    while ((nlPos = body.indexOf("\n", nlPos)) !== -1 && nlPos < nextSliceEndChar) {
      nextLineStarts[lineIdx++] = nlPos + 1;
      nlPos++;
    }
    if (endBlock < prevBlocks.length) {
      for (let i = prevSliceEndLine + 1; i < prevLineStarts.length; i++) {
        nextLineStarts[i + lineDelta] = prevLineStarts[i]! + charDelta;
      }
    }

    // Update title only if the first H1 could have changed.
    let newSliceH1Index = -1;
    let newSliceH1Title = "";
    for (let i = 0; i < newMetas.length; i++) {
      const hs = newMetas[i]!.headings;
      if (!hs) continue;
      for (let h = 0; h < hs.length; h++) {
        if (hs[h]!.isH1) { newSliceH1Index = startBlock + i; newSliceH1Title = hs[h]!.h1Title ?? ""; break; }
      }
      if (newSliceH1Index >= 0) break;
    }
    if (rw.firstH1BlockIndex >= 0 && rw.firstH1BlockIndex < startBlock) {
      // First H1 is untouched before the dirty window.
    } else if (newSliceH1Index >= 0) {
      rw.firstH1BlockIndex = newSliceH1Index;
      rw.title = await computeTitleFromH1(clean, raw, filePath, true, newSliceH1Title);
    } else if (rw.firstH1BlockIndex >= endBlock) {
      rw.firstH1BlockIndex += blockDelta;
    } else if (rw.firstH1BlockIndex >= startBlock && rw.firstH1BlockIndex < endBlock) {
      const found = findFirstH1Title(nextBlocks);
      rw.firstH1BlockIndex = found.index;
      rw.title = await computeTitleFromH1(clean, raw, filePath, found.index >= 0, found.title);
    }

    rw.body = body;
    rw.lineStarts = nextLineStarts;
    rw.blocks = nextBlocks;
    return { title: rw.title, blocks: outBlocks };
  }

  function upgradeRetainedEntry(document: string, docMap: Map<string, CacheEntry>, oldKey: string, newKey: string, entry: CacheEntry): void {
    if (retainedDocuments.get(document) !== docMap) return;
    if (docMap.has(newKey)) return;
    docMap.set(newKey, entry);
    const heldNew = retainedBlocks.get(newKey);
    if (heldNew) {
      heldNew.documents++;
    } else {
      blockCache.delete(newKey);
      retainedBlocks.set(newKey, { entry, documents: 1 });
      cacheBudget.retain(entry.bytes + ENTRY_BYTES);
    }
    if (oldKey !== newKey && docMap.delete(oldKey)) {
      const heldOld = retainedBlocks.get(oldKey);
      if (heldOld && --heldOld.documents === 0) {
        retainedBlocks.delete(oldKey);
        cacheBudget.retain(-(heldOld.entry.bytes + ENTRY_BYTES));
        if (cacheBudget.bytes + heldOld.entry.bytes + ENTRY_BYTES <= cacheBudget.maxBytes) {
          blockCache.set(oldKey, heldOld.entry, heldOld.entry.bytes);
        }
      }
    }
  }

  function preInlineSignature(group: Token[]): string {
    const len = group.length;
    if (len === 1) {
      const t = group[0]!;
      if (!t.attrs && !t.meta) return `1\0${t.type}\0${t.tag}\0${t.info}\0${t.markup}\0${t.content}`;
    } else if (len === 3) {
      const t0 = group[0]!, t1 = group[1]!, t2 = group[2]!;
      if (t1.type === "inline" && !t0.attrs && !t0.meta && !t1.attrs && !t1.meta && !t2.attrs && !t2.meta) {
        return `3\0${t0.type}\0${t0.tag}\0${t0.markup}\0${t1.content}`;
      }
    }
    let out = "";
    for (let i = 0; i < len; i++) {
      const t = group[i]!;
      out += `${t.type}\x1f${t.tag}\x1f${t.nesting}\x1f${t.level}\x1f${t.hidden ? "1" : "0"}\x1f${t.markup}\x1f${t.info}\x1f${t.content}`;
      if (t.attrs) {
        out += "\x1e";
        for (let a = 0; a < t.attrs.length; a++) out += `${t.attrs[a]![0]}=${t.attrs[a]![1]}\x1d`;
      }
      if (t.meta) out += `\x1c${JSON.stringify(t.meta)}`;
      out += "\0";
    }
    return out;
  }

  function headingTitleText(inline?: Token): string {
    const children = inline?.children;
    if (!children) return "";
    let text = "";
    for (let i = 0; i < children.length; i++) {
      const child = children[i]!;
      const t = child.type;
      if (t === "text" || t === "code_inline" || t === "image" || t === "math_inline") text += child.content;
    }
    return text.trim();
  }

  function groupCodeDepthDelta(tokens: Token[]): number {
    let delta = 0;
    for (let i = 0; i < tokens.length; i++) {
      const tok = tokens[i]!;
      if (tok.type === "html_inline" && /^<\/?(?:code|pre)\b/i.test(tok.content)) delta += tok.content.startsWith("</") ? -1 : 1;
      if (tok.children) delta += groupCodeDepthDelta(tok.children);
    }
    return delta;
  }

  function sameHeadings(a: PreInlineHeading[] | undefined, b: PreInlineHeading[] | undefined): boolean {
    if (a === b) return true;
    if (!a || !b || a.length !== b.length) return false;
    for (let i = 0; i < a.length; i++) if (a[i]!.id !== b[i]!.id) return false;
    return true;
  }

  function storePreInlineBlock(map: Map<string, PreInlineBlock>, sig: string, item: PreInlineBlock): void {
    const existing = map.get(sig);
    if (!existing) { map.set(sig, item); return; }
    if (existing.resolvedWithRoot === item.resolvedWithRoot && sameHeadings(existing.headings, item.headings)) return;
    const variants = (existing.variants ??= []);
    for (let i = 0; i < variants.length; i++) {
      const v = variants[i]!;
      if (v.resolvedWithRoot === item.resolvedWithRoot && sameHeadings(v.headings, item.headings)) return;
    }
    variants.push(item);
  }

  function groupTokens(tokens: Token[]): { balancedGroups: Token[][]; hasHtmlBlock: boolean } {
    const groups: Token[][] = [];
    let depth = 0;
    let hasHtmlBlock = false;
    for (let i = 0; i < tokens.length; i++) {
      const token = tokens[i]!;
      if (token.type === "html_block") hasHtmlBlock = true;
      if (depth === 0) groups.push([]);
      groups[groups.length - 1]!.push(token);
      depth += token.nesting;
    }
    return { balancedGroups: hasHtmlBlock ? groupRawWrappers(groups) : groups, hasHtmlBlock };
  }

  function extractGroupRanges(group: Token[], offset: number, sourceLine: (line: number) => number, getLineCount: () => number): { sourceRange: [number, number]; itemRanges?: [number, number][] } {
    let firstLine = Infinity;
    let lastLine = -Infinity;
    let itemRanges: [number, number][] | undefined;
    for (let i = 0; i < group.length; i++) {
      const token = group[i]!;
      if (token.type === "list_item_open") {
        itemRanges ??= [];
        if (token.map) itemRanges.push([offset + sourceLine(token.map[0]), offset + sourceLine(token.map[1])]);
      }
      if (token.map) {
        if (token.map[0] < firstLine) firstLine = token.map[0];
        if (token.map[1] > lastLine) lastLine = token.map[1];
      }
    }
    const sourceRange: [number, number] = firstLine !== Infinity
      ? [offset + sourceLine(firstLine), offset + sourceLine(lastLine)]
      : [offset + getLineCount() - 1, offset + getLineCount() - 1];
    return itemRanges ? { sourceRange, itemRanges } : { sourceRange };
  }

  function defaultHash(s: string): string {
    // Two interleaved 32-bit FNV lanes via Math.imul: all-int32, no BigInt, ~100x faster
    // per character. Plenty of collision resistance for cache keys on one machine.
    let a = 0x811c9dc5;
    let b = 0x811c9dc5 ^ 0x9e3779b9;
    for (let i = 0; i < s.length; i++) {
      const c = s.charCodeAt(i);
      a = Math.imul(a ^ c, 0x01000193);
      b = Math.imul(b ^ c, 0x85ebca6b);
      b = (b << 13) | (b >>> 19);
    }
    return (a >>> 0).toString(36) + (b >>> 0).toString(36);
  }


  function tokenState(tokens: Token[]): unknown[] {
    return tokens.map((token) => [
      token.type, token.tag, token.attrs, token.nesting, token.content,
      token.info, token.markup, token.hidden, token.meta,
      token.children ? tokenState(token.children) : null,
    ]);
  }

  // Unchanged sources are rendered repeatedly (mode switches, cache checks), so reuse recent parses.
  const mdxCache = new ByteCache<MdxRanges>(cacheBudget);
  async function cachedMdxRanges(src: string): Promise<MdxRanges> {
    const hit = mdxCache.get(src);
    if (hit) {
      return hit;
    }
    const { findMdxRanges } = await import("./mdx-ranges.js");
    const ranges = findMdxRanges(src);
    mdxCache.set(src, ranges, 2 * byteLength(src) + 2 * byteLength(JSON.stringify({ ranges, error: ranges.error })));
    return ranges;
  }

  function renderEntry(group: Token[], env: RenderEnv, urlsJson: string, cacheKey: string, author: boolean, highlighted: boolean, next?: Map<string, CacheEntry>): CacheEntry {
    let entry = next?.get(cacheKey) ?? retainedBlocks.get(cacheKey)?.entry ?? blockCache.get(cacheKey);
    if (entry === undefined) {
      highlighting = highlighted;
      const html = md.renderer.render(group, md.options, env);
      work.blocksRendered++;
      const rendered: RenderedHtml = { html, urls: env.urls };
      if (author) rendered.content = planSequence(group, env, false);
      const htmlBytes = byteLength(rendered.html);
      const bytes = byteLength(cacheKey) + htmlBytes + (rendered.content ? byteLength(JSON.stringify(rendered.content)) : 0);
      entry = { rendered, bytes: 2 * bytes, htmlBytes };
    }
    if (entry.fingerprint === undefined || entry.fingerprintUrls !== urlsJson) {
      entry.fingerprint = hash(entry.rendered.html + (entry.rendered.content ? JSON.stringify(entry.rendered.content) : "") + urlsJson);
      work.fingerprintsHashed++;
      entry.fingerprintUrls = urlsJson;
    }
    if (next) next.set(cacheKey, entry);
    else if (!retainedBlocks.has(cacheKey)) blockCache.set(cacheKey, entry, entry.bytes);
    return entry;
  }

  async function* renderBlockBatches(src: string, filePath: string | null, highlighted = true, isMdx = /\.mdx$/i.test(filePath ?? ""), deferred?: DeferredHighlight, retainKey?: string, skipDirtyWindow = false): AsyncGenerator<RenderedBlocks> {
    highlighting = highlighted;
    const clean = src.charCodeAt(0) === 0xFEFF ? src.slice(1) : src;
    const { body, raw } = splitFrontmatter(clean);
    services.mark?.("mdx-parse-start");
    const ranges = isMdx ? await cachedMdxRanges(src) : undefined;
    services.mark?.("mdx-parse-end");
    const mdx: MdxResult | undefined = ranges ? { ranges: [...ranges], error: ranges.error } : undefined;
    const baseDir = directory(filePath);
    const docKey = retainKey ?? filePath ?? "";
    const env: RenderEnv = { baseDir, urls: services.urls?.(baseDir, false) ?? {} };
    const initialUrlsJson = JSON.stringify(env.urls);
    const offset = clean.length === body.length ? 0 : (clean.slice(0, clean.length - body.length).match(/\r\n|[\r\n]/g)?.length ?? 0);

    if (!isMdx && !deferred && !skipDirtyWindow) {
      const fast = await tryDirtyWindowRender(clean, body, raw, offset, filePath, docKey, highlighted, isMdx, baseDir, initialUrlsJson);
      if (fast) {
        let batch: RenderedBlock[] = [];
        let batchBytes = 0;
        for (let i = 0; i < fast.blocks.length; i++) {
          const b = fast.blocks[i]!;
          batch.push(b);
          batchBytes += byteLength(b.html);
          if (batchBytes >= BLOCK_BATCH_BYTES) {
            yield { title: fast.title, blocks: batch };
            batch = [];
            batchBytes = 0;
            highlighting = highlighted;
          }
        }
        if (batch.length || !fast.blocks.length) yield { title: fast.title, blocks: batch };
        return;
      }
    }

    let text = body;
    let sourceLine = (line: number) => line;
    if (ranges) {
      const bodyOffset = src.length - body.length;
      const usable = ranges.filter((range) => !ranges.error || range.end <= ranges.error.start).map((range) => ({
        ...range, start: range.start - bodyOffset, end: range.end - bodyOffset,
        syntax: range.syntax.map((span) => ({ ...span, start: span.start - bodyOffset, end: span.end - bodyOffset })),
      }));
      const validBody = ranges.error ? body.slice(0, Math.max(0, ranges.error.start - bodyOffset)) : body;
      const renderChild = async (preview: MdxPreview, inline: boolean): Promise<RenderNode> => {
        const childEnv = { ...env, mdxNodes: preview.nodes };
        const childTokens = inline ? md.parseInline(preview.text.trim(), childEnv) : md.parse(preview.text, childEnv);
        await prepareMath(childTokens);
        if (highlighted) await services.prepareHighlighting?.(childTokens);
        else if (deferred) for (const token of childTokens) if (highlightLanguage(token)) deferred.mdxFences.push(token);
        highlighting = highlighted;
        return planSequence(childTokens, childEnv, false);
      };
      const preview = await mapMdxPreview(validBody, usable, renderChild);
      text = preview.text;
      env.mdxNodes = preview.nodes;
      sourceLine = (line) => preview.lineMap[line] ?? preview.endLine;
    }

    let cachedLineCount: number | undefined;
    const getLineCount = () => cachedLineCount ??= 1 + (body.match(/\r\n|[\r\n]/g)?.length ?? 0);

    services.mark?.("parse-start");
    work.documentsParsed++;
    const state = new md.core.State(text, md, env);
    for (let i = 0; i < preInlineRules.length; i++) preInlineRules[i]!(state);

    const refsSig = env.references ? JSON.stringify(env.references) : "";
    const retained = !isMdx && !deferred && !env.footnotes ? retainedPreInline.get(docKey) : undefined;
    const canTryPreInline = Boolean(
      retained &&
      retained.highlighted === highlighted &&
      retained.refsSig === refsSig &&
      retained.baseUrlsJson === initialUrlsJson &&
      (retained.rootUrlsJson === undefined || JSON.stringify(services.urls?.(baseDir, true) ?? {}) === retained.rootUrlsJson)
    );

    if (canTryPreInline && retained) {
      const { balancedGroups } = groupTokens(state.tokens);
      const slugger = new GithubSlugger();
      let seenH1 = false;
      let firstH1Title = "";
      let bailed = false;
      type PlannedHit = { kind: "hit"; sig: string; group: Token[]; hit: PreInlineBlock };
      type PlannedMiss = { kind: "miss"; sig: string; group: Token[]; author: boolean; neededRoot: boolean; resolvedWithRoot: boolean; headings?: PreInlineHeading[] };
      const plan: (PlannedHit | PlannedMiss)[] = new Array(balancedGroups.length);
      const missedTokens: Token[] = [];

      for (let g = 0; g < balancedGroups.length; g++) {
        const group = balancedGroups[g]!;
        const sig = preInlineSignature(group);
        const rawHit = retained.blocks.get(sig);
        const resolvedWithRoot = env.rootReady === true;

        let matched: PreInlineBlock | undefined;
        let precomputedHeadingIds: string[] | undefined;

        if (rawHit) {
          if (rawHit.headings) {
            const expectedIds: string[] = new Array(rawHit.headings.length);
            for (let h = 0; h < rawHit.headings.length; h++) expectedIds[h] = headingId(slugger, rawHit.headings[h]!.slugText);
            const matchesVariant = (cand: PreInlineBlock) => {
              if (cand.resolvedWithRoot !== resolvedWithRoot || !cand.headings || cand.headings.length !== expectedIds.length) return false;
              for (let h = 0; h < expectedIds.length; h++) if (cand.headings[h]!.id !== expectedIds[h]) return false;
              return true;
            };
            if (matchesVariant(rawHit)) matched = rawHit;
            else if (rawHit.variants) {
              for (let v = 0; v < rawHit.variants.length; v++) {
                if (matchesVariant(rawHit.variants[v]!)) { matched = rawHit.variants[v]!; break; }
              }
            }
            if (!matched) precomputedHeadingIds = expectedIds;
          } else {
            if (rawHit.resolvedWithRoot === resolvedWithRoot) matched = rawHit;
            else if (rawHit.variants) {
              for (let v = 0; v < rawHit.variants.length; v++) {
                if (rawHit.variants[v]!.resolvedWithRoot === resolvedWithRoot) { matched = rawHit.variants[v]!; break; }
              }
            }
          }
        }

        if (matched) {
          if (matched.headings && !seenH1) {
            for (let h = 0; h < matched.headings.length; h++) {
              const info = matched.headings[h]!;
              if (info.isH1) { seenH1 = true; firstH1Title = info.h1Title ?? ""; break; }
            }
          }
          if (matched.neededRoot && !env.rootReady) {
            Object.assign(env.urls, services.urls?.(env.baseDir, true));
            env.rootReady = true;
          }
          plan[g] = { kind: "hit", sig, group, hit: matched };
          continue;
        }

        // Miss: run post-inline rules ONLY on this block's tokens.
        const groupState = new md.core.State(text, md, env);
        groupState.tokens = group;
        for (let r = 0; r < postInlineBeforeHeading.length; r++) postInlineBeforeHeading[r]!(groupState);
        if (env.footnotes) { bailed = true; break; }
        const processed = groupState.tokens;
        let groupHeadings: PreInlineHeading[] | undefined;
        let headingCursor = 0;
        for (let i = 0; i < processed.length; i++) {
          const tok = processed[i]!;
          if (tok.type !== "heading_open") continue;
          const inline = processed[i + 1];
          const slugText = markdownHeadingText(inline);
          const id = precomputedHeadingIds && headingCursor < precomputedHeadingIds.length
            ? precomputedHeadingIds[headingCursor++]!
            : headingId(slugger, slugText);
          tok.attrSet("id", id);
          const isH1 = tok.tag === "h1";
          const h1Title = isH1 ? headingTitleText(inline) : undefined;
          if (isH1 && !seenH1) { seenH1 = true; firstH1Title = h1Title ?? ""; }
          (groupHeadings ??= []).push({ slugText, id, isH1, ...(isH1 ? { h1Title } : {}) });
        }
        env.lastUrlsAuthor = false;
        env.lastUrlsRoot = false;
        for (let r = 0; r < postInlineAfterHeading.length; r++) postInlineAfterHeading[r]!(groupState);
        const author = Boolean(env.lastUrlsAuthor);
        const neededRoot = Boolean(env.lastUrlsRoot);
        if (author && groupCodeDepthDelta(processed) !== 0) { bailed = true; break; }
        for (let i = 0; i < processed.length; i++) missedTokens.push(processed[i]!);
        plan[g] = { kind: "miss", sig, group: processed, author, neededRoot, resolvedWithRoot, ...(groupHeadings ? { headings: groupHeadings } : {}) };
      }

      const urlsJson = JSON.stringify(env.urls);
      if (!bailed && urlsJson === retained.urlsJson) {
        services.mark?.("parse-end");
        services.mark?.("highlight-prepare-start");
        if (missedTokens.length) {
          await prepareMath(missedTokens);
          if (highlighted) await services.prepareHighlighting?.(missedTokens);
        }
        services.mark?.("highlight-prepare-end");
        highlighting = highlighted;
        services.mark?.("html-serialize-start");

        let title: string;
        if (raw !== undefined) {
          const titleTokens: Token[] = [];
          if (seenH1) {
            const h1Open = new state.Token("heading_open", "h1", 1);
            const h1Inline = new state.Token("inline", "", 0);
            const h1Text = new state.Token("text", "", 0);
            h1Text.content = firstH1Title;
            h1Inline.children = [h1Text];
            titleTokens.push(h1Open, h1Inline);
          }
          title = await documentTitle(clean, filePath, titleTokens);
        } else {
          title = firstH1Title || (filePath ? filePath.split(/[/\\]/).pop()!.replace(/\.[^.]*$/, "") : "Untitled");
        }

        let blocks: RenderedBlock[] = [];
        let batchBytes = 0;
        const result = (): RenderedBlocks => ({ ...(mdx ? { mdx } : {}), title, blocks });
        const seenKeys = new Map<string, number>();
        const next = new Map<string, CacheEntry>();
        const nextPreInlineBlocks = new Map<string, PreInlineBlock>();
        const canCaptureWindow = !isMdx && !deferred && !env.footnotes && !refsSig && !env.hasHtmlBlock && body.indexOf("\r") === -1 && body.indexOf("\0") === -1;
        let windowSafe = canCaptureWindow;
        let windowPrevEnd = -1;
        let windowFirstRoot = -1;
        let windowRootCount = 0;
        let windowFirstH1 = -1;
        const windowMetas: DirtyBlockMeta[] | undefined = windowSafe ? new Array(plan.length) : undefined;
        const windowCacheKeyCounts = windowSafe ? new Map<string, number>() : undefined;
        const windowHeadingIds = windowSafe ? new Set<string>() : undefined;
        let frontmatterBlock: RenderedBlock | undefined;
        if (raw !== undefined) {
          const html = await renderFrontmatter(raw);
          frontmatterBlock = { key: "fm" + hash(raw), fingerprint: hash(html + urlsJson), html, urls: env.urls, sourceRange: [0, offset] };
          blocks.push(frontmatterBlock);
        }
        for (let g = 0; g < plan.length; g++) {
          const item = plan[g]!;
          let key: string;
          let cacheKey: string;
          let entry: CacheEntry;
          let neededRoot: boolean;
          let headings: PreInlineHeading[] | undefined;
          let rangesOut: { sourceRange: [number, number]; itemRanges?: [number, number][] };
          if (item.kind === "hit") {
            const hit = item.hit;
            key = hit.blockKey;
            cacheKey = hit.cacheKey;
            entry = hit.entry;
            neededRoot = hit.neededRoot;
            headings = hit.headings;
            next.set(hit.cacheKey, entry);
            storePreInlineBlock(nextPreInlineBlocks, item.sig, {
              blockKey: hit.blockKey,
              cacheKey: hit.cacheKey,
              entry: hit.entry,
              hasFence: hit.hasFence,
              author: hit.author,
              neededRoot: hit.neededRoot,
              resolvedWithRoot: hit.resolvedWithRoot,
              ...(hit.headings ? { headings: hit.headings } : {}),
            });
            rangesOut = extractGroupRanges(item.group, offset, sourceLine, getLineCount);
          } else {
            const group = item.group;
            let hasFence = false;
            for (let t = 0; t < group.length; t++) if (group[t]!.type === "fence") { hasFence = true; break; }
            key = hash(JSON.stringify(tokenState(group)) + (item.author ? urlsJson : ""));
            cacheKey = hasFence ? `${highlighted ? "highlight" : "plain"}:${key}` : key;
            entry = renderEntry(group, env, urlsJson, cacheKey, item.author, highlighted, next);
            neededRoot = item.neededRoot;
            headings = item.headings;
            storePreInlineBlock(nextPreInlineBlocks, item.sig, {
              blockKey: key,
              cacheKey,
              entry,
              hasFence,
              author: item.author,
              neededRoot: item.neededRoot,
              resolvedWithRoot: item.resolvedWithRoot,
              ...(item.headings ? { headings: item.headings } : {}),
            });
            rangesOut = extractGroupRanges(group, offset, sourceLine, getLineCount);
          }
          const seen = seenKeys.get(key) ?? 0;
          seenKeys.set(key, seen + 1);
          const block: RenderedBlock = {
            key: seen ? `${key}~${seen}` : key,
            fingerprint: entry.fingerprint,
            ...entry.rendered,
            urls: env.urls,
            sourceRange: rangesOut.sourceRange,
            ...(rangesOut.itemRanges ? { itemRanges: rangesOut.itemRanges } : {}),
          };
          if (windowSafe && windowMetas) {
            const bStart = rangesOut.sourceRange[0] - offset;
            const bEnd = rangesOut.sourceRange[1] - offset;
            if (bStart < windowPrevEnd || bEnd < bStart) {
              windowSafe = false;
            } else {
              windowPrevEnd = bEnd;
              if (neededRoot) {
                if (windowFirstRoot < 0) windowFirstRoot = g;
                windowRootCount++;
              }
              if (headings) {
                for (let h = 0; h < headings.length; h++) {
                  const info = headings[h]!;
                  windowHeadingIds!.add(info.id);
                  if (info.isH1 && windowFirstH1 < 0) windowFirstH1 = g;
                }
              }
              windowCacheKeyCounts!.set(cacheKey, (windowCacheKeyCounts!.get(cacheKey) ?? 0) + 1);
              windowMetas[g] = {
                block,
                baseKey: key,
                cacheKey,
                occ: seen,
                ...(headings ? { headings } : {}),
                neededRoot,
                preInlineSig: item.sig,
              };
            }
          }
          blocks.push(block);
          batchBytes += entry.htmlBytes;
          if (batchBytes >= BLOCK_BATCH_BYTES) {
            yield result();
            blocks = [];
            batchBytes = 0;
            highlighting = highlighted;
          }
        }
        services.mark?.("html-serialize-end");
        const dirtyWindowRecord: RetainedDirtyWindow | undefined = windowSafe && windowMetas
          ? {
              body,
              lineStarts: buildLineStarts(body),
              raw,
              offset,
              ...(frontmatterBlock ? { frontmatterBlock } : {}),
              highlighted,
              urlsJson,
              baseUrlsJson: initialUrlsJson,
              ...(env.rootReady ? { rootUrlsJson: retained.rootUrlsJson } : {}),
              rootReady: env.rootReady === true,
              firstRootTriggerBlock: windowFirstRoot,
              rootTriggerCount: windowRootCount,
              title,
              firstH1BlockIndex: windowFirstH1,
              blocks: windowMetas,
              baseKeyCounts: seenKeys,
              cacheKeyCounts: windowCacheKeyCounts!,
              headingIds: windowHeadingIds!,
            }
          : undefined;
        retainDocument(docKey, next, {
          highlighted,
          refsSig,
          urlsJson,
          baseUrlsJson: initialUrlsJson,
          ...(env.rootReady ? { rootUrlsJson: retained.rootUrlsJson } : {}),
          blocks: nextPreInlineBlocks,
        }, dirtyWindowRecord);
        if (blocks.length || !plan.length) yield result();
        return;
      }

      // Bailout: reset env & state cleanly for full parse.
      Object.keys(env).forEach((k) => { delete env[k]; });
      env.baseDir = baseDir;
      env.urls = services.urls?.(baseDir, false) ?? {};
      const freshState = new md.core.State(text, md, env);
      for (let i = 0; i < preInlineRules.length; i++) preInlineRules[i]!(freshState);
      state.tokens = freshState.tokens;
      state.src = freshState.src;
    }

    // Record pre-inline signatures before inline parsing so the next edit can reuse unchanged blocks.
    const canCapturePreInline = !isMdx && !env.footnotes;
    let preInlineSigs: string[] | undefined;
    if (canCapturePreInline) {
      const preGroups = groupTokens(state.tokens).balancedGroups;
      preInlineSigs = new Array<string>(preGroups.length);
      for (let i = 0; i < preGroups.length; i++) preInlineSigs[i] = preInlineSignature(preGroups[i]!);
    }
    for (let i = 0; i < postInlineRules.length; i++) postInlineRules[i]!(state);
    const tokens = state.tokens;
    services.mark?.("parse-end");
    services.mark?.("highlight-prepare-start");
    await prepareMath(tokens);
    if (highlighted) await services.prepareHighlighting?.(tokens);
    services.mark?.("highlight-prepare-end");

    const { balancedGroups, hasHtmlBlock: postHasHtmlBlock } = groupTokens(tokens);
    const capturePreInline = Boolean(canCapturePreInline && !env.footnotes && preInlineSigs && preInlineSigs.length === balancedGroups.length);
    highlighting = highlighted;
    services.mark?.("html-serialize-start");
    let blocks: RenderedBlock[] = [];
    let batchBytes = 0;
    const title = await documentTitle(clean, filePath, tokens);
    const result = (): RenderedBlocks => ({ ...(mdx ? { mdx } : {}), title, blocks });
    const seenKeys = new Map<string, number>();
    const next = new Map<string, CacheEntry>();
    const nextPreInlineBlocks = capturePreInline ? new Map<string, PreInlineBlock>() : undefined;
    let preInlineSafe = capturePreInline;
    // Parsing is over, so the URL context no longer changes during this render.
    const urlsJson = JSON.stringify(env.urls);
    const authorTokens = env.authorTokens;
    const rootTriggerTokens = env.rootTriggerTokens;
    const checkFootnote = env.footnoteLabelId !== FOOTNOTE_LABEL_ID;
    let seenRoot = false;
    let windowSafe = Boolean(
      capturePreInline &&
      !deferred &&
      !refsSig &&
      !env.hasHtmlBlock &&
      !postHasHtmlBlock &&
      body.indexOf("\r") === -1 &&
      body.indexOf("\0") === -1
    );
    let windowPrevEnd = -1;
    let windowFirstRoot = -1;
    let windowRootCount = 0;
    let windowFirstH1 = -1;
    const windowMetas: DirtyBlockMeta[] | undefined = windowSafe ? new Array(balancedGroups.length) : undefined;
    const windowCacheKeyCounts = windowSafe ? new Map<string, number>() : undefined;
    const windowHeadingIds = windowSafe ? new Set<string>() : undefined;
    let frontmatterBlock: RenderedBlock | undefined;
    if (raw !== undefined) {
      const html = await renderFrontmatter(raw);
      frontmatterBlock = { key: "fm" + hash(raw), fingerprint: hash(html + urlsJson), html, urls: env.urls, sourceRange: [0, offset] };
      blocks.push(frontmatterBlock);
    }
    for (let g = 0; g < balancedGroups.length; g++) {
      const group = balancedGroups[g]!;
      let hasFence = false;
      let hasFootnote = false;
      let author = false;
      let neededRoot = false;
      let firstLine = Infinity;
      let lastLine = -Infinity;
      let itemRanges: [number, number][] | undefined;
      let groupHeadings: PreInlineHeading[] | undefined;
      for (let t = 0; t < group.length; t++) {
        const token = group[t]!;
        const type = token.type;
        if (type === "fence") hasFence = true;
        else if (type === "list_item_open") {
          itemRanges ??= [];
          if (token.map) itemRanges.push([offset + sourceLine(token.map[0]), offset + sourceLine(token.map[1])]);
        } else if (preInlineSafe && type === "heading_open") {
          const inline = group[t + 1];
          const isH1 = token.tag === "h1";
          (groupHeadings ??= []).push({
            slugText: markdownHeadingText(inline),
            id: String(token.attrGet("id") ?? ""),
            isH1,
            ...(isH1 ? { h1Title: headingTitleText(inline) } : {}),
          });
        }
        if (authorTokens && !author && authorTokens.has(token)) author = true;
        if (rootTriggerTokens && !neededRoot && rootTriggerTokens.has(token)) neededRoot = true;
        if (checkFootnote && !hasFootnote) {
          if (type === "footnote_block_open") hasFootnote = true;
          else if (token.children) {
            for (let c = 0; c < token.children.length; c++) {
              if (token.children[c]!.type === "footnote_ref") { hasFootnote = true; break; }
            }
          }
        }
        if (token.map) {
          if (token.map[0] < firstLine) firstLine = token.map[0];
          if (token.map[1] > lastLine) lastLine = token.map[1];
        }
      }
      const resolvedWithRoot = seenRoot;
      if (neededRoot) seenRoot = true;
      if (preInlineSafe && author && groupCodeDepthDelta(group) !== 0) preInlineSafe = false;
      const footnoteLabel = hasFootnote ? env.footnoteLabelId ?? "" : "";
      const key = hash(JSON.stringify(tokenState(group)) + (author ? urlsJson : "") + footnoteLabel);
      const cacheKey = hasFence ? `${highlighted ? "highlight" : "plain"}:${key}` : key;
      const entry = renderEntry(group, env, urlsJson, cacheKey, author, highlighted, next);
      let preInlineItem: PreInlineBlock | undefined;
      if (preInlineSafe && nextPreInlineBlocks) {
        preInlineItem = {
          blockKey: key,
          cacheKey,
          entry,
          hasFence,
          author,
          neededRoot,
          resolvedWithRoot,
          ...(groupHeadings ? { headings: groupHeadings } : {}),
        };
        storePreInlineBlock(nextPreInlineBlocks, preInlineSigs![g]!, preInlineItem);
      }
      const seen = seenKeys.get(key) ?? 0;
      seenKeys.set(key, seen + 1);
      const sourceRange: [number, number] = firstLine !== Infinity ? [offset + sourceLine(firstLine), offset + sourceLine(lastLine)] : [offset + getLineCount() - 1, offset + getLineCount() - 1];
      const block: RenderedBlock = {
        key: seen ? `${key}~${seen}` : key,
        fingerprint: entry.fingerprint,
        ...entry.rendered,
        urls: env.urls,
        sourceRange,
        ...(itemRanges ? { itemRanges } : {}),
      };
      if (windowSafe && windowMetas) {
        if (!preInlineSafe || firstLine === Infinity || firstLine < windowPrevEnd || lastLine < firstLine) {
          windowSafe = false;
        } else {
          windowPrevEnd = lastLine;
          if (neededRoot) {
            if (windowFirstRoot < 0) windowFirstRoot = g;
            windowRootCount++;
          }
          if (groupHeadings) {
            for (let h = 0; h < groupHeadings.length; h++) {
              const info = groupHeadings[h]!;
              windowHeadingIds!.add(info.id);
              if (info.isH1 && windowFirstH1 < 0) windowFirstH1 = g;
            }
          }
          windowCacheKeyCounts!.set(cacheKey, (windowCacheKeyCounts!.get(cacheKey) ?? 0) + 1);
          windowMetas[g] = {
            block,
            baseKey: key,
            cacheKey,
            occ: seen,
            ...(groupHeadings ? { headings: groupHeadings } : {}),
            neededRoot,
            preInlineSig: preInlineSigs![g]!,
          };
        }
      }
      blocks.push(block);
      if (deferred && hasFence) {
        const fences = group.filter(highlightLanguage);
        if (fences.length) {
          const itemRef = preInlineItem;
          const plainCacheKey = cacheKey;
          const highlightCacheKey = `highlight:${key}`;
          deferred.jobs.push({ fences, render() {
            const enriched = renderEntry(group, env, urlsJson, highlightCacheKey, author, true);
            upgradeRetainedEntry(docKey, next, plainCacheKey, highlightCacheKey, enriched);
            if (itemRef) {
              itemRef.cacheKey = highlightCacheKey;
              itemRef.entry = enriched;
            }
            return enriched.fingerprint === block.fingerprint ? undefined
              : { ...block, ...enriched.rendered, urls: env.urls, fingerprint: enriched.fingerprint };
          } });
        }
      }
      batchBytes += entry.htmlBytes;
      if (batchBytes >= BLOCK_BATCH_BYTES) {
        yield result();
        blocks = [];
        batchBytes = 0;
        highlighting = highlighted;
      }
    }
    if (mdx?.error) {
      const html = `<div class="mdx-error"><span class="mdx-label">Incomplete MDX</span><pre>${escapeHtml(src.slice(mdx.error.start, mdx.error.end))}</pre></div>`;
      blocks.push({ key: "mdx-error" + hash(html), fingerprint: hash(html + urlsJson), html, urls: env.urls, sourceRange: [mdx.error.startLine - 1, mdx.error.endLine] });
    }
    services.mark?.("html-serialize-end");
    const rootUrlsJson = env.rootReady ? JSON.stringify(services.urls?.(baseDir, true) ?? {}) : undefined;
    const preInlineRecord: RetainedPreInline | undefined = preInlineSafe && nextPreInlineBlocks
      ? {
          highlighted,
          refsSig,
          urlsJson,
          baseUrlsJson: initialUrlsJson,
          ...(rootUrlsJson !== undefined ? { rootUrlsJson } : {}),
          blocks: nextPreInlineBlocks,
        }
      : undefined;
    if (deferred && preInlineRecord) {
      deferred.onPatchesComplete = () => {
        if (retainedPreInline.get(docKey) === preInlineRecord) preInlineRecord.highlighted = true;
      };
    }
    const dirtyWindowRecord: RetainedDirtyWindow | undefined = windowSafe && preInlineSafe && windowMetas
      ? {
          body,
          lineStarts: buildLineStarts(body),
          raw,
          offset,
          ...(frontmatterBlock ? { frontmatterBlock } : {}),
          highlighted,
          urlsJson,
          baseUrlsJson: initialUrlsJson,
          ...(rootUrlsJson !== undefined ? { rootUrlsJson } : {}),
          rootReady: env.rootReady === true,
          firstRootTriggerBlock: windowFirstRoot,
          rootTriggerCount: windowRootCount,
          title,
          firstH1BlockIndex: windowFirstH1,
          blocks: windowMetas,
          baseKeyCounts: seenKeys,
          cacheKeyCounts: windowCacheKeyCounts!,
          headingIds: windowHeadingIds!,
        }
      : undefined;
    retainDocument(docKey, next, preInlineRecord, dirtyWindowRecord);
    if (blocks.length || !balancedGroups.length) yield result();
  }

  function renderStream(src: string, filePath: string | null) {
    const deferred: DeferredHighlight = { jobs: [], mdxFences: [] };
    const plain = renderBlockBatches(src, filePath, false, undefined, deferred);
    async function* patches(mdxPlain: RenderedBlock[]): AsyncGenerator<RenderedBlock[]> {
      const { jobs, mdxFences } = deferred;
      // MDX component children are stored as rendered nodes inside their parent tokens.
      if (mdxFences.length) {
        const supported = await services.prepareHighlighting?.(mdxFences);
        if (supported?.size) {
          const result = await renderBlocks(src, filePath);
          const changed = result.blocks.flatMap((block, index) => {
            const before = mdxPlain[index];
            return before && before.fingerprint !== block.fingerprint ? [{ ...block, key: before.key }] : [];
          });
          yield* patchBatches(changed);
          return;
        }
      }
      // Prepare and render a few groups at a time so the worker can take another
      // request between batches, including when the fences have unknown languages.
      for (let start = 0; start < jobs.length; start += 16) {
        const batch = jobs.slice(start, start + 16);
        const supported = await services.prepareHighlighting?.(batch.flatMap(job => job.fences));
        if (supported?.size) yield* patchBatches(highlightJobs(batch, supported));
      }
      deferred.onPatchesComplete?.();
    }
    return { plain, patches };
  }

  function* highlightJobs(jobs: HighlightJob[], supported: ReadonlySet<string>): Generator<RenderedBlock> {
    for (const { fences, render } of jobs) {
      if (!fences.some(token => supported.has(highlightLanguage(token)))) continue;
      const block = render();
      if (block) yield block;
    }
  }

  function* patchBatches(blocks: Iterable<RenderedBlock>): Generator<RenderedBlock[]> {
    let batch: RenderedBlock[] = [];
    let bytes = 0;
    for (const block of blocks) {
      const size = byteLength(block.html) + (block.content ? byteLength(JSON.stringify(block.content)) : 0);
      if (batch.length && bytes + size > BLOCK_BATCH_BYTES) {
        yield batch;
        batch = [];
        bytes = 0;
      }
      batch.push(block);
      bytes += size;
    }
    if (batch.length) yield batch;
  }

  function releaseDocument(filePath: string | null, retainKey?: string): void {
    const docKey = retainKey ?? filePath ?? "";
    retainDocument(docKey, undefined);
    if (last?.docKey === docKey) last = undefined;
  }

  // Mode switches, exports and copies render the text that was just rendered. The last result
  // is returned as it is when the source, the mode and the URL context are all the same.
  let last: { src: string; filePath: string | null; docKey: string; highlighted: boolean; isMdx: boolean; urls: string; result: RenderedBlocks } | undefined;
  const urlState = (filePath: string | null) => {
    const baseDir = directory(filePath);
    return JSON.stringify([services.urls?.(baseDir, false) ?? {}, services.urls?.(baseDir, true) ?? {}]);
  };

  async function renderBlocks(src: string, filePath: string | null, highlighted = true, isMdx = /\.mdx$/i.test(filePath ?? ""), retainKey?: string): Promise<RenderedBlocks> {
    const docKey = retainKey ?? filePath ?? "";
    const urls = urlState(filePath);
    if (last && last.src === src && last.filePath === filePath && last.docKey === docKey && last.highlighted === highlighted && last.isMdx === isMdx && last.urls === urls) {
      return { ...last.result, blocks: last.result.blocks.slice() };
    }
    if (!isMdx) {
      const clean = src.charCodeAt(0) === 0xFEFF ? src.slice(1) : src;
      const { body, raw } = splitFrontmatter(clean);
      const baseDir = directory(filePath);
      const initialUrlsJson = JSON.stringify(services.urls?.(baseDir, false) ?? {});
      const offset = clean.length === body.length ? 0 : (clean.slice(0, clean.length - body.length).match(/\r\n|[\r\n]/g)?.length ?? 0);
      const fast = await tryDirtyWindowRender(clean, body, raw, offset, filePath, docKey, highlighted, isMdx, baseDir, initialUrlsJson);
      if (fast) {
        if (urls === urlState(filePath)) last = { src, filePath, docKey, highlighted, isMdx, urls, result: fast };
        return { ...fast, blocks: fast.blocks.slice() };
      }
    }
    let result: RenderedBlocks = { title: "Untitled", blocks: [] };
    const blocks: RenderedBlock[] = [];
    for await (const batch of renderBlockBatches(src, filePath, highlighted, isMdx, undefined, retainKey, true)) {
      result = batch;
      for (const block of batch.blocks) blocks.push(block);
    }
    result = { ...result, blocks };
    // A render that straddled a context change cannot be reused for the new context.
    if (urls === urlState(filePath)) last = { src, filePath, docKey, highlighted, isMdx, urls, result };
    return { ...result, blocks: blocks.slice() };
  }

  async function renderBody(text: string, baseDir: string | undefined): Promise<RenderedHtml> {
    highlighting = true;
    const env: RenderEnv = { baseDir, urls: services.urls?.(baseDir, false) ?? {} };
    const tokens = md.parse(text, env);
    await prepareMath(tokens);
    await services.prepareHighlighting?.(tokens);
    highlighting = true;
    return { html: md.renderer.render(tokens, md.options, env), urls: env.urls,
      ...(hasAuthor(tokens) ? { content: planSequence(tokens, env, false) } : {}) };
  }

  async function renderMarkdown(src: string, filePath: string | null): Promise<RenderedDoc> {
    const { title, blocks } = await renderBlocks(src, filePath);
    return { title, html: blocks.map((b) => b.html).join(""), urls: blocks[0]?.urls ?? {},
      ...(blocks.some((b) => b.content) ? { content: { kind: "app", parts: blocks.map((b) => b.content ?? { kind: "app", parts: [b.html] }) } satisfies RenderNode } : {}) };
  }

  function renderFragment(src: string, baseDir: string | undefined): Promise<RenderedHtml> {
    return renderBody(src, baseDir);
  }

  function hasAuthor(tokens: Token[]): boolean {
    for (let i = 0; i < tokens.length; i++) {
      const t = tokens[i]!;
      if (t.type === "html_block" || t.type === "html_inline" || t.type === "mdx_preview") return true;
      if (t.children && hasAuthor(t.children)) return true;
    }
    return false;
  }

  // Each app node contains only parser/plugin output. Author strings and app nodes
  // meet only inside an author node, through unpredictable DOM-time placeholder tags.
  function planSequence(tokens: Token[], env: RenderEnv, inline: boolean): RenderNode {
    if (!hasAuthor(tokens)) return { kind: "app", parts: [inline ? md.renderer.renderInline(tokens, md.options, env) : md.renderer.render(tokens, md.options, env)] };
    const parts: (string | RenderNode)[] = [];
    let author = false;
    for (let i = 0; i < tokens.length; i++) {
      const token = tokens[i]!;
      if (token.type === "mdx_preview") {
        const node = previewNodes.get(token);
        if (node) parts.push(node);
      } else if (token.type === "html_block" || token.type === "html_inline") {
        author = true;
        parts.push(token.content);
      } else if (token.type === "inline") {
        parts.push(planSequence(token.children ?? [], env, true));
      } else if (token.nesting === 1) {
        let end = i + 1;
        let depth = 1;
        while (end < tokens.length) {
          depth += tokens[end]!.nesting;
          if (!depth) break;
          end++;
        }
        const renderToken = (idx: number) => {
          const t = tokens[idx]!;
          const rule = md.renderer.rules[t.type];
          return rule ? rule(tokens, idx, md.options, env, md.renderer) : md.renderer.renderToken(tokens, idx, md.options);
        };
        parts.push({ kind: "app", parts: [renderToken(i), planSequence(tokens.slice(i + 1, end), env, inline), end < tokens.length ? renderToken(end) : ""] });
        i = end;
      } else {
        const rule = md.renderer.rules[token.type];
        parts.push({ kind: "app", parts: [rule ? rule(tokens, i, md.options, env, md.renderer) : md.renderer.renderToken(tokens, i, md.options)] });
      }
    }
    return { kind: author ? "author" : "app", parts };
  }
  return { renderBlocks, renderBlockBatches, renderStream, renderMarkdown, renderFragment, releaseDocument, cachedMdxRanges, work };

}
