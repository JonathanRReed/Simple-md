import { showConflictComparison } from "../../src/renderer/conflict-comparison";
import { createFolderFiles } from "../../src/renderer/folder-files";
import { createTabBar } from "../../src/renderer/tab-bar";
import { closeOverlays, openPicker, openReadFind, toast } from "../../src/renderer/ui";
import { createWelcome } from "../../src/renderer/welcome";
import { DEFAULT_SETTINGS, makeDocumentId } from "../../src/shared/types";
import type { SettingsSnapshot } from "../../src/shared/settings-window";

function assert(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
const paint = () => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())));

export async function runBatch(input: { html: string; css: string; settingsHtml: string }) {
  const store = new Map<string, string>();
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    value: {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => { store.set(key, String(value)); },
      removeItem: (key: string) => { store.delete(key); },
      clear: () => { store.clear(); },
    },
  });
  document.body.innerHTML = new DOMParser().parseFromString(input.html, "text/html").body.innerHTML;
  const style = document.createElement("style");
  style.textContent = input.css;
  document.head.append(style);
  document.body.dataset.platform = "darwin";

  // 1. Toast with action button + backward-compatible plain toast
  let undone = 0;
  toast("Replaced with disk version.", { action: { label: "Undo", run: () => { undone++; } }, duration: 6000 });
  const toastEl = document.querySelector<HTMLElement>("#toast")!;
  const toastBtn = toastEl.querySelector<HTMLButtonElement>(".toast-action")!;
  assert(toastEl.classList.contains("show") && toastEl.classList.contains("has-action") && toastBtn.textContent === "Undo", "Action toast did not render");
  toastBtn.click();
  assert(undone === 1 && !toastEl.classList.contains("show"), "Action toast did not run and hide");
  toast("Saved.");
  assert(toastEl.textContent === "Saved." && !toastEl.classList.contains("has-action"), "Plain toast broke textContent");

  // 2. Conflict comparison: Close label, Next/Prev diff, word diffs, backdrop close, cancel stays open
  let cancelCount = 0;
  const local = "Intro\nAlpha beta gamma\nMiddle\nSecond local line\n";
  const disk = "Intro\nAlpha delta gamma\nMiddle\nSecond disk line\n";
  showConflictComparison(local, disk, [
    { label: "Merge non-overlapping changes", variant: "merge", run: () => true },
    { label: "Use disk version", run: () => true },
    { label: "Keep mine", run: () => true },
    { label: "Save mine as…", run: async () => { cancelCount++; return false; } },
  ]);
  await paint();
  const dialog = document.querySelector<HTMLDialogElement>(".conflict-comparison")!;
  assert(dialog.open, "Comparison dialog did not open");
  assert(dialog.querySelector<HTMLButtonElement>('footer button[data-variant="merge"]')?.textContent === "Merge non-overlapping changes", "Merge variant button missing data-variant=merge");
  assert(dialog.querySelector("header button:last-child")?.textContent === "Close", "Close button was not renamed");
  const pres = dialog.querySelectorAll<HTMLPreElement>("pre");
  assert(pres[0]!.textContent === local && pres[1]!.textContent === disk, "Word diffs altered exact textContent");
  assert(pres[0]!.querySelector(".differs-local .diff-word")?.textContent === "beta", "Local word diff missing");
  assert(pres[1]!.querySelector(".differs-disk .diff-word")?.textContent === "delta", "Disk word diff missing");
  const summary = dialog.querySelector<HTMLElement>(".conflict-summary")!;
  assert(summary.textContent === "1 of 2 differences", `Unexpected diff summary: ${summary.textContent}`);
  dialog.querySelector<HTMLButtonElement>('button[aria-label="Next difference"]')!.click();
  assert(summary.textContent === "2 of 2 differences", "Next diff did not advance");
  const saveAs = [...dialog.querySelectorAll<HTMLButtonElement>("footer button")].find(b => b.textContent === "Save mine as…")!;
  saveAs.click();
  await paint();
  assert(cancelCount === 1 && dialog.open && !saveAs.disabled, "Canceled Save mine as… closed dialog or left buttons disabled");
  dialog.dispatchEvent(new MouseEvent("click", { clientX: -10, clientY: -10, bubbles: true }));
  assert(!dialog.isConnected, "Backdrop click did not close comparison dialog");

  // 2b. Hunk-aligned proportional scroll sync keeps shared lines aligned across a large insertion
  const headLines = Array.from({ length: 12 }, (_, i) => `Shared head ${i}`).join("\n") + "\n";
  const addedDisk = Array.from({ length: 140 }, (_, i) => `Disk insertion ${i}`).join("\n") + "\n";
  const tailLines = Array.from({ length: 60 }, (_, i) => `Shared tail ${i}`).join("\n") + "\n";
  const closeSync = showConflictComparison(headLines + tailLines, headLines + addedDisk + tailLines);
  await paint();
  const syncPres = document.querySelectorAll<HTMLPreElement>(".conflict-comparison pre");
  assert(syncPres[0]!.textContent === headLines + tailLines && syncPres[1]!.textContent === headLines + addedDisk + tailLines, "Diff anchors altered exact textContent");
  syncPres[1]!.dispatchEvent(new WheelEvent("wheel"));
  // Scroll disk 100px into the shared head (above the 140-line insertion). Naive ratio would put local near ~30px.
  syncPres[1]!.scrollTop = 100;
  syncPres[1]!.dispatchEvent(new Event("scroll"));
  await paint();
  assert(Math.abs(syncPres[0]!.scrollTop - 100) <= 4, `Hunk-aligned scroll sync drifted in shared head: local=${syncPres[0]!.scrollTop}`);
  closeSync();

  // 3. Picker: query echo, searching status, scope key forwarding, wrap-around
  let scopeState: "repo" | "everywhere" = "repo";
  openPicker("Open Quickly", [], () => {}, {
    scope: scopeState,
    searching: true,
    toggleScope: () => (scopeState = scopeState === "repo" ? "everywhere" : "repo"),
    search: (q, update) => {
      if (q === "zzz") update([], false);
      else if (q === "wait") update([], true);
      else update([{ label: "First", run() {} }, { label: "Second", run() {} }], false);
    },
  });
  const pickerInput = document.querySelector<HTMLInputElement>("#picker-input")!;
  const pickerList = document.querySelector<HTMLElement>("#picker-list")!;
  const scopeBtn = document.querySelector<HTMLButtonElement>(".picker-scope")!;
  pickerInput.value = "wait";
  pickerInput.dispatchEvent(new Event("input"));
  assert(pickerList.textContent?.includes("Searching…"), "Picker did not show Searching… status");
  pickerInput.value = "zzz";
  pickerInput.dispatchEvent(new Event("input"));
  assert(pickerList.textContent?.includes("No files matching “zzz”"), `Picker did not repeat query: ${pickerList.textContent}`);
  pickerInput.value = "";
  pickerInput.dispatchEvent(new Event("input"));
  pickerInput.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowUp", bubbles: true, cancelable: true }));
  assert(pickerInput.getAttribute("aria-activedescendant") === "picker-opt-1", "Picker ArrowUp did not wrap to last item");
  scopeBtn.focus();
  scopeBtn.dispatchEvent(new KeyboardEvent("keydown", { key: "a", bubbles: true, cancelable: true }));
  assert(document.activeElement === pickerInput && pickerInput.value === "a", "Scope button did not forward typed key to input");
  closeOverlays();

  // 4. Read Find: blank count on empty input, persisted options
  localStorage.clear();
  const article = document.createElement("article");
  article.textContent = "Alpha beta alpha";
  document.body.append(article);
  openReadFind(article, () => {});
  const findInput = document.querySelector<HTMLInputElement>("#find-input")!;
  const findCount = document.querySelector<HTMLElement>("#find-count")!;
  const findCase = document.querySelector<HTMLButtonElement>("#find-case")!;
  assert(findCount.textContent === "", `Empty Find input should have blank count, got "${findCount.textContent}"`);
  findCase.click();
  assert(findCase.getAttribute("aria-pressed") === "true" && localStorage.getItem("simplemd:find-case") === "true", "Find case toggle did not persist");
  closeOverlays();
  findCase.setAttribute("aria-pressed", "false");
  openReadFind(article, () => {});
  assert(findCase.getAttribute("aria-pressed") === "true", "Find case toggle did not restore from localStorage");
  closeOverlays();
  article.remove();

  // 5. Welcome: >5 recents Open Quickly button & pending default-app button
  const commands: string[] = [];
  const updateWelcome = createWelcome({
    openDialog: async () => {},
    openPath: async () => true,
    command: cmd => { commands.push(cmd); },
    setSettings: async () => {},
    defaultAppStatus: async () => false,
  }, "darwin");
  updateWelcome({
    ...DEFAULT_SETTINGS,
    recents: ["/a/1.md", "/a/2.md", "/a/3.md", "/a/4.md", "/a/5.md", "/a/6.md"],
  });
  await paint();
  const moreRecent = document.querySelector<HTMLButtonElement>(".welcome-more")!;
  assert(moreRecent?.textContent === "Open Quickly…", "Welcome did not append Open Quickly… for >5 recents");
  moreRecent.click();
  assert(commands.includes("open-quickly"), "Welcome Open Quickly… did not fire command");
  const defaultBtn = document.querySelector<HTMLButtonElement>(".welcome-default")!;
  defaultBtn.click();
  assert(defaultBtn.disabled && defaultBtn.textContent === "Setting default…", "Welcome default button did not enter pending state");

  // 6. Tab bar: data-drop-side before/after and --sidebar-width on #workspace
  const strip = document.querySelector<HTMLElement>("#tabs")!;
  const divider = document.querySelector<HTMLElement>("#sidebar-divider")!;
  const workspace = document.querySelector<HTMLElement>("#workspace")!;
  const bar = createTabBar(strip, divider, {
    activateTab: async () => {},
    closeTab: async () => true,
    tabContextMenu: async () => {},
    setSettings: async () => {},
    moveTab: async () => {},
  });
  bar.configure({ ...DEFAULT_SETTINGS, tabStyle: "sidebar", sidebarWidth: 220 });
  bar.render([
    { id: makeDocumentId(1), label: "One.md", title: "/tmp/One.md", dirty: false, selected: true, pinned: false, pane: null },
    { id: makeDocumentId(2), label: "Two.md", title: "/tmp/Two.md", dirty: false, selected: false, pinned: false, pane: null },
  ]);
  await paint();
  assert(workspace.style.getPropertyValue("--sidebar-width") === "220px" && !document.documentElement.style.getPropertyValue("--sidebar-width"), "--sidebar-width was not scoped to #workspace");
  const tabNodes = strip.querySelectorAll<HTMLElement>(".tab");
  tabNodes[0]!.dispatchEvent(new DragEvent("dragstart", { bubbles: true, dataTransfer: new DataTransfer() }));
  const rect = tabNodes[1]!.getBoundingClientRect();
  tabNodes[1]!.dispatchEvent(new DragEvent("dragover", { bubbles: true, cancelable: true, clientY: rect.top + 2 }));
  assert(tabNodes[1]!.dataset.dropSide === "before", "Top half dragover did not set data-drop-side=before");
  tabNodes[1]!.dispatchEvent(new DragEvent("dragover", { bubbles: true, cancelable: true, clientY: rect.bottom - 2 }));
  assert(tabNodes[1]!.dataset.dropSide === "after", "Bottom half dragover did not set data-drop-side=after");
  tabNodes[0]!.dispatchEvent(new DragEvent("dragend", { bubbles: true }));
  assert(!tabNodes[1]!.dataset.dropSide, "dragend did not clear data-drop-side");

  // 7. Folder files: clickable Open Quickly button and optimistic collapse with rollback
  let quicklyOpened = 0;
  let rejectCollapse = true;
  const folderPanel = document.querySelector<HTMLElement>("#folder-files")!;
  const folder = createFolderFiles(folderPanel, {
    folderFiles: async () => ({
      folder: "docs",
      files: [{ name: "a.md", path: "/docs/a.md" }, { name: "b.md", path: "/docs/b.md" }],
      more: 12,
    }),
    setSettings: async () => { if (rejectCollapse) throw new Error("disk error"); },
  }, {
    open: async () => {},
    focusDocument() {},
    openQuickly: () => { quicklyOpened++; },
  });
  folder.configure({ ...DEFAULT_SETTINGS, tabStyle: "sidebar", folderFiles: true, folderFilesCollapsed: false });
  folder.show(makeDocumentId(1), "/docs/a.md", true);
  await paint();
  const folderQuickly = folderPanel.querySelector<HTMLButtonElement>(".folder-more-action")!;
  assert(folderQuickly?.textContent === "Open Quickly", "Folder files more footer lacks Open Quickly button");
  folderQuickly.click();
  assert(quicklyOpened === 1, "Folder files Open Quickly button did not open quickly");
  const heading = folderPanel.querySelector<HTMLButtonElement>(".folder-heading")!;
  heading.click();
  assert(heading.getAttribute("aria-expanded") === "false", "Folder collapse was not optimistic");
  await paint();
  assert(heading.getAttribute("aria-expanded") === "true", "Folder collapse did not roll back on error");

  // 8. Settings: Auto label, image-folder normalization, section persistence, optimistic checkbox, calm font notice
  localStorage.clear();
  document.body.innerHTML = new DOMParser().parseFromString(input.settingsHtml, "text/html").body.innerHTML;
  let savedPatches: Record<string, unknown>[] = [];
  let resolveSlowSet!: (snapshot: SettingsSnapshot) => void;
  let currentSettings = { ...DEFAULT_SETTINGS };
  const makeSnapshot = (fontError?: string): SettingsSnapshot => ({
    settings: currentSettings,
    issues: [],
    file: "/tmp/config",
    fonts: ["Charter"],
    accent: "#26557d",
    ...(fontError ? { fontError } : {}),
  });
  Object.assign(window, {
    simplemdSettings: {
      get: async () => makeSnapshot("Installed fonts could not be listed."),
      set: (patch: Record<string, unknown>) => {
        savedPatches.push(patch);
        currentSettings = { ...currentSettings, ...patch };
        if ("autosave" in patch) return new Promise<SettingsSnapshot>(resolve => { resolveSlowSet = resolve; });
        return Promise.resolve(makeSnapshot());
      },
      subscribe() { return () => {}; },
      action: async () => {},
      isDefaultApp: async () => false,
    },
  });
  await import("../../src/renderer/settings");
  await paint();
  const paperAuto = document.querySelector<HTMLOptionElement>('#paper-size option[value="auto"]')!;
  assert(paperAuto?.textContent === "Auto", `Expected "Auto", got "${paperAuto?.textContent}"`);
  assert(document.querySelector<HTMLElement>("#font-notice")?.textContent?.includes("Installed fonts") && document.querySelector<HTMLElement>("#config-errors")!.hidden, "Font notice was not separated from red #config-errors");
  const editingTab = [...document.querySelectorAll<HTMLButtonElement>('[role="tab"]')].find(t => t.textContent === "Editing")!;
  editingTab.click();
  assert(localStorage.getItem("simplemd:settings-section") === "Editing", "Settings section did not persist");
  const imgFolder = document.querySelector<HTMLInputElement>("#image-folder")!;
  assert(imgFolder.placeholder === "assets", "image-folder missing placeholder");
  imgFolder.value = "  ./media/images/  ";
  imgFolder.dispatchEvent(new Event("change"));
  await paint();
  assert(imgFolder.value === "media/images" && savedPatches.at(-1)?.imageFolder === "media/images", "image-folder was not normalized before save");
  const autosave = document.querySelector<HTMLInputElement>("#autosave")!;
  autosave.checked = !autosave.checked;
  autosave.dispatchEvent(new Event("change"));
  assert(!autosave.disabled, "Reversible checkbox froze disabled while saving");
  resolveSlowSet(makeSnapshot());
  await paint();

  // Numeric range hints & GitHub style locked fieldset
  const readingSize = document.querySelector<HTMLInputElement>("#reading-font-size")!;
  const contentWidth = document.querySelector<HTMLInputElement>("#content-width")!;
  const sidebarWidth = document.querySelector<HTMLInputElement>("#sidebar-width")!;
  assert(readingSize.title === "10–40 px" && contentWidth.title === "40–160 chars" && sidebarWidth.title === "140–420 px", "Numeric inputs missing range tooltips");
  assert(document.querySelector("#reading-font-size-range")?.textContent === "10–40", "Numeric input missing visible range hint");
  const readingFieldset = readingSize.closest("fieldset")!;
  assert(readingFieldset.dataset.locked !== "true", "Reading fieldset should not start locked");
  const githubToggle = document.querySelector<HTMLInputElement>("#reading-style")!;
  githubToggle.checked = true;
  githubToggle.dispatchEvent(new Event("change"));
  await paint();
  assert(readingFieldset.dataset.locked === "true" && readingSize.disabled, "GitHub style did not mark Reading fieldset data-locked=true");

  return { toast: true, conflict: true, picker: true, find: true, welcome: true, tabs: true, folder: true, settings: true };
}

Object.assign(globalThis, { CorpusBrowser: { runBatch } });
