import { hasOtherFiles, locateFile, stepFile, type FolderFile, type FolderListing } from "../shared/folder-files.js";
import { splitTabLabel } from "../shared/tab-labels.js";
import type { DocumentId, Settings } from "../shared/types.js";
import type { Bridge } from "./api.js";
import { toast } from "./ui.js";

const parentOf = (file: string) => file.slice(0, Math.max(file.lastIndexOf("/"), file.lastIndexOf("\\")) + 1);
const nameOf = (file: string) => file.slice(parentOf(file).length);

/**
 * The files beside the active document. With the tab sidebar shown, it is a section under the tabs.
 * Otherwise the same element is a menu behind a toolbar button.
 */
export function createFolderFiles(panel: HTMLElement, api: Pick<Bridge, "setSettings"> & Required<Pick<Bridge, "folderFiles">> & Partial<Pick<Bridge, "command">>, host: {
  open(file: string, newTab: boolean): Promise<void>;
  focusDocument(): void;
  openQuickly?(): void;
}) {
  let settings: Settings | undefined;
  let documentId: DocumentId | undefined;
  let file: string | null = null;
  let listing: FolderListing | null = null;
  /** The folder the listing came from, so another folder's files are never shown for this document. */
  let listed = "";
  let asked = "";
  let sequence = 0;
  let stepping = false;
  let revealed: string | undefined;

  const heading = document.createElement("button");
  heading.type = "button"; heading.className = "folder-heading";
  const headingName = document.createElement("span"); headingName.className = "folder-name";
  const chevron = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  for (const [key, value] of Object.entries({ viewBox: "0 0 10 10", width: "10", height: "10", "aria-hidden": "true" })) chevron.setAttribute(key, value);
  const stroke = document.createElementNS("http://www.w3.org/2000/svg", "path");
  stroke.setAttribute("d", "m2 3.5 3 3 3-3");
  chevron.append(stroke);
  const count = document.createElement("span"); count.className = "folder-count"; count.setAttribute("aria-hidden", "true");
  heading.append(headingName, chevron, count);
  const title = document.createElement("p"); title.className = "folder-title"; title.setAttribute("aria-hidden", "true");
  const list = document.createElement("ul"); list.className = "folder-list"; list.id = "folder-list";
  const more = document.createElement("p"); more.className = "folder-more";
  heading.setAttribute("aria-controls", list.id);
  panel.append(heading, title, list, more);

  const inline = () => !!settings && settings.tabStyle === "sidebar" && !settings.sidebarCollapsed && !settings.zenMode;
  const shown = () => !!settings?.folderFiles && !!file && !!listing && listed === parentOf(file) && hasOtherFiles(listing, nameOf(file));
  const open = () => panel.matches(":popover-open");
  const rows = () => [...list.querySelectorAll<HTMLButtonElement>("button")];
  const currentRow = () => list.querySelector<HTMLButtonElement>("[aria-current]") ?? rows()[0];

  function makeRow(entry: FolderFile): HTMLLIElement {
    const item = document.createElement("li");
    const row = document.createElement("button");
    row.type = "button"; row.className = "folder-file"; row.dataset.path = entry.path; row.title = entry.path;
    row.setAttribute("aria-label", entry.name);
    const [start, end] = splitTabLabel(entry.name);
    const head = document.createElement("span"); head.className = "tab-name-start"; head.textContent = start;
    const tail = document.createElement("span"); tail.className = "tab-name-end"; tail.textContent = end;
    const name = document.createElement("span"); name.className = "tab-name"; name.append(head, tail);
    row.append(name);
    item.append(row);
    return item;
  }

  function paint(): void {
    const visible = shown();
    const section = inline();
    if (visible) document.body.dataset.folderFiles = section ? "inline" : "popover";
    else delete document.body.dataset.folderFiles;
    document.body.toggleAttribute("data-folder-collapsed", !!settings?.folderFilesCollapsed);
    const focused = panel.contains(document.activeElement);
    if (section) {
      panel.removeAttribute("popover");
      panel.hidden = !visible;
    } else {
      if (!panel.hasAttribute("popover")) panel.setAttribute("popover", "auto");
      panel.hidden = false;
      if (!visible && open()) panel.hidePopover();
    }
    if (!visible) {
      if (focused) host.focusDocument();
      return;
    }
    const current = locateFile(listing!.files, nameOf(file!));
    panel.setAttribute("aria-label", `Files in ${listing!.folder}`);
    headingName.textContent = title.textContent = listing!.folder;
    heading.title = `Files in ${listed}`;
    heading.hidden = !section; title.hidden = section;
    const collapsed = section && settings!.folderFilesCollapsed;
    heading.setAttribute("aria-expanded", String(!collapsed));
    heading.setAttribute("aria-label", `Files in ${listing!.folder}, ${listing!.files.length + listing!.more}`);
    count.textContent = collapsed ? String(listing!.files.length + listing!.more) : "";
    list.hidden = collapsed;
    more.hidden = collapsed || !listing!.more;
    if (listing!.more) {
      const action = document.createElement("button");
      action.type = "button";
      action.className = "folder-more-action";
      action.textContent = "Open Quickly";
      action.addEventListener("click", () => {
        if (open()) panel.hidePopover();
        if (host.openQuickly) host.openQuickly();
        else (api.command ?? window.simplemd?.command)?.("open-quickly");
      });
      more.replaceChildren(`${listing!.more.toLocaleString()} more. Try `, action, ".");
    } else {
      more.replaceChildren();
    }
    // Rows are kept by path, so a refresh never moves keyboard focus.
    const known = new Map(rows().map(row => [row.dataset.path!, row.parentElement as HTMLLIElement]));
    listing!.files.forEach((entry, index) => {
      const item = known.get(entry.path) ?? makeRow(entry);
      known.delete(entry.path);
      if (list.children[index] !== item) list.insertBefore(item, list.children[index] ?? null);
    });
    const lostFocus = [...known.values()].some(item => item.contains(document.activeElement));
    for (const item of known.values()) item.remove();
    const focusedRow = rows().find(row => row === document.activeElement);
    rows().forEach((row, index) => {
      const here = current.listed && index === current.at;
      if (here) row.setAttribute("aria-current", "page"); else row.removeAttribute("aria-current");
    });
    const tabStop = focusedRow ?? currentRow();
    for (const row of rows()) row.tabIndex = row === tabStop ? 0 : -1;
    if (lostFocus) tabStop?.focus({ preventScroll: true });
    // A long list scrolls to the current file when it changes. A refresh leaves the scroll alone.
    const here = section && !collapsed ? list.querySelector<HTMLElement>("[aria-current]") : null;
    if (here && here.dataset.path !== revealed) here.scrollIntoView({ block: "nearest" });
    revealed = here?.dataset.path;
  }

  // The tabs above can grow after the list has scrolled, as when a new tab's row is drawn.
  new ResizeObserver(() => { if (revealed) currentRow()?.scrollIntoView({ block: "nearest" }); }).observe(list);

  async function refresh(): Promise<void> {
    if (documentId === undefined || !file || !settings?.folderFiles) return;
    const request = ++sequence, folder = parentOf(file);
    const next = await api.folderFiles(documentId).catch(() => null);
    if (request !== sequence) return;
    // A folder that cannot be read just now keeps the list it had.
    if (!next && listed === folder) return;
    listing = next; listed = folder;
    paint();
  }

  function choose(path: string, newTab: boolean): void {
    const here = !!file && list.querySelector<HTMLElement>("[aria-current]")?.dataset.path === path;
    if (open()) { panel.hidePopover(); host.focusDocument(); }
    if (!here) void host.open(path, newTab);
  }

  const rowOf = (event: Event) => event.target instanceof Element ? event.target.closest<HTMLButtonElement>(".folder-file") : null;
  // A pointer click leaves focus in the document. Keyboard focus is moved only by keys.
  list.addEventListener("mousedown", event => { if (rowOf(event) && !open()) event.preventDefault(); });
  list.addEventListener("click", event => { const row = rowOf(event); if (row) choose(row.dataset.path!, event.metaKey || event.ctrlKey); });
  list.addEventListener("auxclick", event => {
    const row = rowOf(event);
    if (row && event.button === 1) { event.preventDefault(); choose(row.dataset.path!, true); }
  });
  list.addEventListener("keydown", event => {
    const row = rowOf(event);
    if (!row) return;
    const all = rows(), index = all.indexOf(row);
    const next = event.key === "ArrowDown" ? index + 1 : event.key === "ArrowUp" ? index - 1
      : event.key === "Home" ? 0 : event.key === "End" ? all.length - 1 : undefined;
    if (next === undefined) return;
    event.preventDefault();
    const target = all[Math.max(0, Math.min(all.length - 1, next))]!;
    for (const other of all) other.tabIndex = other === target ? 0 : -1;
    target.focus();
  });
  panel.addEventListener("keydown", event => {
    if (event.key === "Escape" && inline()) { event.preventDefault(); host.focusDocument(); }
  });
  heading.addEventListener("click", () => {
    if (!settings) return;
    const previous = settings.folderFilesCollapsed;
    const next = !previous;
    settings = { ...settings, folderFilesCollapsed: next };
    paint();
    void api.setSettings({ folderFilesCollapsed: next }).catch(() => {
      if (settings && settings.folderFilesCollapsed === next) {
        settings = { ...settings, folderFilesCollapsed: previous };
        paint();
      }
    });
  });
  panel.addEventListener("toggle", event => {
    if ((event as ToggleEvent).newState !== "open") return;
    const row = currentRow();
    row?.scrollIntoView({ block: "center" });
    row?.focus({ preventScroll: true });
    void refresh();
  });
  window.addEventListener("focus", () => void refresh());

  return {
    configure(next: Settings): void {
      if (settings === next) return;
      const enabled = next.folderFiles && settings?.folderFiles === false;
      settings = next;
      if (enabled) asked = "";
      paint();
    },
    /** Follows the active document. The folder is read only once the document has painted. */
    show(id: DocumentId | undefined, path: string | null, painted: boolean): void {
      const changed = documentId !== id || file !== path;
      documentId = id; file = path;
      if (!path) { sequence++; listing = null; listed = asked = ""; }
      const key = `${id}:${path}`;
      if (changed) paint();
      if (painted && path && key !== asked) { asked = key; void refresh(); }
    },
    changed(id: DocumentId): void { if (id === documentId) void refresh(); },
    /** The other files, for the command palette. */
    others(): FolderFile[] {
      if (!shown()) return [];
      const current = locateFile(listing!.files, nameOf(file!));
      return listing!.files.filter((_, index) => !current.listed || index !== current.at);
    },
    async step(delta: 1 | -1): Promise<void> {
      if (stepping) return;
      stepping = true;
      try {
        await refresh();
        const target = file && listing && listed === parentOf(file) ? stepFile(listing, nameOf(file), delta) : undefined;
        if (target) await host.open(target.path, false);
        else toast(listing?.more && listed ? "That’s the end of this list." : "No other Markdown files in this folder.");
      } finally { stepping = false; }
    },
    async reveal(): Promise<void> {
      await refresh();
      if (!shown()) { toast("No other Markdown files in this folder."); return; }
      if (!inline()) { if (!open()) panel.showPopover(); return; }
      if (settings!.folderFilesCollapsed) { await api.setSettings({ folderFilesCollapsed: false }); paint(); }
      const row = currentRow();
      row?.scrollIntoView({ block: "nearest" });
      row?.focus({ preventScroll: true });
    },
  };
}
export type FolderFiles = ReturnType<typeof createFolderFiles>;
