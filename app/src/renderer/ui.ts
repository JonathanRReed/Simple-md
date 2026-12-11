import { readMatchIndex, readRegexMatches, readSearchMatches, revealReadMatch, type ReadMatch } from "./read-search.js";
import { enterPanel, exitChrome } from "./motion.js";
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

export interface ToastAction {
  label: string;
  run(): void | Promise<void>;
}

export interface ToastOptions {
  action?: ToastAction;
  duration?: number;
}

let toastTimer: number | undefined;

export function toast(message: string, options?: number | ToastOptions): void {
  const el = $("toast");
  const opts: ToastOptions = typeof options === "number" ? { duration: options } : (options ?? {});
  clearTimeout(toastTimer);
  if (opts.action) {
    const text = document.createElement("span");
    text.textContent = message;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "toast-action";
    button.textContent = opts.action.label;
    const run = opts.action.run;
    button.addEventListener("click", () => {
      clearTimeout(toastTimer);
      el.classList.remove("show", "has-action");
      void Promise.resolve(run()).catch(() => {});
    });
    el.replaceChildren(text, button);
    el.classList.add("has-action");
  } else {
    el.classList.remove("has-action");
    el.textContent = message;
  }
  el.classList.add("show");
  const minDuration = opts.action ? 5000 : 2200;
  const duration = opts.duration ?? Math.min(12_000, Math.max(minDuration, message.length * 60));
  toastTimer = window.setTimeout(() => el.classList.remove("show", "has-action"), duration);
}

export interface BannerAction {
  label: string;
  run(): void | boolean | Promise<void | boolean>;
}

/** An urgent banner interrupts a screen reader: the file on disk no longer matches the page. */
export function showBanner(message: string, actions: BannerAction[], scope: ParentNode = document, urgent = false): void {
  const el = scope.querySelector<HTMLElement>("[data-element=banner], #banner")!;
  el.setAttribute("role", urgent ? "alert" : "status");
  el.replaceChildren();
  const text = document.createElement("span");
  text.textContent = message;
  el.append(text);
  for (const a of actions) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = a.label;
    b.addEventListener("click", async () => {
      for (const button of el.querySelectorAll("button")) button.disabled = true;
      try {
        const accepted = await a.run();
        if (accepted !== false && el.contains(text)) hideBanner(scope);
      } catch {
        toast("Couldn’t apply this change.");
      } finally {
        for (const button of el.querySelectorAll("button")) button.disabled = false;
      }
    });
    el.append(b);
  }
  el.hidden = false;
}

export function hideBanner(scope: ParentNode = document): void {
  scope.querySelector<HTMLElement>("[data-element=banner], #banner")!.hidden = true;
}

export interface PickerItem {
  label: string;
  /** Tooltip for a file row. Open Quickly passes the full path, since the row shows a shortened one. */
  title?: string;
  hint?: string;
  /** The hint is a keyboard shortcut, drawn as a keycap. */
  keys?: boolean;
  depth?: number;
  current?: boolean;
  copy?(): void;
  labelIndices?: readonly number[];
  parent?: string;
  parentIndices?: readonly number[];
  run(otherPane?: boolean, keyboard?: boolean): void;
}

/** In-order subsequence match, scored so tighter and earlier matches rank first. */
function score(query: string, text: string): number {
  if (!query) return 1;
  const q = query.toLowerCase();
  const t = text.toLowerCase();
  const direct = t.indexOf(q);
  if (direct >= 0) return 1000 - direct;
  let ti = 0;
  let total = 0;
  let last = -1;
  for (const ch of q) {
    const at = t.indexOf(ch, ti);
    if (at < 0) return 0;
    total += at - last === 1 ? 4 : 1;
    last = at;
    ti = at + 1;
  }
  return total;
}

let closePicker: ((animate?: boolean) => void) | undefined;
let pickerOpen = false;
export const isPickerOpen = () => pickerOpen;

