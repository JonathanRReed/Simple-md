import "./static-runtime.js";
import { parse, parseFragment, serialize, defaultTreeAdapter as tree, html as htmlNames,
  type DefaultTreeAdapterTypes as P } from "parse5";
import GithubSlugger from "github-slugger";
import { authorPolicy, globalAttrs, perTag, prefixFragment } from "./sanitizer-policy.js";
import { BLOCKED_LINK_TITLE, isRemoteResource, withoutRemoteSrcset, resolveAuthorUrl, resolveSrcset, resolveFragment, type UrlContext } from "./url-resolver.js";
import type { RenderNode, RenderedHtml } from "./render-tree.js";

export interface StaticAuthorOptions { urls?: UrlContext; remoteImages?: boolean }
const tags = new Set(authorPolicy.ALLOWED_TAGS);
const globals = new Set(globalAttrs);
const forbiddenAttrs = new Set(authorPolicy.FORBID_ATTR);
// DOMPurify's default KEEP_CONTENT exclusions, not a second author allow-list.
const forbiddenContents = new Set("annotation-xml audio colgroup desc foreignobject head iframe math mi mn mo ms mtext noembed noframes noscript plaintext script selectedcontent style svg template thead title video xmp".split(" "));
const urlAttrs = new Set(["href", "src", "srcset", "longdesc", "cite", "action", "itemtype"]);
const uriSafeAttrs = new Set(["alt", "class", "for", "id", "label", "name", "pattern", "placeholder", "role", "summary", "title", "value", "style", "xmlns"]);
// Copied verbatim from DOMPurify's IS_ALLOWED_URI to keep parity.
// eslint-disable-next-line no-useless-escape
const uriPattern = /^(?:(?:(?:f|ht)tps?|mailto|tel|callto|sms|cid|xmpp|matrix):|[^a-z]|[a-z+.\-]+(?:[^a-z+.\-:]|$))/i;
const attrWhitespace = /[\u0000-\u0020\u00a0\u1680\u180e\u2000-\u2029\u205f\u3000]/g;
const unsafeAttribute = /((--!?|])>)|<\/(style|script|title|xmp|textarea|noscript|iframe|noembed|noframes)/i;
const referenceAttrs = ["href", "for", "headers", "usemap"];

function elements(root: P.ParentNode): P.Element[] {
  const result: P.Element[] = [];
  const stack = [...root.childNodes].reverse();
  while (stack.length) {
    const node = stack.pop()!;
    if (!tree.isElementNode(node)) continue;
    result.push(node);
    for (let i = node.childNodes.length - 1; i >= 0; i--) stack.push(node.childNodes[i]!);
  }
  return result;
}
function attr(node: P.Element, name: string): string | undefined { return node.attrs.find((a) => a.name === name)?.value; }
function setAttr(node: P.Element, name: string, value: string): void {
  const entry = node.attrs.find((a) => a.name === name);
  if (entry) entry.value = value;
  else node.attrs.push({ name, value });
}
function textContent(root: P.Element): string {
  const output: string[] = [];
  const stack = [...root.childNodes].reverse();
  while (stack.length) {
    const node = stack.pop()!;
    if (tree.isTextNode(node)) output.push(node.value);
    else if (tree.isElementNode(node)) for (let i = node.childNodes.length - 1; i >= 0; i--) stack.push(node.childNodes[i]!);
  }
  return output.join("");
}

// Keep serialization below WebKit's nesting limit without recursive traversal.
function limitDepth(root: P.ParentNode): void {
  const pending = root.childNodes.map(node => ({ node, depth: 1 }));
  while (pending.length) {
    const { node, depth } = pending.pop()!;
    if (!tree.isElementNode(node)) continue;
    if (depth === 511) {
      const flattened: P.ChildNode[] = [];
      const descendants = [...node.childNodes].reverse();
      while (descendants.length) {
        const child = descendants.pop()!;
        if (tree.isElementNode(child)) {
          for (let i = child.childNodes.length - 1; i >= 0; i--) descendants.push(child.childNodes[i]!);
          child.childNodes = [];
        }
        child.parentNode = node;
        flattened.push(child);
      }
      node.childNodes = flattened;
    } else for (const child of node.childNodes) pending.push({ node: child, depth: depth + 1 });
  }
}

