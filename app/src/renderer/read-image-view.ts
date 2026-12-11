const ZOOM_STEPS = [0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 3, 4] as const;

function fallbackCanvas(source: HTMLImageElement): HTMLCanvasElement | null {
  const { naturalWidth: width, naturalHeight: height } = source;
  const canvas = document.createElement("canvas");
  const scale = Math.min(1, 16384 / width, 16384 / height, Math.sqrt(16_777_216 / (width * height)));
  canvas.width = Math.max(1, Math.round(width * scale));
  canvas.height = Math.max(1, Math.round(height * scale));
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", source.alt || "Image");
  const pixels = canvas.getContext("2d");
  if (!pixels) return null;
  pixels.drawImage(source, 0, 0, canvas.width, canvas.height);
  return canvas;
}

export function showReadImage(image: HTMLImageElement, scroller: HTMLElement): (() => void) | undefined {
  if (!image.complete || !image.naturalWidth || !image.getClientRects().length) return;
  const { scrollTop, scrollLeft } = scroller;
  const restore = document.activeElement;
  const discovered = [...scroller.querySelectorAll<HTMLImageElement>("img[data-read-image-view]")]
    .filter(item => item.complete && item.naturalWidth > 0 && item.getClientRects().length > 0);
  const gallery = discovered.includes(image) ? discovered : [image];
  let index = Math.max(0, gallery.indexOf(image));
  let zoom: number | null = null;
  let activeMedia: HTMLImageElement | HTMLCanvasElement | null = null;
  let activeCanvas: HTMLCanvasElement | null = null;

  const dialog = document.createElement("dialog");
  dialog.className = "read-image-view";
  dialog.style.gridTemplateRows = "auto minmax(0, 1fr) auto";

  const bar = document.createElement("header");
  bar.style.alignItems = "center";

  const prevBtn = document.createElement("button");
  prevBtn.type = "button";
  prevBtn.textContent = "←";
  prevBtn.setAttribute("aria-label", "Previous image");

  const nextBtn = document.createElement("button");
  nextBtn.type = "button";
  nextBtn.textContent = "→";
  nextBtn.setAttribute("aria-label", "Next image");

  const counter = document.createElement("span");
  counter.className = "read-image-counter";
  counter.style.cssText = "font-variant-numeric:tabular-nums;color:var(--muted);font-size:12px;margin-inline-end:auto";

  const zoomOutBtn = document.createElement("button");
  zoomOutBtn.type = "button";
  zoomOutBtn.textContent = "−";
  zoomOutBtn.setAttribute("aria-label", "Zoom out");

  const sizeBtn = document.createElement("button");
  sizeBtn.type = "button";
  sizeBtn.setAttribute("aria-label", "Toggle actual size");
  sizeBtn.setAttribute("aria-pressed", "false");

  const zoomInBtn = document.createElement("button");
  zoomInBtn.type = "button";
  zoomInBtn.textContent = "+";
  zoomInBtn.setAttribute("aria-label", "Zoom in");

  const doneBtn = document.createElement("button");
  doneBtn.type = "button";
  doneBtn.textContent = "Close";

  const viewport = document.createElement("div");
  viewport.tabIndex = 0;
  viewport.setAttribute("aria-label", "Image viewport");

  const footer = document.createElement("footer");
  footer.className = "read-image-footer";
  footer.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:12px;font:12px/1.4 var(--sans);color:var(--muted);min-width:0";
  const caption = document.createElement("span");
  caption.className = "read-image-caption";
  caption.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0";
  const dims = document.createElement("span");
  dims.className = "read-image-dims";
  dims.style.cssText = "flex:none;font-variant-numeric:tabular-nums";
  footer.append(caption, dims);

  const currentImage = () => gallery[index]!;

  const applyZoom = (nextZoom: number | null) => {
    zoom = nextZoom;
    const source = currentImage();
    const actual = zoom !== null;
    dialog.classList.toggle("actual-size", actual);
    sizeBtn.setAttribute("aria-pressed", String(actual));
    sizeBtn.textContent = actual ? `${Math.round(zoom! * 100)}%` : "Fit";
    if (activeMedia) {
      if (actual) {
        activeMedia.style.maxWidth = "none";
        activeMedia.style.maxHeight = "none";
        activeMedia.style.width = `${Math.max(1, Math.round(source.naturalWidth * zoom!))}px`;
        activeMedia.style.height = `${Math.max(1, Math.round(source.naturalHeight * zoom!))}px`;
        activeMedia.style.cursor = "zoom-out";
      } else {
        activeMedia.style.maxWidth = "100%";
        activeMedia.style.maxHeight = "100%";
        activeMedia.style.width = "";
        activeMedia.style.height = "";
        activeMedia.style.cursor = "zoom-in";
      }
    }
    if (!actual) viewport.scrollTo(0, 0);
  };

  const currentScale = () => {
    if (zoom !== null) return zoom;
    const source = currentImage();
    const rendered = activeMedia?.getBoundingClientRect().width ?? 0;
    return rendered > 0 && source.naturalWidth > 0 ? rendered / source.naturalWidth : 1;
  };

  const stepZoom = (direction: 1 | -1) => {
    const scale = currentScale();
    if (direction > 0) {
      const next = ZOOM_STEPS.find(step => step > scale + 0.01) ?? ZOOM_STEPS[ZOOM_STEPS.length - 1]!;
      applyZoom(next);
    } else {
      const prev = [...ZOOM_STEPS].reverse().find(step => step < scale - 0.01) ?? ZOOM_STEPS[0]!;
      applyZoom(prev);
    }
  };

  const toggleFitActual = () => applyZoom(zoom === null ? 1 : null);

  const clearCanvas = () => {
    if (activeCanvas) { activeCanvas.width = activeCanvas.height = 0; activeCanvas = null; }
  };

  const mountMedia = (el: HTMLImageElement | HTMLCanvasElement) => {
    el.style.flex = "none";
    el.style.objectFit = "contain";
    el.style.display = "block";
    el.addEventListener("click", event => {
      event.stopPropagation();
      toggleFitActual();
    });
    activeMedia = el;
    viewport.replaceChildren(el);
    applyZoom(null);
  };

  const renderCurrent = () => {
    clearCanvas();
    const source = currentImage();
    dialog.setAttribute("aria-label", source.alt ? `View image: ${source.alt}` : "View image");
    caption.textContent = source.alt || source.title || "";
    dims.textContent = `${source.naturalWidth} × ${source.naturalHeight}`;
    const multi = gallery.length > 1;
    prevBtn.hidden = !multi;
    nextBtn.hidden = !multi;
    counter.hidden = !multi;
    counter.textContent = multi ? `${index + 1} / ${gallery.length}` : "";

    const src = source.currentSrc || source.getAttribute("src") || "";
    if (src) {
      const live = document.createElement("img");
      live.className = "read-image-media";
      live.src = src;
      live.alt = source.alt || "Image";
      live.decoding = "async";
      live.addEventListener("error", () => {
        if (activeMedia !== live) return;
        const canvas = fallbackCanvas(source);
        if (!canvas) return;
        activeCanvas = canvas;
        mountMedia(canvas);
      }, { once: true });
      mountMedia(live);
      return;
    }
    const canvas = fallbackCanvas(source);
    if (canvas) {
      activeCanvas = canvas;
      mountMedia(canvas);
    }
  };

  const cycle = (delta: 1 | -1) => {
    if (gallery.length < 2) return;
    index = (index + delta + gallery.length) % gallery.length;
    renderCurrent();
  };

  const close = () => {
    if (!dialog.open) return;
    dialog.close();
    dialog.remove();
    clearCanvas();
    if (restore instanceof HTMLElement && restore.isConnected) restore.focus({ preventScroll: true });
    scroller.scrollTo({ top: scrollTop, left: scrollLeft, behavior: "instant" });
  };

  prevBtn.addEventListener("click", () => cycle(-1));
  nextBtn.addEventListener("click", () => cycle(1));
  zoomOutBtn.addEventListener("click", () => stepZoom(-1));
  sizeBtn.addEventListener("click", toggleFitActual);
  zoomInBtn.addEventListener("click", () => stepZoom(1));
  doneBtn.addEventListener("click", close);
  dialog.addEventListener("click", event => { if (event.target === dialog) close(); });
  dialog.addEventListener("cancel", event => { event.preventDefault(); close(); });
  dialog.addEventListener("keydown", event => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.key === "ArrowLeft") { event.preventDefault(); cycle(-1); }
    else if (event.key === "ArrowRight") { event.preventDefault(); cycle(1); }
    else if (event.key === "+" || event.key === "=") { event.preventDefault(); stepZoom(1); }
    else if (event.key === "-" || event.key === "_") { event.preventDefault(); stepZoom(-1); }
    else if (event.key === "0") { event.preventDefault(); applyZoom(null); }
  });

  bar.append(prevBtn, nextBtn, counter, zoomOutBtn, sizeBtn, zoomInBtn, doneBtn);
  dialog.append(bar, viewport, footer);
  document.body.append(dialog);
  renderCurrent();
  if (!activeMedia) { dialog.remove(); return; }
  dialog.showModal();
  sizeBtn.focus({ preventScroll: true });
  return close;
}

