import { fragmentTarget } from "./author-html.js";

const referenceSelector = "a[data-footnote-ref]";

export function bindFootnotePreview(article: HTMLElement): () => void {
  let preview: HTMLElement | undefined;
  let reference: HTMLElement | undefined;
  let describedBy: string | null;
  let openEvents: AbortController | undefined;

  function close(): void {
    if (!reference) return;
    if (describedBy === null) reference.removeAttribute("aria-describedby");
    else reference.setAttribute("aria-describedby", describedBy);
    preview?.remove();
    openEvents?.abort();
    preview = undefined;
    reference = undefined;
  }

  function show(event: Event): void {
    const target = event.target instanceof Element ? event.target.closest<HTMLAnchorElement>(referenceSelector) : null;
    if (!target || target === reference) return;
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
    document.addEventListener("scroll", close, { capture: true, signal });
    window.addEventListener("resize", close, { signal });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape") { close(); event.preventDefault(); event.stopPropagation(); }
    }, { capture: true, signal });
  }

  function leave(event: MouseEvent | FocusEvent): void {
    if (!reference || !(event.target instanceof Node) || !reference.contains(event.target)) return;
    if (!(event.relatedTarget instanceof Node) || !reference.contains(event.relatedTarget)) close();
  }
  article.addEventListener("pointerover", show);
  article.addEventListener("pointerout", leave);
  article.addEventListener("focusin", show);
  article.addEventListener("focusout", leave);
  article.addEventListener("click", close);
  return close;
}
