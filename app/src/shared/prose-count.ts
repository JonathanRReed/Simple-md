import { ByteCache, CacheBudget } from "./byte-cache.js";
import { parseFragment, type DefaultTreeAdapterMap } from "parse5";
import { parser, GFM } from "@lezer/markdown";
import { TreeFragment } from "@lezer/common";
import type { SourceSelection } from "../renderer/source-edit.js";
import type { MdxRanges } from "./mdx-ranges.js";
import { frontmatterBounds } from "./frontmatter-fence.js";

export type { ProseCount, ProseCounts } from "./prose-count-result.js";
import type { ProseCount, ProseCounts } from "./prose-count-result.js";
const markdown = parser.configure(GFM);
// The MDX parser is several megabytes of code. Plain Markdown never loads it.
let mdxTools: { findMdxRanges: typeof import("./mdx-ranges.js").findMdxRanges; jsxContentBounds: typeof import("./mdx-preview.js").jsxContentBounds } | undefined;
/** Call before counting an MDX document. */
export async function loadProseMdx(): Promise<void> {
  if (mdxTools) return;
  const [{ findMdxRanges }, { jsxContentBounds }] = await Promise.all([import("./mdx-ranges.js"), import("./mdx-preview.js")]);
  mdxTools = { findMdxRanges, jsxContentBounds };
}

const EXCLUDED_NAMES = new Set([
  "FencedCode", "CodeBlock", "HTMLTag", "LinkMark", "URL", "LinkTitle", "LinkLabel",
  "EmphasisMark", "CodeMark", "HeaderMark", "QuoteMark", "ListMark", "TaskMarker",
  "TableDelimiter", "TableMark", "HorizontalRule", "LinkReference", "Escape",
]);
const htmlBlockTags = new Set(["p", "div", "section", "li", "br", "tr", "h1", "h2", "h3", "h4", "h5", "h6"]);

// 0 = descend, 1 = exclude, 2 = exclude + " ", 3 = escape (1 byte), 4 = HTMLBlock, 5 = Entity.
const nodeActions = new Uint8Array(markdown.nodeSet.types.length);
for (const type of markdown.nodeSet.types) {
  if (type.name === "HTMLBlock") nodeActions[type.id] = 4;
  else if (type.name === "Entity") nodeActions[type.id] = 5;
  else if (type.name === "Escape") nodeActions[type.id] = 3;
  else if (type.name === "FencedCode" || type.name === "CodeBlock") nodeActions[type.id] = 2;
  else if (EXCLUDED_NAMES.has(type.name)) nodeActions[type.id] = 1;
}

const COMMON_ENTITIES: Record<string, string> = {
  "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&apos;": "'", "&nbsp;": "\u00a0",
};
const unicodeWordChar = /^[\p{L}\p{N}]$/u;
// Cache BMP non-ASCII word-char checks (0 = unknown, 1 = false, 2 = true).
const bmpWordCache = new Uint8Array(0x10000);

function isUnicodeWordChar(cp: number, text: string, index: number, isPair: boolean): boolean {
  if (!isPair) {
    const cached = bmpWordCache[cp]!;
    if (cached !== 0) return cached === 2;
    const hit = unicodeWordChar.test(text.charAt(index));
    bmpWordCache[cp] = hit ? 2 : 1;
    return hit;
  }
  return unicodeWordChar.test(text.slice(index, index + 2));
}

function isNonAsciiSpace(c: number): boolean {
  return c === 0x00A0 || c === 0xFEFF || c === 0x1680 ||
    (c >= 0x2000 && c <= 0x200A) || c === 0x2028 || c === 0x2029 ||
    c === 0x202F || c === 0x205F || c === 0x3000;
}

type StreamState = {
  words: number;
  characters: number;
  // 0 = outside word, 1 = inside word, 2 = inside word after apostrophe
  wordState: number;
  seenNonSpace: boolean;
  pendingSpace: boolean;
};