const PELE_THEME_VARS = [
  "--pele-bg",
  "--pele-fg",
  "--pele-muted",
  "--pele-line",
  "--pele-surface",
  "--pele-surface-alt",
  "--pele-border",
  "--pele-accent",
  "--pele-font",
  "--pele-radius",
] as const;

let svgViewId = 0;

function parseSvgLength(attr: string | null): number {
  if (!attr || attr.includes("%")) return 0;
  const parsed = Number.parseFloat(attr);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 0;
}

function measureSvg(svg: SVGSVGElement): { width: number; height: number } {
  const vb = svg.viewBox?.baseVal;
  if (vb && vb.width > 0 && vb.height > 0) return { width: vb.width, height: vb.height };

  const viewBoxAttr = svg.getAttribute("viewBox");
  if (viewBoxAttr) {
    const parts = viewBoxAttr.trim().split(/[\s,]+/).map(Number);
    if (parts.length === 4 && Number.isFinite(parts[2]) && Number.isFinite(parts[3]) && parts[2]! > 0 && parts[3]! > 0) {
      return { width: parts[2]!, height: parts[3]! };
    }
  }

  const attrW = parseSvgLength(svg.getAttribute("width"));
  const attrH = parseSvgLength(svg.getAttribute("height"));
  if (attrW > 0 && attrH > 0) return { width: attrW, height: attrH };

  const rect = svg.getBoundingClientRect();
  if (rect.width > 0 && rect.height > 0) return { width: rect.width, height: rect.height };

  return { width: 800, height: 600 };
}