export interface PickerSearch {
  initialQuery?: string;
  scope: "repo" | "everywhere";
  searching?: boolean;
  toggleScope(): "repo" | "everywhere";
  search(query: string, update: (items: PickerItem[], searching?: boolean) => void): void;
}
export function openPicker(placeholder: string, items: PickerItem[], onClose: () => void, search?: PickerSearch): (next: PickerItem[]) => void {
  const mac = document.body.dataset.platform === "darwin";
  const copyShortcut = mac ? "Command+Shift+C" : "Control+Shift+C";
  const replacing = pickerOpen;
  closePicker?.(false);
  const root = $("picker");
  const input = $<HTMLInputElement>("picker-input");
  const list = $("picker-list");
  const card = root.querySelector<HTMLElement>(".picker-card")!;
  const background = [...document.body.children].filter((element): element is HTMLElement =>
    element instanceof HTMLElement && element !== root && element.id !== "toast" && !element.inert);
  let shown: PickerItem[] = items;
  let active = Math.max(0, items.findIndex(item => item.current));
  let closed = false;
  let generation = 0;
  let searching = Boolean(search?.searching);
  const scopes = document.createElement("button");
  scopes.type = "button"; scopes.className = "picker-scope";
  const setScope = (scope: "repo" | "everywhere") => {
    scopes.textContent = scope === "repo" ? "This repo" : "Everywhere";
    scopes.setAttribute("aria-label", `Search scope: ${scopes.textContent}`);
  };
  if (search) {
    setScope(search.scope);
    scopes.title = "Switch search scope";
    input.after(scopes);
  }
  function toggleScope(): void { if (search) { setScope(search.toggleScope()); render(); } }
  scopes.addEventListener("click", toggleScope);

  const close = (animate = true) => {
    if (animate) exitChrome(card);
    closed = true; generation++; scopes.remove();
    closePicker = undefined;
    pickerOpen = false;
    root.hidden = true; input.setAttribute("aria-expanded", "false");
    input.removeEventListener("input", render);
    root.removeEventListener("keydown", onKey);
    root.removeEventListener("mousedown", onBackdrop);
    for (const element of background) element.inert = false;
    onClose();
  };

  function render(): void {
    const q = input.value.trim();
    if (search) {
      const request = ++generation;
      active = 0;
      let replied = false;
      search.search(q, (next, stillSearching) => {
        replied = true;
        if (!closed && generation === request) {
          shown = next;
          searching = stillSearching ?? Boolean(search.searching);
          active = Math.min(active, Math.max(0, next.length - 1));
          paint();
        }
      });
      if (!replied && !closed && generation === request && search.searching) {
        searching = true;
        paint();
      }
      return;
    }
    searching = false;
    shown = q
      ? items
          .map((item) => ({ item, s: score(q, `${item.label} ${item.hint ?? ""}`) }))
          .filter((x) => x.s > 0)
          .sort((a, b) => b.s - a.s)
          .map((x) => x.item)
      : items;
    active = Math.min(active, Math.max(0, shown.length - 1));
    paint();
  }
  function highlight(text: string, indices: readonly number[] = []): DocumentFragment {
    const fragment = document.createDocumentFragment();
    const matches = new Set(indices);
    let start = 0;
    while (start < text.length) {
      const matched = matches.has(start);
      let end = start + 1;
      while (end < text.length && matches.has(end) === matched) end++;
      if (matched) { const mark = document.createElement("mark"); mark.textContent = text.slice(start, end); fragment.append(mark); }
      else fragment.append(document.createTextNode(text.slice(start, end)));
      start = end;
    }
    return fragment;
  }
  function paint(): void {
    list.replaceChildren(
      ...shown.map((item, i) => {
        const li = document.createElement("li");
        li.id = `picker-opt-${i}`;
        li.setAttribute("role", "option");
        if (item.current) li.setAttribute("aria-current", "location");
        if (item.copy) {
          li.setAttribute("aria-keyshortcuts", mac ? "Meta+Shift+C" : copyShortcut);
          li.title = `${copyShortcut} to copy heading link`;
        }
        li.setAttribute("aria-selected", String(i === active));
        li.style.paddingInlineStart = `${14 + (item.depth ?? 0) * 14}px`;
        const label = document.createElement("span");
        label.append(highlight(item.label, item.labelIndices));
        li.append(label);
        if (item.parent !== undefined) {
          li.classList.add("picker-file");
          li.title = item.title ?? item.parent + "/" + item.label;
          li.setAttribute("aria-label", `${item.label}, ${item.parent}`);
          const parent = document.createElement("span"); parent.className = "picker-parent";
          const text = item.parent;
          // A bounded middle truncation preserves both ends and their highlight indices.
          const omitted = Math.max(0, text.length - 66);
          if (omitted) {
            parent.append(highlight(text.slice(0, 30), item.parentIndices));
            parent.append("…");
            const start = text.length - 36;
            parent.append(highlight(text.slice(start), item.parentIndices?.filter(i => i >= start).map(i => i - start)));
          } else parent.append(highlight(text, item.parentIndices));
          li.append(parent);
        }
        if (item.hint) {
          const hint = document.createElement(item.keys ? "kbd" : "span");
          hint.className = "picker-hint";
          hint.textContent = item.hint;
          li.append(hint);
        }
        li.addEventListener("mousemove", () => {
          active = i;
          mark();
        });
        li.addEventListener("click", () => choose(i));
        return li;
      }),
    );
    const q = input.value.trim();
    if (searching) {
      const status = document.createElement("li");
      status.className = "picker-hint";
      status.textContent = "Searching…";
      status.setAttribute("role", "status");
      list.append(status);
    } else if (!shown.length) {
      const empty = document.createElement("li");
      empty.textContent = q
        ? (search ? `No files matching “${q}”` : `No matches for “${q}”`)
        : (search ? "No matching files" : "No matches");
      empty.setAttribute("role", "status");
      list.append(empty);
    }
    input.setAttribute("aria-activedescendant", shown.length ? `picker-opt-${active}` : "");
    list.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
  }

  function mark(): void {
    list.querySelectorAll('li[role="option"]').forEach((li, i) => li.setAttribute("aria-selected", String(i === active)));
    input.setAttribute("aria-activedescendant", shown.length ? `picker-opt-${active}` : "");
  }

  function choose(i: number, otherPane = false, keyboard = false): void {
    const item = shown[i];
    if (!item) return;
    close(!keyboard);
    item.run(otherPane, keyboard);
  }

  function onKey(e: KeyboardEvent): void {
    if (e.isComposing || e.keyCode === 229) return;
    if (e.key === "Tab") {
      e.preventDefault();
      (search && document.activeElement === input ? scopes : input).focus();
      return;
    }
    if (e.key === "Escape") {
      e.preventDefault(); e.stopPropagation();
      close(false);
      return;
    }
    if (e.target === scopes) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        if (!e.repeat) scopes.click();
        return;
      }
      if (!e.metaKey && !e.ctrlKey && !e.altKey && (e.key.length === 1 || e.key === "Backspace")) {
        e.preventDefault();
        input.focus();
        input.value = e.key === "Backspace" ? input.value.slice(0, -1) : input.value + e.key;
        input.setSelectionRange(input.value.length, input.value.length);
        render();
        return;
      }
      return;
    }
    if (e.target !== input) return;
    const copyModifier = mac ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey;
    if (copyModifier && e.shiftKey && !e.altKey && e.key.toLowerCase() === "c" && shown[active]?.copy) {
      e.preventDefault();
      shown[active]?.copy?.();
      return;
    }
    if (e.key === "ArrowDown" || (e.ctrlKey && e.key === "n")) {
      e.preventDefault();
      if (shown.length) active = (active + 1) % shown.length;
      mark();
      list.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "ArrowUp" || (e.ctrlKey && e.key === "p")) {
      e.preventDefault();
      if (shown.length) active = (active - 1 + shown.length) % shown.length;
      mark();
      list.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      e.preventDefault();
      choose(active, mac ? e.metaKey : e.ctrlKey, true);
    }
  }

  function onBackdrop(e: MouseEvent): void {
    if (e.target === root) close();
  }

  closePicker = close;
  pickerOpen = true;
  input.value = search?.initialQuery ?? "";
  if (search) input.maxLength = 256;
  else input.removeAttribute("maxlength");
  input.placeholder = placeholder;
  input.setAttribute("aria-label", placeholder);
  input.setAttribute("aria-expanded", "true");
  root.hidden = false;
  card.setAttribute("role", "dialog");
  card.setAttribute("aria-modal", "true");
  card.setAttribute("aria-label", placeholder);
  for (const element of background) element.inert = true;
  if (!replacing) enterPanel(card);
  input.addEventListener("input", render);
  root.addEventListener("keydown", onKey);
  root.addEventListener("mousedown", onBackdrop);
  render();
  input.focus();
  return next => { if (!closed) { items = next; render(); } };
}