function scanChunk(text: string, start: number, end: number, st: StreamState): void {
  let words = st.words;
  let characters = st.characters;
  let wordState = st.wordState;
  let seenNonSpace = st.seenNonSpace;
  let pendingSpace = st.pendingSpace;
  for (let i = start; i < end; i++) {
    const c = text.charCodeAt(i);
    if (c < 128) {
      if (c === 32 || (c >= 9 && c <= 13)) {
        if (seenNonSpace) pendingSpace = true;
        wordState = 0;
        continue;
      }
      if (pendingSpace) { characters++; pendingSpace = false; }
      seenNonSpace = true;
      characters++;
      if ((c >= 97 && c <= 122) || (c >= 65 && c <= 90) || (c >= 48 && c <= 57)) {
        if (wordState === 0) words++;
        wordState = 1;
      } else if (c === 39) {
        wordState = wordState === 1 ? 2 : 0;
      } else {
        wordState = 0;
      }
    } else if (isNonAsciiSpace(c)) {
      if (seenNonSpace) pendingSpace = true;
      wordState = 0;
    } else {
      if (pendingSpace) { characters++; pendingSpace = false; }
      seenNonSpace = true;
      if (c >= 0xD800 && c <= 0xDBFF && i + 1 < end) {
        const next = text.charCodeAt(i + 1);
        if (next >= 0xDC00 && next <= 0xDFFF) {
          characters++;
          if (isUnicodeWordChar(0, text, i, true)) {
            if (wordState === 0) words++;
            wordState = 1;
          } else {
            wordState = 0;
          }
          i++;
          continue;
        }
      }
      if (c < 0xDC00 || c > 0xDFFF) characters++;
      if (c === 0x2019) {
        wordState = wordState === 1 ? 2 : 0;
      } else if (c < 0xD800 || c > 0xDFFF) {
        if (isUnicodeWordChar(c, text, i, false)) {
          if (wordState === 0) words++;
          wordState = 1;
        } else {
          wordState = 0;
        }
      } else {
        wordState = 0;
      }
    }
  }
  st.words = words;
  st.characters = characters;
  st.wordState = wordState;
  st.seenNonSpace = seenNonSpace;
  st.pendingSpace = pendingSpace;
}

export const proseCountWork = { wordPasses: 0 };

function countProseText(text: string): ProseCount {
  proseCountWork.wordPasses++;
  const st: StreamState = { words: 0, characters: 0, wordState: 0, seenNonSpace: false, pendingSpace: false };
  scanChunk(text, 0, text.length, st);
  return { words: st.words, characters: st.characters };
}

function maskRangeText(source: string, from: number, to: number): string {
  const len = to - from;
  if (len <= 0) return "";
  const units = new Uint16Array(len);
  for (let i = from; i < to; i++) {
    const u = source.charCodeAt(i);
    if (u === 10 || u === 13) {
      units[i - from] = u;
    } else if (i === 0 && u === 0xFEFF) {
      units[0] = 32;
    } else if (i === from || source.charCodeAt(i - 1) === 10 || source.charCodeAt(i - 1) === 13) {
      units[i - from] = 120;
    } else {
      units[i - from] = 32;
    }
  }
  return new TextDecoder("utf-16le").decode(units);
}

function maskSource(source: string, preRanges: { from: number; to: number }[]): string {
  if (!preRanges.length) return source;
  // Fast non-overlapping path avoids copying untouched regions of large documents.
  let ordered = true;
  let prevEnd = 0;
  for (let i = 0; i < preRanges.length; i++) {
    const r = preRanges[i]!;
    if (r.from < prevEnd) { ordered = false; break; }
    prevEnd = r.to;
  }
  if (ordered) {
    let out = "";
    let cursor = 0;
    for (let i = 0; i < preRanges.length; i++) {
      const r = preRanges[i]!;
      if (r.from > cursor) out += source.slice(cursor, r.from);
      out += maskRangeText(source, r.from, r.to);
      cursor = r.to;
    }
    if (cursor < source.length) out += source.slice(cursor);
    return out;
  }
  // Overlapping ranges (e.g. MDX error overlapping earlier ranges): mask only [minFrom, maxTo).
  let minFrom = source.length;
  let maxTo = 0;
  for (let i = 0; i < preRanges.length; i++) {
    if (preRanges[i]!.from < minFrom) minFrom = preRanges[i]!.from;
    if (preRanges[i]!.to > maxTo) maxTo = preRanges[i]!.to;
  }
  const len = maxTo - minFrom;
  const units = new Uint16Array(len);
  for (let i = 0; i < len; i++) units[i] = source.charCodeAt(minFrom + i);
  const newline = (unit: number) => unit === 10 || unit === 13;
  for (let k = 0; k < preRanges.length; k++) {
    const range = preRanges[k]!;
    for (let i = range.from; i < range.to; i++) {
      const idx = i - minFrom;
      if (newline(units[idx]!)) continue;
      units[idx] = i === 0 && source.charCodeAt(0) === 0xFEFF ? 32 : i === range.from || newline(source.charCodeAt(i - 1)) ? 120 : 32;
    }
  }
  const maskedMid = new TextDecoder("utf-16le").decode(units);
  return (minFrom > 0 ? source.slice(0, minFrom) : "") + maskedMid + (maxTo < source.length ? source.slice(maxTo) : "");
}