function rewriteSvgIds(svg: SVGSVGElement): void {
  const withId = svg.querySelectorAll("[id]");
  if (!withId.length) return;
  const ids = new Map<string, string>();
  const prefix = `smd-svg-view-${++svgViewId}-`;
  for (const node of withId) {
    const old = node.id;
    node.id = prefix + old;
    ids.set(old, node.id);
  }
  for (const node of svg.querySelectorAll("*")) {
    for (const attr of [...node.attributes]) {
      let value = attr.value.replace(/url\(#([^)]*)\)/g, (match, id: string) => ids.has(id) ? `url(#${ids.get(id)})` : match);
      if (attr.name === "aria-labelledby" || attr.name === "aria-describedby") {
        value = value.split(/\s+/).map(id => ids.get(id) ?? id).join(" ");
      }
      if (value !== attr.value) node.setAttribute(attr.name, value);
    }
  }
}

export function serializeSvg(svg: SVGSVGElement): string {
  const copy = svg.cloneNode(true) as SVGSVGElement;
  if (!copy.getAttribute("xmlns")) copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  return new XMLSerializer().serializeToString(copy);
}

export function showReadSvg(
  svg: SVGSVGElement,
  returnFocus?: HTMLElement,
  onCopySvg?: (markup: string) => void,
): () => void {
  const restore = returnFocus ?? (document.activeElement instanceof HTMLElement ? document.activeElement : undefined);
  const { width: baseWidth, height: baseHeight } = measureSvg(svg);
  let zoom: number | null = null;

  const dialog = document.createElement("dialog");
  dialog.className = "read-image-view";
  dialog.style.gridTemplateRows = "auto minmax(0, 1fr) auto";
  const titleText = svg.getAttribute("aria-label") || svg.querySelector("title")?.textContent?.trim() || "Diagram";
  dialog.setAttribute("aria-label", `View diagram: ${titleText}`);

  const bar = document.createElement("header");
  bar.style.alignItems = "center";

  let copyBtn: HTMLButtonElement | null = null;
  let copyTimer: number | undefined;
  if (onCopySvg) {
    copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "read-svg-copy";
    copyBtn.textContent = "Copy SVG";
    copyBtn.setAttribute("aria-label", "Copy SVG");
    copyBtn.style.marginInlineEnd = "auto";
    copyBtn.addEventListener("click", () => {
      onCopySvg(serializeSvg(svg));
      if (!copyBtn) return;
      copyBtn.textContent = "Copied";
      clearTimeout(copyTimer);
      copyTimer = window.setTimeout(() => {
        if (copyBtn?.isConnected) copyBtn.textContent = "Copy SVG";
      }, 1500);
    });
  }

  const zoomOutBtn = document.createElement("button");
  zoomOutBtn.type = "button";
  zoomOutBtn.textContent = "−";
  zoomOutBtn.setAttribute("aria-label", "Zoom out");

  const sizeBtn = document.createElement("button");
  sizeBtn.type = "button";
  sizeBtn.setAttribute("aria-label", "Toggle actual size");
  sizeBtn.setAttribute("aria-pressed", "false");

  const zoomInBtn = document.createElement("button");
  zoomInBtn.type = "button";
  zoomInBtn.textContent = "+";
  zoomInBtn.setAttribute("aria-label", "Zoom in");

  const doneBtn = document.createElement("button");
  doneBtn.type = "button";
  doneBtn.textContent = "Close";

  const viewport = document.createElement("div");
  viewport.tabIndex = 0;
  viewport.setAttribute("aria-label", "Diagram viewport");
  const computed = getComputedStyle(svg);
  for (const name of PELE_THEME_VARS) {
    const value = computed.getPropertyValue(name).trim();
    if (value) viewport.style.setProperty(name, value);
  }

  const clone = svg.cloneNode(true) as SVGSVGElement;
  rewriteSvgIds(clone);
  if (!clone.getAttribute("xmlns")) clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  if (!clone.getAttribute("viewBox")) clone.setAttribute("viewBox", `0 0 ${baseWidth} ${baseHeight}`);
  clone.setAttribute("width", String(Math.round(baseWidth)));
  clone.setAttribute("height", String(Math.round(baseHeight)));
  clone.classList.add("read-image-media");
  clone.style.flex = "none";
  clone.style.display = "block";

  const footer = document.createElement("footer");
  footer.className = "read-image-footer";
  footer.style.cssText = "display:flex;align-items:center;justify-content:space-between;gap:12px;font:12px/1.4 var(--sans);color:var(--muted);min-width:0";
  const caption = document.createElement("span");
  caption.className = "read-image-caption";
  caption.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0";
  caption.textContent = titleText;
  const dims = document.createElement("span");
  dims.className = "read-image-dims";
  dims.style.cssText = "flex:none;font-variant-numeric:tabular-nums";
  dims.textContent = `${Math.round(baseWidth)} × ${Math.round(baseHeight)}`;
  footer.append(caption, dims);

  const applyZoom = (nextZoom: number | null) => {
    zoom = nextZoom;
    const actual = zoom !== null;
    dialog.classList.toggle("actual-size", actual);
    sizeBtn.setAttribute("aria-pressed", String(actual));
    sizeBtn.textContent = actual ? `${Math.round(zoom! * 100)}%` : "Fit";
    if (actual) {
      clone.style.maxWidth = "none";
      clone.style.maxHeight = "none";
      clone.style.width = `${Math.max(1, Math.round(baseWidth * zoom!))}px`;
      clone.style.height = `${Math.max(1, Math.round(baseHeight * zoom!))}px`;
      clone.style.cursor = "zoom-out";
    } else {
      clone.style.maxWidth = "100%";
      clone.style.maxHeight = "100%";
      clone.style.width = "";
      clone.style.height = "";
      clone.style.cursor = "zoom-in";
      viewport.scrollTo(0, 0);
    }
  };

  const currentScale = () => {
    if (zoom !== null) return zoom;
    const rendered = clone.getBoundingClientRect().width;
    return rendered > 0 && baseWidth > 0 ? rendered / baseWidth : 1;
  };

  const stepZoom = (direction: 1 | -1) => {
    const scale = currentScale();
    if (direction > 0) {
      const next = ZOOM_STEPS.find(step => step > scale + 0.01) ?? ZOOM_STEPS[ZOOM_STEPS.length - 1]!;
      applyZoom(next);
    } else {
      const prev = [...ZOOM_STEPS].reverse().find(step => step < scale - 0.01) ?? ZOOM_STEPS[0]!;
      applyZoom(prev);
    }
  };

  const toggleFitActual = () => applyZoom(zoom === null ? 1 : null);

  const close = () => {
    clearTimeout(copyTimer);
    if (!dialog.open) return;
    dialog.close();
    dialog.remove();
    if (restore instanceof HTMLElement && restore.isConnected) restore.focus({ preventScroll: true });
  };

  clone.addEventListener("click", event => {
    event.stopPropagation();
    toggleFitActual();
  });
  zoomOutBtn.addEventListener("click", () => stepZoom(-1));
  sizeBtn.addEventListener("click", toggleFitActual);
  zoomInBtn.addEventListener("click", () => stepZoom(1));
  doneBtn.addEventListener("click", close);
  dialog.addEventListener("click", event => { if (event.target === dialog) close(); });
  dialog.addEventListener("cancel", event => { event.preventDefault(); close(); });
  dialog.addEventListener("keydown", event => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.key === "+" || event.key === "=") { event.preventDefault(); stepZoom(1); }
    else if (event.key === "-" || event.key === "_") { event.preventDefault(); stepZoom(-1); }
    else if (event.key === "0") { event.preventDefault(); applyZoom(null); }
  });

  if (copyBtn) bar.append(copyBtn);
  bar.append(zoomOutBtn, sizeBtn, zoomInBtn, doneBtn);
  viewport.append(clone);
  dialog.append(bar, viewport, footer);
  document.body.append(dialog);
  applyZoom(null);
  dialog.showModal();
  sizeBtn.focus({ preventScroll: true });
  return close;
}
