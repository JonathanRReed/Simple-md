import { ByteCache, CacheBudget } from "./byte-cache.js";
import type { MdxRange, MdxParseError, MdxRanges } from "./mdx-ranges.js";
import { mapMdxPreview, type MdxPreview } from "./mdx-preview.js";
import type { Token } from "markdown-it";
import { createMarkdownParser } from "./markdown-parser.js";
import { FOOTNOTE_LABEL_ID } from "./github-extensions.js";
import { prepareMath } from "./github-math.js";
import { BLOCKED_LINK_TITLE, documentRenderDirectory, resolveAuthorUrl, type UrlContext } from "./url-resolver.js";
import { type RenderedHtml, type RenderNode } from "./render-tree.js";
import GithubSlugger from "github-slugger";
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
type DeferredHighlight = { jobs: HighlightJob[]; mdxFences: Token[] };

const escapeHtml = (s: string) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

// Heading ids are prefixed so a heading named "doc" cannot take over the app's own element ids.
const FRAGMENT_PREFIX = "user-content-";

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
  const serialize = (node: RenderNode): string => {
    const output: string[] = [];
    const stack: (string | RenderNode)[] = [node];
    while (stack.length) {
      const part = stack.pop()!;
      if (typeof part === "string") output.push(part);
      else for (let i = part.parts.length - 1; i >= 0; i--) stack.push(part.parts[i]!);
    }
    return output.join("");
  };
  md.renderer.rules.mdx_preview = (tokens, idx) => {
    // Created by mapMdxPreview in this process. Validate once at the worker boundary.
    const node = previewNodes.get(tokens[idx]!);
    return node ? serialize(node) : "";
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
    for (const tok of state.tokens) {
      if (tok.level === 0 && DIR_BLOCKS.has(tok.type)) tok.attrSet("dir", "auto");
    }
  });

  function inlineText(tokens: Token[]): string {
    return tokens.map((token) => token.type === "image" || token.type === "html_inline" ? "" : token.children ? inlineText(token.children) :
      token.type === "softbreak" || token.type === "hardbreak" ? "\n" : token.content).join("");
  }

  md.core.ruler.push("heading_ids", (state) => {
    const slugger = new GithubSlugger();
    const footnoteLabelIds = new Set<string>();
    state.tokens.forEach((tok, i) => {
      if (tok.type !== "heading_open") return;
      const inline = state.tokens[i + 1];
      const slug = slugger.slug(inline?.children ? inlineText(inline.children) : inline?.content ?? "");
      const id = FRAGMENT_PREFIX + slug;
      tok.attrSet("id", id);
      if (id.startsWith(FOOTNOTE_LABEL_ID)) footnoteLabelIds.add(id);
    });
    let label = FOOTNOTE_LABEL_ID;
    for (let suffix = 1; footnoteLabelIds.has(label); suffix++) label = `${FOOTNOTE_LABEL_ID}-${suffix}`;
    state.env.footnoteLabelId = label;
  });

  md.core.ruler.push("urls", (state) => {
    const env = state.env as RenderEnv;
    const context = env.urls;
    let rootReady = false;
    const rootContext = () => {
      if (!rootReady) Object.assign(context, services.urls?.(env.baseDir, true));
      rootReady = true;
    };
    const visit = (tokens: Token[]) => {
      for (const tok of tokens) {
        if (tok.type === "html_block" || tok.type === "html_inline" || tok.type === "mdx_preview") rootContext();
        const attr = tok.type === "image" ? "src" : tok.type === "link_open" ? "href" : null;
        if (attr) {
          const original = String(tok.attrGet(attr) ?? "");
          if (/^\/(?!\/)/.test(original)) rootContext();
          const resolved = resolveAuthorUrl(original, attr === "src" ? "resource" : "anchor", context);
          if (resolved !== null) tok.attrSet(attr, resolved);
          else {
            tok.attrs = tok.attrs?.filter(([name]) => name !== attr) ?? null;
            if (attr === "href") tok.attrSet("title", BLOCKED_LINK_TITLE);
          }
        }
        if (tok.children) visit(tok.children);
      }
    };
    visit(state.tokens);
  });

  type RenderEnv = { urls: UrlContext; baseDir?: string; footnoteLabelId?: string; mdxNodes?: Map<string, RenderNode> } & Record<PropertyKey, unknown>;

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
  const MAX_RETAINED_DOCUMENTS = 16;
  const ENTRY_BYTES = 256;
  const work = { documentsParsed: 0, blocksRendered: 0, fingerprintsHashed: 0 };

  function retainDocument(document: string, next: Map<string, CacheEntry> | undefined): void {
    const previous = retainedDocuments.get(document);
    retainedDocuments.delete(document);
    if (next) {
      for (const [key, entry] of next) {
        const held = retainedBlocks.get(key);
        if (held) { held.documents++; continue; }
        blockCache.delete(key);
        retainedBlocks.set(key, { entry, documents: 1 });
        cacheBudget.retain(entry.bytes + ENTRY_BYTES);
      }
      retainedDocuments.set(document, next);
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

  async function* renderBlockBatches(src: string, filePath: string | null, highlighted = true, isMdx = /\.mdx$/i.test(filePath ?? ""), deferred?: DeferredHighlight): AsyncGenerator<RenderedBlocks> {
    highlighting = highlighted;
    const { body, raw } = splitFrontmatter(src.replace(/^\uFEFF/, ""));
    services.mark?.("mdx-parse-start");
    const ranges = isMdx ? await cachedMdxRanges(src) : undefined;
    services.mark?.("mdx-parse-end");
    const mdx: MdxResult | undefined = ranges ? { ranges: [...ranges], error: ranges.error } : undefined;
    const baseDir = directory(filePath);
    const env: RenderEnv = { baseDir, urls: services.urls?.(baseDir, false) ?? {} };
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
    services.mark?.("parse-start");
    work.documentsParsed++;
    const tokens = md.parse(text, env);
    services.mark?.("parse-end");
    services.mark?.("highlight-prepare-start");
    await prepareMath(tokens);
    if (highlighted) await services.prepareHighlighting?.(tokens);
    services.mark?.("highlight-prepare-end");

    // Balance nesting rather than source maps so generated footnote sections stay intact.
    const groups: Token[][] = [];
    let depth = 0;
    for (const token of tokens) {
      if (depth === 0) groups.push([]);
      groups[groups.length - 1]!.push(token);
      depth += token.nesting;
    }

    const balancedGroups = groupRawWrappers(groups);
    const lineCount = 1 + (body.match(/\r\n|[\r\n]/g)?.length ?? 0);
    const offset = src.replace(/^\uFEFF/, "").slice(0, src.replace(/^\uFEFF/, "").length - body.length).match(/\r\n|[\r\n]/g)?.length ?? 0;
    highlighting = highlighted;
    services.mark?.("html-serialize-start");
    let blocks: RenderedBlock[] = [];
    let batchBytes = 0;
    const title = await documentTitle(src, filePath, tokens);
    const result = (): RenderedBlocks => ({ ...(mdx ? { mdx } : {}), title, blocks });
    const seenKeys = new Map<string, number>();
    const next = new Map<string, CacheEntry>();
    // Parsing is over, so the URL context no longer changes during this render.
    const urlsJson = JSON.stringify(env.urls);
    if (raw !== undefined) {
      const html = await renderFrontmatter(raw);
      blocks.push({ key: "fm" + hash(raw), fingerprint: hash(html + urlsJson), html, urls: env.urls, sourceRange: [0, offset] });
    }
    for (const group of balancedGroups) {
      const footnoteLabel = env.footnoteLabelId !== FOOTNOTE_LABEL_ID && group.some(token =>
        token.type === "footnote_block_open" || token.children?.some(child => child.type === "footnote_ref"))
        ? env.footnoteLabelId ?? "" : "";
      const author = hasAuthor(group);
      const key = hash(JSON.stringify(tokenState(group)) + (author ? urlsJson : "") + footnoteLabel);
      const hasFence = group.some(token => token.type === "fence");
      const cacheKey = hasFence ? `${highlighted ? "highlight" : "plain"}:${key}` : key;
      const entry = renderEntry(group, env, urlsJson, cacheKey, author, highlighted, next);
      const seen = seenKeys.get(key) ?? 0;
      seenKeys.set(key, seen + 1);
      let firstLine = Infinity;
      let lastLine = -Infinity;
      for (const token of group) {
        if (!token.map) continue;
        if (token.map[0] < firstLine) firstLine = token.map[0];
        if (token.map[1] > lastLine) lastLine = token.map[1];
      }
      const sourceRange: [number, number] = firstLine !== Infinity ? [offset + sourceLine(firstLine), offset + sourceLine(lastLine)] : [offset + lineCount - 1, offset + lineCount - 1];
      const block = { key: seen ? `${key}~${seen}` : key, fingerprint: entry.fingerprint, ...entry.rendered, urls: env.urls, sourceRange,
        ...(group.some(token => token.type === "list_item_open") ? { itemRanges: group.flatMap(token => token.type === "list_item_open" && token.map ? [[offset + sourceLine(token.map[0]), offset + sourceLine(token.map[1])] satisfies [number, number]] : []) } : {}),
      };
      blocks.push(block);
      if (deferred && hasFence) {
        const fences = group.filter(highlightLanguage);
        if (fences.length) deferred.jobs.push({ fences, render() {
          const enriched = renderEntry(group, env, urlsJson, `highlight:${key}`, author, true);
          return enriched.fingerprint === block.fingerprint ? undefined
            : { ...block, ...enriched.rendered, urls: env.urls, fingerprint: enriched.fingerprint };
        } });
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
    retainDocument(filePath ?? "", next);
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

  function releaseDocument(filePath: string | null): void {
    retainDocument(filePath ?? "", undefined);
    if (last?.filePath === filePath) last = undefined;
  }

  // Mode switches, exports and copies render the text that was just rendered. The last result
  // is returned as it is when the source, the mode and the URL context are all the same.
  let last: { src: string; filePath: string | null; highlighted: boolean; isMdx: boolean; urls: string; result: RenderedBlocks } | undefined;
  const urlState = (filePath: string | null) => {
    const baseDir = directory(filePath);
    return JSON.stringify([services.urls?.(baseDir, false) ?? {}, services.urls?.(baseDir, true) ?? {}]);
  };

  async function renderBlocks(src: string, filePath: string | null, highlighted = true, isMdx = /\.mdx$/i.test(filePath ?? "")): Promise<RenderedBlocks> {
    const urls = urlState(filePath);
    if (last && last.src === src && last.filePath === filePath && last.highlighted === highlighted && last.isMdx === isMdx && last.urls === urls) {
      return { ...last.result, blocks: last.result.blocks.slice() };
    }
    let result: RenderedBlocks = { title: "Untitled", blocks: [] };
    const blocks: RenderedBlock[] = [];
    for await (const batch of renderBlockBatches(src, filePath, highlighted, isMdx)) {
      result = batch;
      for (const block of batch.blocks) blocks.push(block);
    }
    result = { ...result, blocks };
    // A render that straddled a context change cannot be reused for the new context.
    if (urls === urlState(filePath)) last = { src, filePath, highlighted, isMdx, urls, result };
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
    return tokens.some((t) => t.type === "html_block" || t.type === "html_inline" || t.type === "mdx_preview" || (t.children && hasAuthor(t.children)));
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
  return { renderBlocks, renderBlockBatches, renderStream, renderMarkdown, renderFragment, releaseDocument, work };

}