type Originals = WeakMap<P.Element, Map<string, string>>;
function updateFragments(root: P.ParentNode, originals: Originals): void {
  const nodes = elements(root);
  const slugger = new GithubSlugger();
  for (const node of nodes) {
    if (!/^h[1-6]$/.test(node.tagName)) continue;
    let parent = node.parentNode;
    let footnote = false;
    while (parent && tree.isElementNode(parent)) {
      if (parent.tagName === "section" && attr(parent, "class")?.split(/\s+/).includes("footnotes")) footnote = true;
      parent = parent.parentNode;
    }
    if (footnote) continue;
    const slug = slugger.slug(textContent(node));
    if (!originals.get(node)?.has("id")) setAttr(node, "id", prefixFragment(slug));
  }
  const map = new Map<string, string>();
  const used = new Set<string>();
  const nextSuffix = new Map<string, number>();
  for (const node of nodes) for (const name of ["id", "name"]) {
    const value = attr(node, name);
    if (value === undefined) continue;
    const source = originals.get(node)?.get(name) ?? value;
    const base = originals.get(node)?.has(name) ? prefixFragment(source) : source;
    let id = base;
    let suffix = nextSuffix.get(base) ?? 1;
    while (used.has(id)) id = `${base}-${suffix++}`;
    nextSuffix.set(base, suffix);
    used.add(id);
    if (!map.has(source)) map.set(source, id);
    if (!map.has(base)) map.set(base, id);
    setAttr(node, name, id);
  }
  // Match the renderer's selector before consulting saved, possibly removed attributes.
  for (const node of nodes.filter((node) => node.attrs.some(({ name }) => referenceAttrs.includes(name)))) for (const name of referenceAttrs) {
    const value = originals.get(node)?.get(name) ?? attr(node, name);
    if (value === undefined) continue;
    if (name === "href" || name === "usemap") {
      if (value.startsWith("#")) setAttr(node, name, resolveFragment(value, map));
    } else setAttr(node, name, value.split(/\s+/).map((id) => map.get(id) ?? prefixFragment(id)).join(" "));
  }
}

function sanitizeTree(html: string, options: StaticAuthorOptions, originals: Originals, slots: ReadonlySet<string>): P.DocumentFragment {
  // Match DOMParser(text/html), including head handling, table foster parenting,
  // adoption-agency repair and inert noscript parsing. Fragment parsing differs.
  const doc = parse(html, { scriptingEnabled: false });
  const body = elements(doc).find((node) => node.tagName === "body");
  const fragment = tree.createDocumentFragment();
  if (!body) return fragment;
  const leading = /^[\r\n\t ]+/.exec(html)?.[0];
  if (leading) tree.insertText(fragment, leading);
  for (const child of [...body.childNodes]) tree.appendChild(fragment, child);

  const stack = [...fragment.childNodes].reverse();
  while (stack.length) {
    const node = stack.pop()!;
    if (tree.isTextNode(node)) continue;
    if (!tree.isElementNode(node)) { tree.detachNode(node); continue; }
    const tag = node.tagName;
    if (node.childNodes.length && !node.childNodes.some(tree.isElementNode) && /<[/\w!]/.test(textContent(node)) && /<[/\w!]/.test(serialize(node))) {
      tree.detachNode(node);
      continue;
    }
    if (!tags.has(tag) && !slots.has(tag)) {
      if (!forbiddenContents.has(tag)) {
        const parent = node.parentNode!;
        for (const child of node.childNodes) tree.insertBefore(parent, child, node);
        for (let i = node.childNodes.length - 1; i >= 0; i--) stack.push(node.childNodes[i]!);
      }
      tree.detachNode(node);
      continue;
    }
    if (node.namespaceURI !== htmlNames.NS.HTML || attr(node, "is") !== undefined) {
      tree.detachNode(node);
      continue;
    }
    const original = new Map<string, string>();
    let blocked = false;
    node.attrs = node.attrs.flatMap((entry) => {
      const name = entry.name;
      if (entry.namespace || forbiddenAttrs.has(name) || (!globals.has(name) && !perTag[tag]?.includes(name))) return [];
      let value = name === "value" ? entry.value : entry.value.trim();
      if (["id", "name", "for", "headers", "usemap"].includes(name)) original.set(name, value);
      if (urlAttrs.has(name)) {
        const resolved = name === "srcset" ? resolveSrcset(value, options.urls, options.remoteImages)
          : resolveAuthorUrl(value, tag === "a" && name === "href" ? "anchor" : "resource", options.urls, options.remoteImages);
        if (resolved === null && tag === "a" && name === "href") blocked = true;
        return resolved === null ? [] : [{ name, value: resolved }];
      }
      if (name === "id" || name === "name") value = prefixFragment(value);
      // DOMPurify removes declarative patch linkage. Neither label nor output is allowed.
      if (name === "for") return [];
      if (unsafeAttribute.test(value) || (value && !uriSafeAttrs.has(name) && !uriPattern.test(value.replace(attrWhitespace, "")))) return [];
      return [{ name, value }];
    });
    if (blocked) setAttr(node, "title", BLOCKED_LINK_TITLE);
    originals.set(node, original);
    for (let i = node.childNodes.length - 1; i >= 0; i--) stack.push(node.childNodes[i]!);
  }
  limitDepth(fragment);
  return fragment;
}