function diffSpan(prev: string, next: string): { fromA: number; toA: number; fromB: number; toB: number } {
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
  return { fromA: prefix, toA: prevLen - suffix, fromB: prefix, toB: nextLen - suffix };
}

type IncrementalState = { masked: string; fragments: readonly TreeFragment[] };

function prepareProseCountInternal(source: string, mdx = false, cachedMdxRanges?: MdxRanges, prev?: IncrementalState) {
  const preRanges: { from: number; to: number }[] = [];
  const hasBom = source.charCodeAt(0) === 0xFEFF;
  if (hasBom) preRanges.push({ from: 0, to: 1 });
  const frontmatter = frontmatterBounds(source);
  if (frontmatter) preRanges.push({ from: hasBom ? 1 : 0, to: frontmatter.end });
  if (mdx && !mdxTools) throw new Error("Call loadProseMdx() before counting an MDX document.");
  const mdxRanges = mdx ? (cachedMdxRanges ?? mdxTools!.findMdxRanges(source)) : undefined;
  if (mdxRanges?.error) preRanges.push({ from: mdxRanges.error.start, to: mdxRanges.error.end });
  if (mdxRanges) for (const range of mdxRanges) {
    if ((range.kind === "jsx-flow" || range.kind === "jsx-text") && range.name !== "script" && range.name !== "style") {
      const { end, innerEnd } = mdxTools!.jsxContentBounds(source, range);
      preRanges.push({ from: range.start, to: end }, { from: innerEnd, to: range.end });
    } else preRanges.push({ from: range.start, to: range.end });
  }

  // Mask imports/JSX before Markdown parsing so JSX children remain Markdown prose.
  const masked = maskSource(source, preRanges);

  let tree;
  if (prev && prev.masked === masked) {
    tree = markdown.parse(masked, prev.fragments);
  } else if (prev) {
    const change = diffSpan(prev.masked, masked);
    const updated = TreeFragment.applyChanges(prev.fragments, [change]);
    tree = markdown.parse(masked, updated);
  } else {
    tree = markdown.parse(masked);
  }
  const fragments = TreeFragment.addTree(tree);

  const rawFroms: number[] = [];
  const rawTos: number[] = [];
  const rawInserts: (string | undefined)[] = [];
  let sorted = true;
  let lastFrom = -1;
  const pushRange = (from: number, to: number, insert?: string) => {
    if (from < lastFrom) sorted = false;
    lastFrom = from;
    rawFroms.push(from);
    rawTos.push(to);
    rawInserts.push(insert);
  };
  for (let i = 0; i < preRanges.length; i++) pushRange(preRanges[i]!.from, preRanges[i]!.to);

  tree.iterate({ enter(node) {
    const action = nodeActions[node.type.id];
    if (action === 0) return;
    if (action === 1) {
      pushRange(node.from, node.to);
      return false;
    }
    if (action === 2) {
      pushRange(node.from, node.to, " ");
      return false;
    }
    if (action === 3) {
      // Escapes have one syntax byte; their escaped character is prose.
      pushRange(node.from, node.from + 1);
      return false;
    }
    if (action === 4) {
      const fragment = parseFragment(masked.slice(node.from, node.to), { sourceCodeLocationInfo: true });
      const visit = (child: DefaultTreeAdapterMap["node"]) => {
        const location = child.sourceCodeLocation;
        if ("tagName" in child && location) {
          if (child.tagName === "script" || child.tagName === "style") {
            pushRange(node.from + location.startOffset, node.from + location.endOffset, " ");
            return;
          }
          const ins = htmlBlockTags.has(child.tagName) ? " " : undefined;
          if ("startTag" in location && location.startTag) pushRange(node.from + location.startTag.startOffset, node.from + location.startTag.endOffset, ins);
          if ("endTag" in location && location.endTag) pushRange(node.from + location.endTag.startOffset, node.from + location.endTag.endOffset, ins);
        } else if (child.nodeName === "#comment" && location) {
          pushRange(node.from + location.startOffset, node.from + location.endOffset);
        }
        if ("childNodes" in child) child.childNodes.forEach(visit);
      };
      fragment.childNodes.forEach(visit);
      return false;
    }
    if (action === 5) {
      const raw = masked.slice(node.from, node.to);
      const fast = COMMON_ENTITIES[raw];
      if (fast !== undefined) {
        pushRange(node.from, node.to, fast);
      } else {
        const entity = parseFragment(raw).childNodes[0];
        pushRange(node.from, node.to, entity && "value" in entity ? entity.value : undefined);
      }
      return false;
    }
  } });

  const n = rawFroms.length;
  const froms = new Int32Array(n);
  const tos = new Int32Array(n);
  const maxTos = new Int32Array(n);
  let inserts: Map<number, string> | undefined;

  if (sorted) {
    let runningMax = 0;
    for (let i = 0; i < n; i++) {
      const f = rawFroms[i]!;
      const t = rawTos[i]!;
      froms[i] = f;
      tos[i] = t;
      if (t > runningMax) runningMax = t;
      maxTos[i] = runningMax;
      const ins = rawInserts[i];
      if (ins) (inserts ??= new Map()).set(i, ins);
    }
  } else {
    const order = new Int32Array(n);
    for (let i = 0; i < n; i++) order[i] = i;
    order.sort((a, b) => rawFroms[a]! - rawFroms[b]!);
    let runningMax = 0;
    for (let i = 0; i < n; i++) {
      const idx = order[i]!;
      const f = rawFroms[idx]!;
      const t = rawTos[idx]!;
      froms[i] = f;
      tos[i] = t;
      if (t > runningMax) runningMax = t;
      maxTos[i] = runningMax;
      const ins = rawInserts[idx];
      if (ins) (inserts ??= new Map()).set(i, ins);
    }
  }

  function count(from: number, to: number): ProseCount {
    proseCountWork.wordPasses++;
    const st: StreamState = { words: 0, characters: 0, wordState: 0, seenNonSpace: false, pendingSpace: false };
    let lo = 0;
    let hi = n;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (maxTos[mid]! <= from) lo = mid + 1;
      else hi = mid;
    }
    let cursor = from;
    for (let i = lo; i < n; i++) {
      const rf = froms[i]!;
      if (rf >= to) break;
      const rt = tos[i]!;
      if (rt <= cursor) continue;
      if (rf > cursor) scanChunk(source, cursor, rf < to ? rf : to, st);
      if (inserts && rf >= from) {
        const ins = inserts.get(i);
        if (ins) scanChunk(ins, 0, ins.length, st);
      }
      if (rt > cursor) cursor = rt;
    }
    if (cursor < to) scanChunk(source, cursor, to, st);
    return { words: st.words, characters: st.characters };
  }

  const document = count(0, source.length);
  const countSelection = (selection?: SourceSelection, selectedText?: string): ProseCounts => ({
    document,
    ...(selectedText ? { selection: countProseText(selectedText) } : selection && selection.from !== selection.to ? { selection: count(selection.from, selection.to) } : {}),
    minutes: Math.max(1, Math.ceil(document.words / 230)),
  });
  const bytes = source.length * 2 + n * 16;
  return {
    count: Object.assign(countSelection, { bytes }),
    incremental: { masked, fragments } satisfies IncrementalState,
  };
}