let closeFind: (() => void) | undefined;
let findOpen = false;
let moveFind: ((backwards: boolean) => void) | undefined;
let lastMatch: { scope: HTMLElement; documentId?: number; key: string; match: ReadMatch } | undefined;
let cancelClosedSearch: (() => void) | undefined;
const findOption = (id: string) => $(id).getAttribute("aria-pressed") === "true";
const findKey = (query: string) => JSON.stringify([query, findOption("find-case"), findOption("find-regex")]);
const findOptionStorageKey = (id: string) => `simplemd:${id}`;

function restoreFindOptions(): void {
  for (const id of ["find-case", "find-regex"]) {
    try {
      const saved = localStorage.getItem(findOptionStorageKey(id));
      if (saved === "true" || saved === "false") $(id).setAttribute("aria-pressed", saved);
    } catch {}
  }
}

function searchRead(scope: HTMLElement, query: string, done: (matches: ReadMatch[], highlights?: Highlight) => void, failed: (message: string) => void, cancelOnUpdate = false): (() => void) | undefined {
  const matchCase = findOption("find-case");
  if (!query || !findOption("find-regex")) {
    done(readSearchMatches(scope, query, matchCase));
    return;
  }
  const controller = new AbortController();
  // The open bar owns its own observer so it can start a fresh search after a render.
  const observer = cancelOnUpdate ? new MutationObserver(() => controller.abort()) : undefined;
  observer?.observe(scope, { subtree: true, childList: true, characterData: true });
  const current = () => {
    const changed = observer?.takeRecords().length;
    observer?.disconnect();
    return !changed && !controller.signal.aborted && scope.isConnected;
  };
  void readRegexMatches(scope, query, matchCase, controller.signal).then(
    ({ matches, highlights }) => { if (current()) done(matches, highlights); },
    error => { if (current()) failed(String(error.message)); },
  );
  return () => { observer?.disconnect(); controller.abort(); };
}

