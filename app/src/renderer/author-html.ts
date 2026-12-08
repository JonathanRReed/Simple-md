import createDOMPurify from "dompurify";
import { authorPolicy, globalAttrs, perTag, prefixFragment } from "../shared/sanitizer-policy.js";
import { BLOCKED_LINK_TITLE, fragmentId, isRemoteResource, parseSrcset, resolveAuthorUrl, resolveSrcset, resolveFragment, withoutRemoteSrcset, type UrlContext } from "../shared/url-resolver.js";
import type { RenderedHtml, RenderNode } from "../shared/render-tree.js";
import { scopeDocumentResource } from "../shared/document-resource-url.js";
import type { DocumentId } from "../shared/types.js";
import GithubSlugger from "github-slugger";

const purifier = createDOMPurify(window);
const originals = new WeakMap<Element, Map<string, string>>();
const generatedIds = new WeakMap<Element, Map<string, string>>();
type ImageProblem = "missing" | "remote" | "blocked";
const imageProblems = new WeakMap<Node, ImageProblem>();
const imageThemes = new WeakMap<Node, string>();
// What a blocked image pointed at, kept for its placeholder after the address is removed.
const imageSources = new WeakMap<Node, string>();
const failedImages = new WeakMap<HTMLImageElement, () => void>();
const imageTheme = (url: string) => /#gh-(dark|light)-mode-only$/.exec(url)?.[1];
const authorImages = new WeakSet<Node>();
const fragmentMaps = new WeakMap<Node, Map<string, string>>();
interface AuthorOptions { urls?: UrlContext; remoteImages?: boolean }

// One dedicated instance. The hook closes over one synchronous sanitize call.
export function sanitizeAuthorHtml(html: string, options: AuthorOptions = {}, slots: string[] = []): DocumentFragment {
  const blocked = new WeakSet<Node>();
  const resolved = new WeakMap<Node, Map<string, string>>();
  purifier.addHook("uponSanitizeAttribute", (node, data) => {
    const tag = node.nodeName.toLowerCase();
    const attr = data.attrName;
    if (tag === "img") authorImages.add(node);
    if (!globalAttrs.includes(attr) && !perTag[tag]?.includes(attr)) {
      data.keepAttr = false;
      return;
    }
    if (attr === "id" || attr === "name" || attr === "for" || attr === "headers" || attr === "usemap") {
      const map = originals.get(node) ?? new Map<string, string>();
      map.set(attr, data.attrValue);
      originals.set(node, map);
    }
    if (["href", "src", "srcset", "longdesc", "cite", "action", "itemtype"].includes(attr)) {
      const value = attr === "srcset"
        ? resolveSrcset(data.attrValue, options.urls, options.remoteImages)
        : resolveAuthorUrl(data.attrValue, tag === "a" && attr === "href" ? "anchor" : "resource", options.urls, options.remoteImages);
      data.keepAttr = false;
      if (value === null && data.attrValue.trim() && (tag === "img" && attr === "src" || tag === "source" && attr === "srcset")) {
        const allowed = attr === "srcset" ? resolveSrcset(data.attrValue, options.urls) : resolveAuthorUrl(data.attrValue, "resource", options.urls);
        imageProblems.set(node, allowed && options.remoteImages === false ? "remote" : "blocked");
        imageSources.set(node, data.attrValue.trim());
        const theme = tag === "img" && allowed && imageTheme(allowed);
        if (theme) imageThemes.set(node, theme);
      }
      if (value === null && tag === "a" && attr === "href") blocked.add(node);
      if (value !== null) {
        const attrs = resolved.get(node) ?? new Map<string, string>();
        attrs.set(attr, value);
        resolved.set(node, attrs);
      }
    }
  });
  purifier.addHook("afterSanitizeAttributes", (node) => {
    for (const [attr, value] of resolved.get(node) ?? []) node.setAttribute(attr, value);
    if (blocked.has(node)) node.setAttribute("title", BLOCKED_LINK_TITLE);
  });
  try {
    // Slot tag names are minted here, never accepted from source or IPC.
    // They carry no attributes or content and disappear before DOM insertion.
    const fragment = purifier.sanitize(html, { ...authorPolicy, ADD_TAGS: slots });
    updateFragments(fragment);
    return fragment;
  } finally {
    purifier.removeAllHooks();
  }
}

function appFragment(html: string): DocumentFragment {
  const template = document.createElement("template");
  // App-owned path: only escaped Markdown and generated plugin HTML reach this sink.
  template.innerHTML = html;
  return template.content;
}