/** Parser ranges remove non-prose; counting runs only in the counter worker. */
export function prepareProseCount(source: string, mdx = false, cachedMdxRanges?: MdxRanges) {
  return prepareProseCountInternal(source, mdx, cachedMdxRanges).count;
}

export function countProse(source: string, selection?: SourceSelection, mdx = false, selectedText?: string): ProseCounts {
  return prepareProseCount(source, mdx)(selection, selectedText);
}

/** One revision per document, within the existing shared byte budget. */
export function createProseCountCache(budget = new CacheBudget()) {
  const documents = new ByteCache<{ revision: number; mdx: boolean; count: ReturnType<typeof prepareProseCount>; incremental: IncrementalState }>(budget);
  return (id: number, revision: number, source: string, selection?: SourceSelection, mdx = false, selectedText?: string, cachedMdxRanges?: MdxRanges) => {
    let cached = documents.get(String(id));
    if (!cached || cached.revision !== revision || cached.mdx !== mdx) {
      const prev = cached && cached.mdx === mdx ? cached.incremental : undefined;
      const prepared = prepareProseCountInternal(source, mdx, cachedMdxRanges, prev);
      cached = { revision, mdx, count: prepared.count, incremental: prepared.incremental };
      documents.set(String(id), cached, prepared.count.bytes);
    }
    return cached.count(selection, selectedText);
  };
}
