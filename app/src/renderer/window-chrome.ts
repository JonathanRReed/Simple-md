import type { Settings } from "../shared/types.js";
import type { Bridge } from "./api.js";
import { animateChrome, enterPanel, exitChrome } from "./motion.js";

export function createWindowChrome(api: Pick<Bridge, "setChromeVisible"> & Partial<Pick<Bridge, "command">>) {
  const edge = document.querySelector<HTMLButtonElement>("#chrome-reveal")!;
  const isChrome = (target: EventTarget | null) => target instanceof Element && !!target.closest(".titlebar, #tabs, #folder-files, .pane-toolbar, #chrome-reveal");
  const hint = document.querySelector<HTMLElement>("#zen-hint")!;
  let hintTimer: number | undefined;
  let zen = false;
  let pointer = false;
  let revealed = false;
  const chrome = () => [...document.querySelectorAll<HTMLElement>(".titlebar, #tabs, .document-pane[data-active='true'] .pane-controls")].filter(node => !node.hidden && node.getBoundingClientRect().width > 0);
  const update = () => {
    const next = zen && (pointer || isChrome(document.activeElement));
    if (next === revealed) return;
    if (!next) for (const node of chrome()) exitChrome(node, "zen");
    revealed = next;
    document.body.dataset.chromeRevealed = String(next);
    if (next) for (const node of chrome()) animateChrome(node, [{ opacity: 0, transform: "translateY(-4px)" }, { opacity: 1, transform: "none" }]);
    api.setChromeVisible(!zen || next);
  };
  let revealTimer: number | undefined;
  const closeLayoutMenu = (menu: HTMLDetailsElement, keyboard = false) => {
    if (!keyboard) exitChrome(menu.querySelector<HTMLElement>(".layout-controls")!, "panel", "top right");
    menu.open = false;
  };
  const openLayoutMenu = () => document.querySelector<HTMLDetailsElement>(".layout-menu[open]");
  document.addEventListener("toggle", event => {
    const menu = event.target;
    if (menu instanceof HTMLDetailsElement && menu.open && menu.classList.contains("layout-menu")) enterPanel(menu.querySelector<HTMLElement>(".layout-controls")!, "top right");
  }, true);
  document.addEventListener("pointerdown", event => {
    const menu = openLayoutMenu();
    if (menu && event.target instanceof Node && !menu.contains(event.target)) closeLayoutMenu(menu);
  }, true);
  // Runs after the button's own command, and after a click on the summary that is about to close the menu.
  document.addEventListener("click", event => {
    const menu = openLayoutMenu();
    if (menu && event.target instanceof Element && event.target.closest(".layout-controls button")) closeLayoutMenu(menu, event.detail === 0);
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.isComposing || !zen || event.defaultPrevented) return;
    // Let CodeMirror Vim leave insert/visual/replace mode before Zen intercepts Escape.
    const focusedEditor = (event.target instanceof Element ? event.target : document.activeElement)?.closest<HTMLElement>(".cm-editor");
    if (focusedEditor) {
      const vimMode = focusedEditor.dataset.vimMode;
      if (vimMode && vimMode !== "normal") return;
      if (!vimMode && focusedEditor.querySelector(".cm-vimCursorLayer") && (!focusedEditor.querySelector(".cm-vimMode") || !focusedEditor.querySelector(".cm-fat-cursor"))) return;
    }
    // Popovers, Find, Go to Line, Vim panels and footnote previews get the first Escape; the next exits zen.
    if ([...document.querySelectorAll<HTMLElement>('#picker:not([hidden]), #findbar:not([hidden]), .cm-search, .cm-goto-line, .cm-gotoLine, .cm-vim-panel, .footnote-preview, .reader-options[open], .layout-menu[open], #folder-files:popover-open, dialog[open]')].some(node => node.getClientRects().length > 0)) return;
    event.preventDefault(); event.stopImmediatePropagation(); api.command?.("toggle-zen");
  }, { capture: true });
  // After the zen handler, so one Escape closes the menu and the next leaves zen.
  document.addEventListener("keydown", event => {
    const menu = openLayoutMenu();
    if (event.key !== "Escape" || event.isComposing || !menu) return;
    event.preventDefault(); event.stopImmediatePropagation();
    closeLayoutMenu(menu, true);
    menu.querySelector("summary")!.focus({ preventScroll: true });
  }, { capture: true });
  document.addEventListener("pointerover", event => {
    if (!zen) return;
    pointer = isChrome(event.target);
    clearTimeout(revealTimer);
    // A pointer that only crosses the top edge on its way to the menu bar should not flash the controls.
    if (pointer && !revealed) revealTimer = window.setTimeout(update, 80);
    else update();
  });
  document.addEventListener("focusin", update);
  document.addEventListener("focusout", () => queueMicrotask(update));
  edge.addEventListener("click", () => document.querySelector<HTMLElement>('.tab[aria-selected="true"], .pane-toolbar button')?.focus());
  return {
    configure(settings: Settings) {
      if (zen === settings.zenMode) return;
      zen = settings.zenMode;
      clearTimeout(hintTimer);
      hint.hidden = !zen;
      if (zen) {
        hint.textContent = `Press Esc or ${document.body.dataset.platform === "darwin" ? "⌘⇧J" : "Ctrl+Shift+J"} to exit`;
        hintTimer = window.setTimeout(() => { hint.hidden = true; }, 4000);
      }
      pointer = false;
      if (zen && isChrome(document.activeElement)) document.querySelector<HTMLElement>('.document-pane[data-active="true"] .scroller, .document-pane[data-active="true"] .cm-content')?.focus({ preventScroll: true });
      document.body.dataset.zen = String(zen);
      revealed = false;
      document.body.dataset.chromeRevealed = "false";
      api.setChromeVisible(!zen);
    },
  };
}
