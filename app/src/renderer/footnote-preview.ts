import { fragmentTarget } from "./author-html.js";

const referenceSelector = "a[data-footnote-ref]";
const HOVER_INTENT_MS = 100;
const BRIDGE_CLOSE_MS = 180;

export function bindFootnotePreview(article: HTMLElement): () => void {
  let preview: HTMLElement | undefined;
  let reference: HTMLElement | undefined;
  let describedBy: string | null = null;
  let openEvents: AbortController | undefined;
  let showTimer: number | undefined;
  let closeTimer: number | undefined;
  let pendingTarget: HTMLAnchorElement | undefined;

  function cancelShow(): void {
    if (showTimer !== undefined) { window.clearTimeout(showTimer); showTimer = undefined; }
    pendingTarget = undefined;
  }

  function cancelClose(): void {
    if (closeTimer !== undefined) { window.clearTimeout(closeTimer); closeTimer = undefined; }
  }

  function scheduleClose(): void {
    cancelClose();
    closeTimer = window.setTimeout(() => { closeTimer = undefined; close(); }, BRIDGE_CLOSE_MS);
  }

  function close(): void {
    cancelShow();
    cancelClose();
    if (!reference) return;
    if (describedBy === null) reference.removeAttribute("aria-describedby");
    else reference.setAttribute("aria-describedby", describedBy);
    preview?.remove();
    openEvents?.abort();
    preview = undefined;
    reference = undefined;
  }

  function open(target: HTMLAnchorElement): void {
    if (!target.isConnected) return;
    if (target === reference) { cancelClose(); return; }
    close();
    const href = target.getAttribute("href");
    const note = href?.startsWith("#") ? fragmentTarget(article, href) : null;
    if (!note?.matches(".footnotes li")) return;

    const walker = document.createTreeWalker(note, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: node => node instanceof Element && node.matches("button,[data-footnote-backref],.katex-html")
        ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    let text = "";
    for (let node = walker.nextNode(); node && text.length < 500; node = walker.nextNode()) {
      if (node instanceof Text) text += node.data.slice(0, 500 - text.length);
    }
    text = text.replace(/\s+/g, " ").trim();
    if (!text) return;

    preview = document.createElement("span");
    preview.className = "footnote-preview";
    preview.id = `footnote-preview-${article.id}`;
    preview.setAttribute("role", "tooltip");
    preview.style.pointerEvents = "auto";
    preview.style.userSelect = "text";
    preview.textContent = text.length > 360 ? text.slice(0, 359).trimEnd() + "…" : text;
    document.body.append(preview);
    const anchor = target.getBoundingClientRect();
    const { width, height } = preview.getBoundingClientRect();
    preview.style.left = `${Math.max(8, Math.min(anchor.left, innerWidth - width - 8))}px`;
    preview.style.top = `${Math.max(8, anchor.bottom + height + 8 <= innerHeight ? anchor.bottom + 4 : anchor.top - height - 4)}px`;
    reference = target;
    describedBy = target.getAttribute("aria-describedby");
    target.setAttribute("aria-describedby", describedBy ? `${describedBy} ${preview.id}` : preview.id);

    openEvents = new AbortController();
    const { signal } = openEvents;
    preview.addEventListener("pointerenter", cancelClose, { signal });
    preview.addEventListener("pointerleave", event => {
      const into = event.relatedTarget;
      if (into instanceof Node && (reference?.contains(into) || preview?.contains(into))) return;
      scheduleClose();
    }, { signal });
    document.addEventListener("scroll", close, { capture: true, signal });
    window.addEventListener("resize", close, { signal });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape") { close(); event.preventDefault(); event.stopPropagation(); }
    }, { capture: true, signal });
  }

  function pointerOver(event: PointerEvent): void {
    const target = event.target instanceof Element ? event.target.closest<HTMLAnchorElement>(referenceSelector) : null;
    if (!target) return;
    if (target === reference) { cancelClose(); return; }
    if (preview) { cancelShow(); cancelClose(); open(target); return; }
    if (pendingTarget === target) return;
    cancelShow();
    pendingTarget = target;
    showTimer = window.setTimeout(() => { showTimer = undefined; pendingTarget = undefined; open(target); }, HOVER_INTENT_MS);
  }

  function pointerOut(event: PointerEvent): void {
    const into = event.relatedTarget;
    if (pendingTarget && event.target instanceof Node && pendingTarget.contains(event.target)) {
      if (!(into instanceof Node) || !pendingTarget.contains(into)) cancelShow();
    }
    if (!reference || !(event.target instanceof Node) || !reference.contains(event.target)) return;
    if (into instanceof Node && (reference.contains(into) || preview?.contains(into))) return;
    scheduleClose();
  }

  function focusIn(event: FocusEvent): void {
    const target = event.target instanceof Element ? event.target.closest<HTMLAnchorElement>(referenceSelector) : null;
    if (!target) return;
    cancelShow();
    cancelClose();
    open(target);
  }

  function focusOut(event: FocusEvent): void {
    if (!reference || !(event.target instanceof Node) || !reference.contains(event.target)) return;
    const into = event.relatedTarget;
    if (into instanceof Node && (reference.contains(into) || preview?.contains(into))) return;
    close();
  }

  article.addEventListener("pointerover", pointerOver);
  article.addEventListener("pointerout", pointerOut);
  article.addEventListener("focusin", focusIn);
  article.addEventListener("focusout", focusOut);
  article.addEventListener("click", close);
  return close;
}
