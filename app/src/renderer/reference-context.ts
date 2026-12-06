import type { ChangeDesc, EditorState } from "@codemirror/state";
import type { Tree } from "@lezer/common";
import { getMdxRanges } from "./mdx-syntax.js";

const IMAGE_HTML = ["img", "picture", "figure", "figcaption", "a", "div", "p"];
/**
 * `to` is the end of an image-bearing element that starts at `from`, or null. `reach` is how far the answer
 * depends on the source: text after it cannot change the answer. It is Infinity when the scan ran to the end
 * of the source, or passed over something that looks like a tag it could not match (an unclosed quote can
 * turn into a tag once later text closes it).
 */
function imageHtmlEnd(source: string, from: number): { to: number | null; reach: number } {
  const tags = /<!--[\s\S]*?(?:-->|$)|<\/?([a-z][a-z0-9:-]*)\b(?:[^"'<>]|"[^"]*"|'[^']*')*>/g;
  const tagStart = /<(?:!--|\/?[a-z])/g;
  tags.lastIndex = from;
  const first = tags.exec(source);
  if (!first || first.index !== from) return { to: null, reach: /<(?:!--|\/?[a-z])/y.test(source.slice(from, from + 5)) ? Infinity : from };
  if (!IMAGE_HTML.includes(first[1] ?? "")) return { to: null, reach: from };
  if (first[1] === "img") return { to: tags.lastIndex, reach: from };
  const stack = [first[1]];
  let image = false, local = true, at = tags.lastIndex;
  for (let tag = tags.exec(source); tag; tag = tags.exec(source)) {
    if (local) { tagStart.lastIndex = at; const skipped = tagStart.exec(source); if (skipped && skipped.index < tag.index) local = false; }
    at = tags.lastIndex;
    const name = tag[1];
    if (!name) continue;
    if (name === "img") image = true;
    if (tag[0].startsWith("</")) {
      if (stack.at(-1) !== name) return { to: null, reach: local ? at : Infinity };
      stack.pop();
      if (!stack.length) return { to: first[1] !== "a" || image ? at : null, reach: local ? at : Infinity };
    } else if (!["img", "source", "br", "hr", "wbr"].includes(name) && !tag[0].endsWith("/>")) stack.push(name);
  }
  return { to: null, reach: Infinity };
}


interface Region { from: number; to: number }
interface Reference extends Region { label: string; source: string }
interface Hazard { from: number; reach: number }
interface Findings { codeHtml: Region[]; images: Region[]; references: Reference[]; hazards: Hazard[]; openCode: number | undefined }
interface Context extends Omit<Findings, "openCode"> {
  doc: EditorState["doc"]; mdx: ReturnType<typeof getMdxRanges> | null; frontmatter: number;
  text: string; definitions: Map<string, string>;
}
const contexts = new WeakMap<Tree, Context>();
const frontmatterLength = (state: EditorState) => /^---[ \t]*\n[\s\S]*?\n---[ \t]*(?:\n|$)/.exec(state.doc.sliceString(0, 4000))?.[0].length ?? 0;

/**
 * One scan in document order over the top-level blocks that start in [from, to). The whole document is
 * 0 to its length. Nothing before `from` may still be open: no code element and no image element.
 */
function scan(state: EditorState, tree: Tree, ranges: ReturnType<typeof getMdxRanges>, frontmatter: number, from: number, to: number): Findings {
  const images: Region[] = [], codeHtml: Region[] = [], references: Reference[] = [], hazards: Hazard[] = [];
  const whole = from === 0 && to === state.doc.length;
  let sourceText: string | undefined;
  let codeStart: number | undefined;
  // A whole-document scan passes no range, so the work tests can tell it from a windowed one.
  tree.iterate({ ...(whole ? {} : { from, to }), enter(node) {
    if (!whole && (node.from < from || node.from >= to) && node.name !== "Document") return false;
    if (["FencedCode", "CodeBlock", "InlineCode", "CommentBlock"].includes(node.name)) return false;
    if (node.name === "HTMLTag") {
      const tag = state.sliceDoc(node.from, node.to);
      if (/^<(?:code|pre)\b/i.test(tag) && codeStart === undefined) codeStart = node.from;
      else if (/^<\/(?:code|pre)\s*>/i.test(tag) && codeStart !== undefined) { codeHtml.push({ from: codeStart, to: node.to }); codeStart = undefined; }
    }
    if (node.name === "HTMLTag" || node.name === "HTMLBlock") {
      if ((images.at(-1)?.to ?? -1) <= node.from) {
        sourceText ??= state.doc.toString();
        let at = node.from;
        while (at < node.to) {
          const found = imageHtmlEnd(sourceText, at);
          if (found.reach > node.to) hazards.push({ from: at, reach: found.reach });
          if (found.to === null) break;
          images.push({ from: at, to: found.to }); at = found.to;
          while (at < node.to && /\s/.test(sourceText[at]!)) at++;
        }
      }
      return false;
    }
    if (node.name !== "LinkReference") return;
    if (node.from >= frontmatter && !ranges.some(range => range.start < node.to && range.end > node.from)) {
      const first = state.doc.lineAt(node.from);
      const prefix = first.text.slice(0, node.from - first.from);
      const quotes = prefix.match(/>/g)?.length ?? 0;
      const indent = prefix.replace(/>[ \t]?/g, "").length;
      const source = state.sliceDoc(node.from, node.to).split("\n").map((line, i) => {
        if (!i) return line;
        for (let depth = 0; depth < quotes; depth++) line = line.replace(/^[ \t]*>[ \t]?/, "");
        return line.replace(new RegExp(`^[ \\t]{0,${indent}}`), "");
      }).join("\n");
      const label = /^\[((?:\\.|[^\]])+)\]:/.exec(source)?.[1];
      if (label) references.push({ from: node.from, to: node.to, label: normalizeLabel(label), source });
    }
    return false;
  } });
  return { images, codeHtml, references, hazards, openCode: codeStart };
}

function makeContext(state: EditorState, mdx: Context["mdx"], frontmatter: number, found: Omit<Findings, "openCode">, reuse?: Context): Context {
  let definitions = reuse?.definitions, text = reuse?.text;
  if (!definitions || text === undefined) {
    definitions = new Map<string, string>();
    for (const reference of found.references) if (!definitions.has(reference.label)) definitions.set(reference.label, reference.source);
    text = [...definitions.values()].join("\n\n");
  }
  return { doc: state.doc, mdx, frontmatter, text, definitions, images: found.images, codeHtml: found.codeHtml, references: found.references, hazards: found.hazards };
}

/** The reference scan with no cache and no reuse. Tests compare the incremental result with this. */
export function scanLiveContext(state: EditorState, tree: Tree): Context {
  const ranges = getMdxRanges(state), frontmatter = frontmatterLength(state);
  const found = scan(state, tree, ranges, frontmatter, 0, state.doc.length);
  if (found.openCode !== undefined) found.codeHtml.push({ from: found.openCode, to: state.doc.length });
  return makeContext(state, ranges.length ? ranges : null, frontmatter, found);
}

/** Reuse Markdown's definition boundaries, including multiline destinations/titles. */
export function liveContext(state: EditorState, tree: Tree) {
  const ranges = getMdxRanges(state);
  const mdx = ranges.length ? ranges : null;
  const cached = contexts.get(tree);
  if (cached?.doc === state.doc && cached.mdx === mdx) return cached;
  const next = scanLiveContext(state, tree);
  contexts.set(tree, next);
  return next;
}

/**
 * Carry the previous context across one edit, rescanning only the blocks the edit can have changed.
 *
 * Markdown blocks parse left to right, and a top-level block parses the same way wherever the same text
 * follows. So every block that starts before the first changed line keeps its findings, and so does
 * everything from the first block after the last changed line that starts where a block started before.
 * Anything that reaches across either edge (an open code element, an image element that spans blocks, an
 * unbalanced tag) gives up, and the next liveContext() call scans the whole document as before.
 */
export function advanceLiveContext(before: EditorState, oldTree: Tree, state: EditorState, tree: Tree, changes: ChangeDesc): void {
  if (changes.empty || contexts.get(tree)?.doc === state.doc) return;
  const old = contexts.get(oldTree), oldRanges = getMdxRanges(before);
  if (!old || old.doc !== before.doc || old.mdx !== (oldRanges.length ? oldRanges : null)) return;
  const ranges = getMdxRanges(state), frontmatter = frontmatterLength(state);
  if (changes.mapPos(old.frontmatter, 1) !== frontmatter && (old.frontmatter || frontmatter)) return;
  let fromA = Infinity, toA = 0, toB = 0;
  changes.iterChangedRanges((a, b, _c, d) => { fromA = Math.min(fromA, a); toA = Math.max(toA, b); toB = Math.max(toB, d); });
  const delta = state.doc.length - before.doc.length;
  // Left edge: the last block that starts on a line before the first changed line.
  const left = oldTree.topNode.childBefore(before.doc.lineAt(fromA).from)?.from ?? 0;
  // Right edge: the first block after the last changed line that is also a block start in the old tree.
  const lastLine = state.doc.lineAt(toB).to, oldTop = oldTree.topNode;
  let right = state.doc.length;
  for (let block = tree.topNode.childAfter(lastLine); block; block = block.nextSibling) {
    if (block.from <= lastLine) continue;
    if (oldTop.childAfter(block.from - delta)?.from === block.from - delta) { right = block.from; break; }
  }
  const oldRight = right === state.doc.length ? before.doc.length : right - delta;
  const crosses = (edge: number) => (region: Region) => region.from < edge && region.to > edge;
  if (old.images.some(crosses(left)) || old.codeHtml.some(crosses(left)) || old.images.some(crosses(oldRight)) || old.codeHtml.some(crosses(oldRight))) return;
  if (old.hazards.some(hazard => hazard.from < left && hazard.reach > left)) return;
  const found = scan(state, tree, ranges, frontmatter, left, right);
  if (found.openCode !== undefined && right < state.doc.length || found.images.some(region => region.to > right)) return;
  if (found.openCode !== undefined) found.codeHtml.push({ from: found.openCode, to: state.doc.length });
  const shift = <T extends Region>(item: T): T => ({ ...item, from: item.from + delta, to: item.to + delta });
  const merge = <T extends Region>(previous: T[], next: T[]): T[] => {
    if (!previous.length) return next;
    const kept = previous.filter(item => item.to <= left && item.from < left);
    for (const item of next) kept.push(item);
    for (const item of previous) if (item.from >= oldRight) kept.push(delta ? shift(item) : item);
    return kept;
  };
  const references = merge(old.references, found.references);
  const sameReferences = !found.references.length && !old.references.some(item => item.from >= left && item.from < oldRight);
  const hazards = [...old.hazards.filter(item => item.from < left), ...found.hazards, ...old.hazards.filter(item => item.from >= oldRight).map(item => ({ from: item.from + delta, reach: item.reach + delta }))];
  contexts.set(tree, makeContext(state, ranges.length ? ranges : null, frontmatter, { images: merge(old.images, found.images), codeHtml: merge(old.codeHtml, found.codeHtml), references, hazards }, sameReferences ? old : undefined));
}
const normalizeLabel = (label: string) => label.trim().replace(/\s+/g, " ").toLowerCase().toUpperCase();

/** A widget carries only the definitions named by its source, including shortcut references. */
export function referenceContext(state: EditorState, tree: Tree, source?: string): string {
  const context = liveContext(state, tree);
  if (source === undefined) return context.text;
  const labels = new Set<string>();
  const prose = source.replace(/(?<!`)(`+)(?!`)[\s\S]*?(?<!`)\1(?!`)/g, "");
  for (const match of prose.matchAll(/!?\[((?:\\.|[^\]\\])*)\](?:[ \t]*(?:\n[ \t]*)?\[((?:\\.|[^\]\\])*)\])?/g)) {
    let slashes = 0;
    for (let at = match.index - 1; prose[at] === "\\"; at--) slashes++;
    if (slashes % 2 || match[2] === undefined && prose[match.index + match[0].length] === "(") continue;
    labels.add(normalizeLabel(match[2] || match[1]!));
  }
  return [...context.definitions].filter(([label]) => labels.has(label)).map(([, definition]) => definition).join("\n\n");
}

/** The destination a reference link label resolves to, or null when the document does not define it. */
export function referenceDestination(state: EditorState, tree: Tree, label: string): string | null {
  const source = liveContext(state, tree).definitions.get(normalizeLabel(label));
  if (source === undefined) return null;
  const match = /^\[(?:\\.|[^\]])+\]:\s*(?:<([^>\n]*)>|(\S+))/.exec(source);
  return match ? match[1] ?? match[2] ?? null : null;
}