function buildNode(node: RenderNode, options: AuthorOptions): DocumentFragment {
  if (node.parts.every((part) => typeof part === "string")) {
    const html = node.parts.join("");
    return node.kind === "author" ? sanitizeAuthorHtml(html, options) : appFragment(html);
  }
  const slots = new Map<string, RenderNode>();
  const html = node.parts.map((part) => {
    if (typeof part === "string") return part;
    const tag = "simplemd-" + [...crypto.getRandomValues(new Uint8Array(16))].map((byte) => byte.toString(16).padStart(2, "0")).join("");
    slots.set(tag, part);
    return node.kind === "author" ? `<${tag}></${tag}>` : `<!--${tag}-->`;
  }).join("");
  const fragment = node.kind === "author" ? sanitizeAuthorHtml(html, options, [...slots.keys()]) : appFragment(html);
  if (node.kind === "author") {
    for (const [tag, child] of slots) {
      for (const slot of fragment.querySelectorAll(tag)) slot.replaceWith(buildNode(child, options));
    }
  } else {
    const walker = document.createTreeWalker(fragment, NodeFilter.SHOW_COMMENT);
    const comments: Comment[] = [];
    while (walker.nextNode()) if (walker.currentNode instanceof Comment) comments.push(walker.currentNode);
    for (const comment of comments) {
      const child = slots.get(comment.data);
      if (child) comment.replaceWith(buildNode(child, options));
    }
  }
  return fragment;
}

export function mountRenderedHtml(root: HTMLElement, rendered: RenderedHtml, remoteImages = true, documentId?: DocumentId): void {
  const fragment = buildNode(rendered.content ?? { kind: "app", parts: [rendered.html] }, { urls: rendered.urls, remoteImages });
  if (!remoteImages || documentId !== undefined) {
    for (const image of fragment.querySelectorAll("img, source, video")) {
      const src = image.getAttribute("src");
      if (src !== null && !remoteImages && isRemoteResource(src)) {
        imageProblems.set(image, "remote");
        imageSources.set(image, src);
        const theme = imageTheme(src);
        if (theme) imageThemes.set(image, theme);
        image.removeAttribute("src");
      } else if (src !== null && src.startsWith("file:") && documentId !== undefined) {
        image.setAttribute("src", scopeDocumentResource(src, documentId));
      }
      const srcset = image.getAttribute("srcset");
      if (srcset === null) continue;
      const allowed = remoteImages ? srcset : withoutRemoteSrcset(srcset);
      if (allowed === null) {
        imageProblems.set(image, "remote");
        image.removeAttribute("srcset");
      } else {
        const scoped = documentId === undefined || !allowed.includes("file:") ? allowed : parseSrcset(allowed)
          .map(({ url, descriptor }) => scopeDocumentResource(url, documentId) + (descriptor ? " " + descriptor : "")).join(", ");
        if (scoped !== srcset) image.setAttribute("srcset", scoped);
      }
    }
  }
  root.replaceChildren(fragment);
}

