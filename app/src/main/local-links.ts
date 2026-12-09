import { stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import type { Token } from "markdown-it";
import GithubSlugger from "github-slugger";
import { parseFragment, type DefaultTreeAdapterMap as Tree } from "parse5";
import { splitFrontmatter } from "../shared/document-title.js";
import { MAX_LINK_CHECK_CHARS, MAX_LINK_CHECK_TARGETS, MAX_LINK_CHECK_URL, type LinkCheckResult } from "../shared/link-check-result.js";
import { addHeadingIds, createMarkdownParser, headingId, markdownHeadingText } from "../shared/markdown-parser.js";
import { mapMdxPreview, type MdxPreview } from "../shared/mdx-preview.js";
import { serializeRenderNode } from "../shared/render-tree.js";
import { authorTags, claimFragmentId, prefixFragment } from "../shared/sanitizer-policy.js";
import { parseSrcset, resolveAuthorUrl, resolveFragment, type UrlKind } from "../shared/url-resolver.js";
import { astroProjectRoot, astroRouteFile, containedLocalFile, documentAuthorizationContext } from "./document-urls.js";
import { decodeDocument, isMarkdown, readRegularFile } from "./files.js";

const MAX_FRAGMENT_FILES = 16;
const WORK_BUDGET_MS = 1500;
const staticTags = new Set(authorTags);
const local = (value: string) => !!value && !/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(value);
const mdxMarker = /@SIMPLEMDMDXX*\d+END@/g;
const endings = /\r\n|[\r\n]/g;
const parser = createMarkdownParser();
addHeadingIds(parser);

// Markdown-it maps blocks and table rows to lines. Record positions within their inline
// tokens so a link on the second or later line of a paragraph points to its own line.
const positions = new WeakMap<Token, number>();
const tokenize = parser.inline.tokenize;
parser.inline.tokenize = function (state) {
  const push = state.push;
  state.push = function (type, tag, nesting) {
    const token = push.call(this, type, tag, nesting);
    if (type === "link_open" || type === "image" || type === "html_inline") positions.set(token, this.pos);
    return token;
  };
  try { tokenize.call(this, state); }
  finally { state.push = push; }
};

interface LocalTarget { line: number; target: string; use: UrlKind }
interface FragmentAnchor { line: number; column: number; heading?: string; id?: string; name?: string; generated?: boolean }
interface FragmentInventory { ids: Set<string>; map: Map<string, string> }

async function inventory(source: string, mdx: boolean, collectLinks: boolean) {
  const anchors: FragmentAnchor[] = [];
  const links: LocalTarget[] = [];
  let incomplete = false, incompleteAnchors = false;
  const addLink = (target: string, use: UrlKind, line: number) => {
    target = target.trim();
    if (!collectLinks || !local(target) || target === "#" || use === "resource" && target.startsWith("#")) return;
    if (target.length > MAX_LINK_CHECK_URL || links.length === MAX_LINK_CHECK_TARGETS) incomplete = true;
    else links.push({ target, use, line });
  };
  function htmlText(root: Tree["node"]): string {
    const stack = [root], text: string[] = [];
    while (stack.length) {
      const node = stack.pop()!;
      if ("value" in node) text.push(node.value);
      else if ("childNodes" in node) for (let i = node.childNodes.length - 1; i >= 0; i--) stack.push(node.childNodes[i]!);
    }
    return text.join("");
  }

  function headingText(token?: Token, nodes?: MdxPreview["nodes"]): string {
    const text = markdownHeadingText(token);
    return nodes ? text.replace(mdxMarker, marker => {
      const node = nodes.get(marker);
      return node ? htmlText(parseFragment(serializeRenderNode(node))) : marker;
    }) : text;
  }

  function scanHtml(html: string, lineAt: (line: number) => number, column = 0, generated = false): void {
    const stack: Tree["node"][] = [...parseFragment(html, { sourceCodeLocationInfo: !generated }).childNodes].reverse();
    while (stack.length) {
      const node = stack.pop()!;
      if ("tagName" in node && (generated || node.namespaceURI === "http://www.w3.org/1999/xhtml" && staticTags.has(node.tagName))) {
        const location = node.sourceCodeLocation;
        const line = lineAt((location?.startLine ?? 1) - 1);
        const heading = !generated && /^h[1-6]$/.test(node.tagName) ? htmlText(node) : undefined;
        const id = node.attrs.find(attribute => attribute.name === "id")?.value;
        const name = node.attrs.find(attribute => attribute.name === "name")?.value;
        if (heading !== undefined || id !== undefined || name !== undefined) {
          anchors.push({ line, column: (location?.startCol ?? 1) - 1 + column, heading, id, name, generated });
        }
        for (const { name, value } of node.attrs) {
          if (generated) continue;
          if (node.tagName === "a" && name === "href") addLink(value, "anchor", line);
          if (node.tagName === "img" && name === "src") addLink(value, "resource", line);
          if (node.tagName === "source" && name === "srcset") {
            for (const candidate of parseSrcset(value)) addLink(candidate.url, "resource", line);
          }
        }
      }
      if ("childNodes" in node) for (let i = node.childNodes.length - 1; i >= 0; i--) stack.push(node.childNodes[i]!);
    }
  }

  function scanMarkdown(text: string, sourceLine: (line: number) => number, inline = false, nodes?: MdxPreview["nodes"]): Token[] {
    const env = {};
    const tokens = inline ? parser.parseInline(text, env) : parser.parse(text, env);
    let line = 0;
    for (const [index, token] of tokens.entries()) {
      line = token.map?.[0] ?? line;
      if (token.type === "heading_open") {
        anchors.push({ line: sourceLine(line), column: -1, heading: headingText(tokens[index + 1], nodes) });
      } else if (token.type === "html_block") scanHtml(token.content, offset => sourceLine(line + offset));
      else if (token.type === "footnote_open" || token.type === "footnote_block_open") {
        scanHtml(parser.renderer.rules[token.type]!([token], 0, parser.options, env, parser.renderer), () => Infinity, 0, true);
      } else if (token.type === "inline") {
        const breaks = [...token.content.matchAll(/\n/g)].map(match => match.index);
        for (const child of token.children ?? []) {
          if (child.type === "footnote_ref") {
            scanHtml(parser.renderer.rules.footnote_ref!([child], 0, parser.options, env, parser.renderer), () => sourceLine(line), 0, true);
            continue;
          }
          if (!collectLinks && child.type !== "html_inline") continue;
          const at = positions.get(child) ?? 0;
          let lo = 0, hi = breaks.length;
          while (lo < hi) {
            const mid = (lo + hi) >>> 1;
            if (breaks[mid]! < at) lo = mid + 1;
            else hi = mid;
          }
          if (child.type === "html_inline") scanHtml(child.content, offset => sourceLine(line + lo + offset), at - (breaks[lo - 1] ?? -1) - 1);
          if (child.type === "link_open" || child.type === "image") {
            const image = child.type === "image";
            const target = String(child.attrGet(image ? "src" : "href") ?? "");
            if (nodes && target.match(mdxMarker)?.some(marker => nodes.has(marker))) continue;
            addLink(target, image ? "resource" : "anchor", sourceLine(line + lo));
          }
        }
      }
    }
    return tokens;
  }

  const { body } = splitFrontmatter(source.replace(/^\uFEFF/, ""));
  const offset = source.length - body.length;
  const firstLine = 1 + (source.slice(0, offset).match(endings)?.length ?? 0);
  if (mdx) {
    const { findMdxRanges } = await import("../shared/mdx-ranges.js");
    const ranges = findMdxRanges(source);
    const end = ranges.error?.start ?? source.length;
    const usable = ranges.filter(range => range.start >= offset && range.end <= end).map(range => ({
      ...range, start: range.start - offset, end: range.end - offset,
      syntax: range.syntax.map(span => ({ ...span, start: span.start - offset, end: span.end - offset })),
    }));
    const scan = (preview: MdxPreview, inline = false) =>
      scanMarkdown(preview.text, line => (preview.lineMap[line] ?? preview.endLine) + firstLine, inline, preview.nodes);
    const preview = await mapMdxPreview(body.slice(0, Math.max(0, end - offset)), usable, async (child, inline) => {
      const text = scan(child, inline).filter(token => token.type === "inline").map(token => headingText(token, child.nodes)).join("\n");
      return { kind: "app", parts: [text.replaceAll("&", "&amp;").replaceAll("<", "&lt;")] };
    }, (tag, line, child, column) => {
      // Only headings need the child text here. Its links were checked at their own source lines.
      const html = /^<h[1-6]\b/.test(tag) ? tag + serializeRenderNode(child) : tag;
      scanHtml(html, offset => firstLine + line + offset, column);
    });
    scan(preview);
    incompleteAnchors = !!ranges.error;
  } else scanMarkdown(body, line => line + firstLine);
  const slugger = new GithubSlugger();
  const fragments: FragmentInventory = { ids: new Set(), map: new Map() };
  const nextSuffix = new Map<string, number>();
  for (const anchor of anchors.sort((a, b) => a.line - b.line || a.column - b.column)) {
    const heading = anchor.heading === undefined ? undefined : headingId(slugger, anchor.heading);
    for (const source of [anchor.id ?? heading, anchor.name]) {
      if (source === undefined) continue;
      const base = anchor.generated ? source : prefixFragment(source);
      const id = claimFragmentId(base, fragments.ids, nextSuffix);
      if (!fragments.map.has(source)) fragments.map.set(source, id);
      if (!fragments.map.has(base)) fragments.map.set(base, id);
    }
  }
  return { anchors: fragments, links: links.sort((a, b) => a.line - b.line), incomplete, incompleteAnchors };
}

export async function checkLocalLinks(text: string, file: string | null, mdx: boolean, logicalPath?: string): Promise<LinkCheckResult> {
  const result: LinkCheckResult = { issues: [], incomplete: false };
  if (text.length > MAX_LINK_CHECK_CHARS) return { ...result, incomplete: true };
  const deadline = performance.now() + WORK_BUDGET_MS;
  const current = await inventory(text, mdx, true);
  result.incomplete = current.incomplete || current.incompleteAnchors;
  const context = documentAuthorizationContext(file, logicalPath);
  const checkedFiles = new Map<string, Promise<FragmentInventory | undefined>>();
  const targets = new Map<string, Promise<{ path: string; directory: boolean } | undefined>>();
  let astro: Promise<string | null> | undefined;
  for (const { target, line, use } of current.links) {
    if (performance.now() >= deadline) { result.incomplete = true; break; }
    const issue = (kind: "target" | "fragment") => result.issues.push({ target, line, kind });
    let fragment = target;
    let anchors: FragmentInventory | undefined = current.anchors;
    if (!target.startsWith("#")) {
      if (!file) { result.incomplete = true; continue; }
      const resolved = resolveAuthorUrl(target, use, context);
      if (!resolved?.startsWith("file:")) { issue("target"); continue; }
      const url = new URL(resolved);
      fragment = url.hash;
      url.hash = ""; url.search = "";
      const route = use === "anchor" && !path.extname(fileURLToPath(url));
      if (route) astro ??= astroProjectRoot(context);
      const key = `${route}\n${url.href}`;
      let lookup = targets.get(key);
      if (!lookup) {
        lookup = (async () => {
          const routed = route ? await astroRouteFile(url.href, context, await astro!) : null;
          const file = routed ?? await containedLocalFile(url.href, context);
          const info = await stat(file);
          return info.isFile() || info.isDirectory() ? { path: file, directory: info.isDirectory() } : undefined;
        })().catch(() => undefined);
        targets.set(key, lookup);
      }
      const found = await lookup;
      if (!found || use === "resource" && found.directory) {
        if (!found && target.startsWith("/") && route && await astro) result.incomplete = true;
        else issue("target");
        continue;
      }
      if (use === "resource" || !fragment || !isMarkdown(found.path)) continue;
      if (found.path !== file) {
        let inspect = checkedFiles.get(found.path);
        if (!inspect && checkedFiles.size < MAX_FRAGMENT_FILES) {
          inspect = readRegularFile(found.path, MAX_LINK_CHECK_CHARS, true).then(async bytes => {
            const decoded = decodeDocument(bytes);
            if (decoded.readOnlyReason) return;
            const parsed = await inventory(decoded.text, /\.mdx$/i.test(found.path), false);
            return parsed.incompleteAnchors ? undefined : parsed.anchors;
          }).catch(() => undefined);
          checkedFiles.set(found.path, inspect);
        }
        anchors = await inspect;
      }
    }
    if (anchors?.ids.has(resolveFragment(fragment, anchors.map).slice(1))) continue;
    if (!anchors || anchors === current.anchors && current.incompleteAnchors) result.incomplete = true;
    else issue("fragment");
  }
  return result;
}