export function moveReadFind(scope: HTMLElement, backwards: boolean, documentId: number): void {
  if (moveFind) { moveFind(backwards); return; }
  const query = $<HTMLInputElement>("find-input").value;
  if (!query) return;
  const key = findKey(query);
  cancelClosedSearch?.();
  cancelClosedSearch = searchRead(scope, query, matches => {
    const previous = lastMatch?.scope === scope && lastMatch.documentId === documentId && lastMatch.key === key ? lastMatch.match : undefined;
    const index = readMatchIndex(matches, previous);
    const match = (index < 0 ? (backwards ? matches.at(-1) : matches[0]) : matches[(index + (backwards ? -1 : 1) + matches.length) % matches.length]);
    if (!match) { CSS.highlights.delete("read-current"); return; }
    lastMatch = { scope, documentId, key, match };
    CSS.highlights.set("read-current", new Highlight(match.range));
    revealReadMatch(scope, match.range);
  }, toast, true);
}
export const isFindOpen = () => findOpen;

export function closeReadFind(): void {
  closeFind?.();
  cancelClosedSearch?.();
  cancelClosedSearch = undefined;
  CSS.highlights.delete("read-current");
}

export function closeOverlays(): void {
  closePicker?.();
  closeReadFind();
  lastMatch = undefined;
}

