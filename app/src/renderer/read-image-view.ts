export function showReadImage(image: HTMLImageElement, scroller: HTMLElement): (() => void) | undefined {
  if (!image.complete || !image.naturalWidth || !image.getClientRects().length) return;
  const { naturalWidth: width, naturalHeight: height } = image;
  const { scrollTop, scrollLeft } = scroller;
  const restore = document.activeElement;
  const dialog = document.createElement("dialog");
  dialog.className = "read-image-view";
  dialog.setAttribute("aria-label", image.alt ? `View image: ${image.alt}` : "View image");

  // Paint from the loaded resource. Reusing its URL could reselect a picture source or fetch again.
  const canvas = document.createElement("canvas");
  const scale = Math.min(1, 16384 / width, 16384 / height, Math.sqrt(16_777_216 / (width * height)));
  canvas.width = Math.max(1, Math.round(width * scale));
  canvas.height = Math.max(1, Math.round(height * scale));
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", image.alt || "Image");
  const pixels = canvas.getContext("2d");
  if (!pixels) return;
  pixels.drawImage(image, 0, 0, canvas.width, canvas.height);

  const viewport = document.createElement("div");
  viewport.tabIndex = 0;
  viewport.setAttribute("aria-label", "Image viewport");
  viewport.append(canvas);
  const bar = document.createElement("header");
  const size = document.createElement("button");
  size.textContent = "Actual size";
  size.setAttribute("aria-pressed", "false");
  size.addEventListener("click", () => {
    const actual = dialog.classList.toggle("actual-size");
    size.setAttribute("aria-pressed", String(actual));
    viewport.scrollTo(0, 0);
  });
  const done = document.createElement("button");
  done.textContent = "Close";
  const close = () => {
    if (!dialog.open) return;
    dialog.close();
    dialog.remove();
    canvas.width = canvas.height = 0;
    if (restore instanceof HTMLElement && restore.isConnected) restore.focus({ preventScroll: true });
    scroller.scrollTo({ top: scrollTop, left: scrollLeft, behavior: "instant" });
  };
  done.addEventListener("click", close);
  dialog.addEventListener("cancel", event => { event.preventDefault(); close(); });
  bar.append(size, done);
  dialog.append(bar, viewport);
  document.body.append(dialog);
  dialog.showModal();
  size.focus({ preventScroll: true });
  return close;
}