// A host for the web, a path from the document's folder for a file. Never a full local path that the author did not write.
function imageName(src: string, baseUrl?: string | null): string {
  if (/^(?:data|blob):/i.test(src)) return "";
  if (/^(?:https?:)?\/\//i.test(src)) {
    try { return new URL(src, "https://invalid").host; } catch { return ""; }
  }
  if (!src.startsWith("file:")) return src;
  const file = src.split(/[?#]/)[0]!;
  const near = baseUrl && file.startsWith(baseUrl) ? file.slice(baseUrl.length) : file.slice(file.lastIndexOf("/") + 1);
  try { return decodeURIComponent(near); } catch { return near; }
}

/** Add reader feedback after sanitization, before the changed block is painted. */
export function prepareReadImages(root: HTMLElement, localFailure: (url: string) => Promise<"missing" | "blocked">, baseUrl?: string | null): void {
  for (const image of root.querySelectorAll<HTMLImageElement>("img")) {
    if (image.hidden) continue;
    const picture = image.closest("picture");
    const source = picture?.querySelector("source");
    const show = (problem: ImageProblem, url = imageSources.get(image) ?? (source && imageSources.get(source)) ?? "") => {
      if (!root.contains(image) || image.hidden) return;
      const name = imageName(url, baseUrl);
      const web = /^(?:https?:)?\/\//i.test(url);
      const reason = problem === "remote" ? "Remote image blocked" : problem === "blocked" ? "Local image blocked" : web ? "Couldn’t load from" : "Image not found";
      const label = !name ? image.alt ? `${reason}: ${image.alt}` : reason
        : `${reason}${problem === "missing" && web ? "" : ":"} ${name}${image.alt && image.alt !== name ? ` (${image.alt})` : ""}`;
      const status = document.createElement("span");
      status.dataset.readerImageStatus = "";
      const theme = imageThemes.get(image) ?? imageTheme(image.getAttribute("src") ?? "");
      if (theme) status.dataset.readerImageTheme = theme;
      status.className = "read-image-status";
      status.setAttribute("role", "img");
      status.setAttribute("aria-label", label);
      status.textContent = label;
      image.hidden = true;
      image.dataset.readerImageError = "";
      (picture ?? image).after(status);
    };
    if (!image.getAttribute("src") && !picture?.querySelector("source[srcset]")) {
      show(imageProblems.get(image) ?? (source && imageProblems.get(source)) ?? (authorImages.has(image) ? "missing" : "blocked"));
      continue;
    }
    const enableView = () => {
      if (!image.naturalWidth) return;
      const link = image.closest("a[href]");
      if (link) link.setAttribute("aria-keyshortcuts", "Alt+Enter");
      else {
        image.tabIndex = 0;
        image.dataset.readImageView = "";
        image.setAttribute("role", "button");
        image.setAttribute("aria-label", image.alt ? `View image: ${image.alt}` : "View image");
      }
    };
    if (image.complete) enableView();
    image.addEventListener("load", enableView);
    const watch = () => image.addEventListener("error", () => {
      const url = image.currentSrc || image.getAttribute("src") || "";
      // The file may arrive or the network may return. The placeholder stays until the image loads.
      failedImages.set(image, () => {
        const probe = new Image();
        probe.onload = () => {
          const src = image.getAttribute("src");
          if (!src || !failedImages.delete(image)) return;
          const status = (picture ?? image).nextElementSibling;
          if (status?.hasAttribute("data-reader-image-status")) status.remove();
          delete image.dataset.readerImageError;
          image.hidden = false;
          watch();
          image.src = src;
        };
        probe.src = url;
      });
      if (url.startsWith("file:")) void localFailure(url).then(problem => show(problem, url), () => show("missing", url));
      else show("missing", url);
    }, { once: true });
    watch();
  }
}

/** Try the images that failed to load once more. */
export function retryReadImages(root: HTMLElement): void {
  for (const image of root.querySelectorAll<HTMLImageElement>("img[data-reader-image-error]")) failedImages.get(image)?.();
}

// What one pass over a root decided. A later pass over nodes appended to that root continues from it.
interface FragmentState {
  slugger: GithubSlugger;
  map: Map<string, string>;
  used: Set<string>;
  nextSuffix: Map<string, number>;
  /** References that named an id no element had yet, by that id. Built when the first nodes are appended. */
  waiting?: Map<string, [Element, string][]>;
}
const fragmentStates = new WeakMap<Node, FragmentState>();
const REFERENCES = "[href], [for], [headers], [usemap]";

// An attribute that already has its value is left alone, so a pass over unchanged nodes writes nothing.
function setAttr(element: Element, attr: string, value: string): void {
  if (element.getAttribute(attr) !== value) element.setAttribute(attr, value);
}

function headingText(heading: Element): string {
  if (!heading.querySelector(".katex, [data-reader-image-status], [data-reader-math-status]")) return heading.textContent ?? "";
  // The slug generator uses the math token's TeX. KaTeX puts both typeset
  // text and its accessible counterpart in the heading DOM.
  const text = heading.cloneNode(true) as Element;
  for (const status of text.querySelectorAll("[data-reader-image-status], [data-reader-math-status]")) status.remove();
  for (const math of text.querySelectorAll(".katex")) {
    math.replaceWith(math.querySelector('annotation[encoding="application/x-tex"]')?.textContent ?? math.textContent ?? "");
  }
  return text.textContent ?? "";
}

/** Gives the headings and named elements under `scope` their ids. Returns the names that became known. */
function assignIds(scope: HTMLElement | DocumentFragment, state: FragmentState): string[] {
  const { slugger, map, used, nextSuffix } = state;
  const added: string[] = [];
  for (const heading of scope.querySelectorAll("h1,h2,h3,h4,h5,h6")) {
    if (heading.closest("section.footnotes")) continue;
    const slug = slugger.slug(headingText(heading));
    if (!originals.get(heading)?.has("id")) {
      const id = "user-content-" + slug;
      setAttr(heading, "id", id);
      generatedIds.set(heading, new Map([["id", id]]));
    }
  }
  for (const element of scope.querySelectorAll("[id], [name]")) {
    const original = originals.get(element);
    const generated = generatedIds.get(element) ?? new Map<string, string>();
    generatedIds.set(element, generated);
    for (const attr of ["id", "name"]) {
      const value = element.getAttribute(attr);
      if (value === null) continue;
      const source = original?.get(attr) ?? generated.get(attr) ?? value;
      let id = original?.has(attr) ? prefixFragment(source) : source;
      generated.set(attr, source);
      const base = id;
      let suffix = nextSuffix.get(base) ?? 1;
      while (used.has(id)) id = `${base}-${suffix++}`;
      nextSuffix.set(base, suffix);
      used.add(id);
      if (!map.has(source)) { map.set(source, id); added.push(source); }
      if (!map.has(base)) { map.set(base, id); added.push(base); }
      if (value !== id) element.setAttribute(attr, id);
    }
  }
  return added;
}

/** Points one attribute at the ids the document uses. With `waiting`, it notes each id the attribute names that no element has yet. */
function resolveReference(element: Element, attrs: Map<string, string>, attr: string, state: FragmentState, waiting: FragmentState["waiting"]): void {
  const value = attrs.get(attr) ?? element.getAttribute(attr);
  if (value === null) return;
  attrs.set(attr, value);
  const wait = (id: string) => {
    if (!waiting || state.map.has(id)) return;
    const list = waiting.get(id);
    if (list) list.push([element, attr]);
    else waiting.set(id, [[element, attr]]);
  };
  if (attr === "href" || attr === "usemap") {
    if (value.startsWith("#")) {
      wait(fragmentId(value));
      setAttr(element, attr, resolveFragment(value, state.map));
    }
  } else {
    setAttr(element, attr, value.split(/\s+/).map((id) => { wait(id); return state.map.get(id) ?? prefixFragment(id); }).join(" "));
  }
}

function resolveReferences(scope: HTMLElement | DocumentFragment, state: FragmentState): void {
  for (const element of scope.querySelectorAll(REFERENCES)) {
    const attrs = originals.get(element) ?? new Map<string, string>();
    originals.set(element, attrs);
    for (const attr of ["href", "for", "headers", "usemap"]) resolveReference(element, attrs, attr, state, state.waiting);
  }
}

// Rebuild after block reuse, so duplicate IDs and references remain document-scoped.
export function updateFragments(root: HTMLElement | DocumentFragment): void {
  const state: FragmentState = { slugger: new GithubSlugger(), map: new Map(), used: new Set(), nextSuffix: new Map() };
  assignIds(root, state);
  fragmentMaps.set(root, state.map);
  fragmentStates.set(root, state);
  resolveReferences(root, state);
}

/**
 * The same result as `updateFragments(root)` after `added` is appended to `root`, for the cost of
 * the added nodes. `root` must be as its last pass left it. Returns false when it has had no pass.
 */
export function appendFragments(root: HTMLElement, added: DocumentFragment): boolean {
  const state = fragmentStates.get(root);
  if (!state) return false;
  if (!state.waiting) {
    // An earlier reference changes only when an added element takes the name it was waiting for.
    state.waiting = new Map();
    for (const element of root.querySelectorAll(REFERENCES)) {
      const original = originals.get(element);
      for (const attr of ["href", "for", "headers", "usemap"]) {
        const value = original?.get(attr);
        if (value === undefined) continue;
        for (const id of attr === "href" || attr === "usemap" ? value.startsWith("#") ? [fragmentId(value)] : [] : value.split(/\s+/)) {
          if (state.map.has(id)) continue;
          const list = state.waiting.get(id);
          if (list) list.push([element, attr]);
          else state.waiting.set(id, [[element, attr]]);
        }
      }
    }
  }
  const names = assignIds(added, state);
  resolveReferences(added, state);
  for (const name of names) {
    const references = state.waiting.get(name);
    if (!references) continue;
    state.waiting.delete(name);
    // The name is known now, so resolving again does not wait for it. Other names in the same attribute still wait.
    for (const [element, attr] of references) resolveReference(element, originals.get(element)!, attr, state, undefined);
  }
  return true;
}

export function fragmentTarget(root: HTMLElement, fragment: string): Element | null {
  const mapped = resolveFragment(fragment, fragmentMaps.get(root)).slice(1);
  return root.querySelector(`[id="${CSS.escape(mapped)}"], [name="${CSS.escape(mapped)}"]`);
}