/** DOM-free enforcement of the renderer's author policy. No generated HTML belongs here. */
export function sanitizeAuthorHtmlStatic(html: string, options: StaticAuthorOptions = {}): string {
  const originals: Originals = new WeakMap();
  const fragment = sanitizeTree(html, options, originals, new Set());
  updateFragments(fragment, originals);
  return serialize(fragment);
}

/** Assemble app nodes only after the containing author unit has been sanitized. */
export function renderStaticFragment(rendered: RenderedHtml, options: StaticAuthorOptions = {}, preview = false): P.DocumentFragment {
  const originals: Originals = new WeakMap();
  const root = rendered.content ?? { kind: "app", parts: [rendered.html] };
  const strings: string[] = [];
  const pending = [root];
  while (pending.length) for (const part of pending.pop()!.parts) {
    if (typeof part === "string") strings.push(part.toLowerCase());
    else pending.push(part);
  }
  // One pass finds every slot name the strings could collide with. A name collides when the
  // text has it as a prefix, so each prefix of the digits that follow the stem is taken.
  // Sixteen digits are more than any sequence number reaches.
  const taken = new Set<string>();
  for (const match of strings.join("").matchAll(/simplemd-static-slot-(\d{1,16})/g)) {
    for (let length = 1; length <= match[1]!.length; length++) taken.add(match[1]!.slice(0, length));
  }
  let sequence = 0;
  function build(node: RenderNode): P.DocumentFragment {
    const slots = new Map<string, RenderNode>();
    const html = node.parts.map((part) => {
      if (typeof part === "string") return part;
      // Collision-free across all author and generated strings, without requiring
      // Web Crypto in JavaScriptCore. Slot names are never accepted from callers.
      let tag: string;
      do { tag = `simplemd-static-slot-${sequence}`; } while (taken.has(String(sequence++)));
      slots.set(tag, part);
      return node.kind === "author" ? `<${tag}></${tag}>` : `<!--${tag}-->`;
    }).join("");
    const fragment = node.kind === "author" ? sanitizeTree(html, options, originals, new Set(slots.keys())) : parseFragment(html);
    if (node.kind === "author") updateFragments(fragment, originals);
    const stack = [...fragment.childNodes].reverse();
    while (stack.length) {
      const item = stack.pop()!;
      const key = node.kind === "author" && tree.isElementNode(item) ? item.tagName : tree.isCommentNode(item) ? item.data : "";
      const child = slots.get(key);
      if (child) {
        for (const replacement of [...build(child).childNodes]) tree.insertBefore(item.parentNode!, replacement, item);
        tree.detachNode(item);
      } else if (tree.isElementNode(item)) for (let i = item.childNodes.length - 1; i >= 0; i--) stack.push(item.childNodes[i]!);
    }
    return fragment;
  }
  const fragment = build(root);
  updateFragments(fragment, originals);
  for (const node of elements(fragment)) {
    // Generated Markdown images use their own path, just as mountRenderedHtml
    // filters them after inserting generated nodes in the renderer.
    if (options.remoteImages === false && ["img", "source", "video"].includes(node.tagName)) {
      node.attrs = node.attrs.filter(attribute => {
        if (attribute.name === "src") return !isRemoteResource(attribute.value);
        if (attribute.name !== "srcset") return true;
        const local = withoutRemoteSrcset(attribute.value);
        if (local === null) return false;
        attribute.value = local;
        return true;
      });
    }
    if (!preview) continue;
    node.attrs = node.attrs.filter(({ name, value }) => {
      if (["href", "longdesc", "cite", "action", "itemtype", "usemap"].includes(name)) {
        return value.startsWith("#") || /^(?:https?:|mailto:)/i.test(value);
      }
      return !(["video", "source"].includes(node.tagName) && ["src", "srcset"].includes(name));
    });
    const classes = attr(node, "class")?.split(/\s+/) ?? [];
    if (node.tagName === "button" && classes.includes("copy-code")) tree.detachNode(node);
    if (node.tagName === "pre" && classes.includes("mermaid")) {
      node.attrs = [];
      const code = tree.createElement("code", htmlNames.NS.HTML, [{ name: "class", value: "language-mermaid" }]);
      for (const child of [...node.childNodes]) { tree.detachNode(child); tree.appendChild(code, child); }
      tree.appendChild(node, code);
    }
  }
  limitDepth(fragment);
  return fragment;
}

export function renderStaticTree(rendered: RenderedHtml, options: StaticAuthorOptions = {}, preview = false): string {
  return serialize(renderStaticFragment(rendered, options, preview));
}