export function openReadFind(scope: HTMLElement, onClose: () => void, text = "", documentId?: number): void {
  closeReadFind();
  restoreFindOptions();
  const restoreFocus = document.activeElement instanceof HTMLElement ? document.activeElement : undefined;
  const bar = $("findbar");
  const home = bar.parentElement!;
  const pane = scope.closest<HTMLElement>(".document-pane");
  if (pane) pane.append(bar);
  const input = $<HTMLInputElement>("find-input");
  const count = $("find-count");
  const toggles = [$<HTMLButtonElement>("find-case"), $<HTMLButtonElement>("find-regex")];
  const previous = $<HTMLButtonElement>("find-previous");
  const next = $<HTMLButtonElement>("find-next");
  const closeButton = $("find-close");
  if (text) input.value = text;
  let matches: ReadMatch[] = [];
  let highlights = new Highlight();
  let refreshFrame = 0;
  let current = 0;
  let cancelSearch: (() => void) | undefined;
  let searchingTimer: number | undefined;
  let pendingMove: boolean | undefined;
  findOpen = true;
  bar.hidden = false;

  function firstVisibleMatchIndex(found: ReadMatch[]): number {
    if (!found.length) return 0;
    const scroller = scope.closest<HTMLElement>(".scroller");
    if (!scroller || scroller.scrollTop <= 1) return 0;
    const top = scroller.getBoundingClientRect().top;
    const visible = found.findIndex(match => match.range.getBoundingClientRect().bottom >= top);
    return visible >= 0 ? visible : 0;
  }

  function setMatches(found: ReadMatch[], prepared?: Highlight): void {
    matches = found;
    highlights = prepared ?? new Highlight();
    if (!prepared) for (const match of found) highlights.add(match.range);
  }
  function paint(scroll = true, status?: string): void {
    CSS.highlights.set("read-matches", highlights);
    const match = matches[current];
    CSS.highlights.set("read-current", new Highlight(...(match ? [match.range] : [])));
    count.textContent = status ?? (input.value ? `${match ? current + 1 : 0} of ${matches.length}` : "");
    previous.disabled = next.disabled = !matches.length;
    lastMatch = match ? { scope, documentId, key: findKey(input.value), match } : undefined;
    if (match && scroll) revealReadMatch(scope, match.range);
  }
  function clearSearchingTimer(): void {
    clearTimeout(searchingTimer);
    searchingTimer = undefined;
  }
  function refresh(reset: boolean, remembered = reset ? undefined : matches[current]): void {
    cancelAnimationFrame(refreshFrame);
    refreshFrame = 0;
    clearSearchingTimer();
    cancelSearch?.();
    if (reset) pendingMove = undefined;
    input.removeAttribute("aria-invalid");
    if (input.value && findOption("find-regex")) {
      if (reset) { setMatches([]); paint(false); }
      previous.disabled = next.disabled = true;
      searchingTimer = window.setTimeout(() => {
        searchingTimer = undefined;
        if (cancelSearch) count.textContent = "Searching…";
      }, 150);
    }
    cancelSearch = searchRead(scope, input.value, (found, prepared) => {
      cancelSearch = undefined;
      clearSearchingTimer();
      setMatches(found, prepared);
      const index = readMatchIndex(matches, remembered);
      current = index >= 0 ? index : reset ? firstVisibleMatchIndex(matches) : Math.min(current, Math.max(0, matches.length - 1));
      if (pendingMove !== undefined && matches.length) {
        const backwards = pendingMove;
        pendingMove = undefined;
        current = (current + (backwards ? -1 : 1) + matches.length) % matches.length;
        paint(true);
        return;
      }
      pendingMove = undefined;
      paint(reset && index < 0);
    }, message => {
      cancelSearch = undefined;
      clearSearchingTimer();
      pendingMove = undefined;
      setMatches([]);
      input.setAttribute("aria-invalid", "true");
      paint(false, message);
    });
  }
  function search(): void { refresh(true); }
  function toggle(event: Event): void {
    const control = event.currentTarget as HTMLButtonElement;
    const pressed = String(control.getAttribute("aria-pressed") !== "true");
    control.setAttribute("aria-pressed", pressed);
    try { localStorage.setItem(findOptionStorageKey(control.id), pressed); } catch {}
    search();
  }
  function move(backwards = false): void {
    if (refreshFrame || observer.takeRecords().length) refresh(false);
    if (cancelSearch) { pendingMove = backwards; return; }
    current = (current + (backwards ? -1 : 1) + matches.length) % (matches.length || 1);
    paint();
  }
  const observer = new MutationObserver(() => {
    cancelSearch?.();
    if (!refreshFrame) refreshFrame = requestAnimationFrame(() => refresh(false));
  });
  observer.observe(scope, { subtree: true, childList: true, characterData: true });
  const close = () => {
    const restore = bar.contains(document.activeElement);
    closeFind = undefined;
    moveFind = undefined;
    findOpen = false;
    bar.hidden = true;
    home.append(bar);
    observer.disconnect();
    cancelAnimationFrame(refreshFrame);
    clearSearchingTimer();
    pendingMove = undefined;
    cancelSearch?.();
    bar.removeEventListener("keydown", onKey);
    for (const control of toggles) control.removeEventListener("click", toggle);
    input.removeEventListener("input", search);
    previous.removeEventListener("click", backwards);
    next.removeEventListener("click", forwards);
    closeButton.removeEventListener("click", close);
    CSS.highlights.delete("read-matches");
    CSS.highlights.delete("read-current");
    if (restore) {
      if (restoreFocus?.isConnected) restoreFocus.focus({ preventScroll: true });
      if (!restoreFocus || document.activeElement !== restoreFocus) onClose();
    }
  };
  function onKey(e: KeyboardEvent): void {
    if (e.isComposing || e.keyCode === 229) return;
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
    else if (e.key === "Enter" && e.target === input) { e.preventDefault(); move(e.shiftKey); }
  }
  const backwards = () => move(true);
  const forwards = () => move();
  bar.addEventListener("keydown", onKey);
  for (const control of toggles) control.addEventListener("click", toggle);
  input.addEventListener("input", search);
  previous.addEventListener("click", backwards);
  next.addEventListener("click", forwards);
  closeButton.addEventListener("click", close);
  closeFind = close;
  moveFind = move;
  const remembered = lastMatch?.scope === scope && lastMatch.documentId === documentId && lastMatch.key === findKey(input.value) ? lastMatch.match : undefined;
  refresh(true, remembered);
  input.focus();
  input.select();
}
