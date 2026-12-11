import { ipcHref, ipcPath, ipcText, isDocumentText, isImageUpload } from "./ipc-input.js";
import { validateEditorSettings } from "./settings-store.js";
import { openDocumentLink } from "./document-links.js";
import { applySettings as applySettingsPatch } from "./settings-apply.js";
import { updateMenu } from "../shared/update-state.js";
import { loginEnabled, linuxLoginFile, readLinuxLogin } from "./login-registration.js";
import { openArgs, OpenRequests, urlOpenRequest, type OpenRequest } from "./open-requests.js";
import { ClosedTabs, tabsToClose, closeTabs } from "../shared/closed-tabs.js";
import { OpenHistory } from "./open-history.js";
import { saveSuggestion, duplicateSuggestion, duplicateDocumentFile, copyRelativePath, relativeGitPath, destinationState, hasRelativeResources } from "./file-actions.js";
import { writingCommand, reviewMutation, paletteCommand, commandDefinition, commandDefinitions, settingsMenuCommand } from "../shared/commands.js";
import { insertDocumentImage, IMAGE_EXTENSIONS } from "./image-store.js";
import { paperSize } from "../shared/paper-size.js";
import { existingPinnedPaths } from "./pinned-tabs.js";
import { PinRestore } from "./pin-restore.js";
import { existingTabMode, fileOpenIntent, isMdxDocument, opensAsText, opensInSource, refusedFile } from "../shared/open-policy.js";
import { fileLabels } from "../shared/tab-labels.js";
import type { DragExports, ExportFormat } from "./drag-export.js";
import type { startOptionalCliServer, CliDispatch } from "./cli-server.js";
import { DocumentWaiters } from "./cli-protocol.js";
import { installCli, bundledCli } from "./install-cli.js";
import { FlushWaiters } from "./flush-waiters.js";
import { menuState } from "./menu-state.js";
import { watchWindowTheme, windowTheme } from "./window-theme.js";
import { readFindText, writeFindText } from "./find-pasteboard.js";
import { configProblem } from "../shared/config.js";
import { fileErrorDetail } from "./plain-error.js";
import { recentFiles, isolatedRecents, jumpList, clearNativeRecents, moveRecentDocument, removeRecentDocument } from "./recents.js";
import { shareDocument } from "./share.js";
import { contextTemplate, validateContext } from "./context-menu.js";
import type { ContextResult, NativeContext } from "../shared/native-context.js";
import { AsyncLocalStorage } from "node:async_hooks";
import { TabLayout } from "../shared/tab-layout.js";
import { sidebarToggle } from "../shared/tab-presentation.js";
import { documentDelta, releaseDocumentDelta } from "./document-delta.js";
import { containedLocalFile, invalidateUrlContext, urlContext, documentAuthorizationContext } from "./document-urls.js";
import { unscopedDocumentResource } from "../shared/document-resource-url.js";
import { DocumentResourcePolicy } from "./resource-policy.js";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  BrowserWindow,
  clipboard,
  ClipboardItem,
  Menu,
  Tray,
  app,
  dialog,
  ipcMain,
  nativeImage,
  nativeTheme,
  powerMonitor,
  screen,
  session,
  shell,
  systemPreferences,
} from "electron";
import { FOLLOW_NOTICE, isDocumentId, isPaneId, isRevisionId, isRequestId, makePaneId, makeRequestId, makeRevisionId, type DocumentId, type FollowUpdate, type RevisionId } from "../shared/types.js";
import { DocumentRegistry } from "./document-registry.js";
import { DocumentSession } from "./document-session.js";
import type {
  Command,
  DocPayload,
  FlushResult,
  OpenIntent,
  Settings,
  SaveResult,
} from "../shared/types.js";
import { ENCODING_NOTICE, isMarkdown, readDocument, readDocumentSync, saveImageNextTo, unchangedSince } from "./files.js";
import { DocumentQueue, openPreparedDocument, quitAfterSettle, settleDocument, saveChangesPrompt, settleAllWindows as settleWindows, releaseQuitWindows as releaseWindows, prepareQuit as cleanupForQuit } from "./lifecycle.js";
import { writeConflictCopy } from "./conflict-copy.js";
import { RecoveryJournal } from "./recovery-journal.js";
import { DocumentDeadlineError, documentDeadline, saveDeadlineMs } from "./document-deadline.js";
import { captureExportSource, checkExportDestination, saveDocumentExport, suggestExportName, writeExportAtomic, type ExportSource } from "./export-write.js";
import { perfMark } from "./perf.js";
import { abandonStream, adoptStream, blockChanges, startBlocks, nextBlocks, disposeRenderer, proseCounts, mdxRanges, releaseRender, releaseStream, renderBlocks, renderFollowBlocks, renderFragment } from "./render-client.js";
import { checkLinks } from "./local-link-client.js";
import type { StreamOwner } from "./stream-owners.js";
import { LaunchPrefetch } from "./launch-prefetch.js";
import { getCachedRender, setCachedRender } from "./render-cache.js";
import { buildMenu } from "./menu.js";
import { configEntries } from "../shared/config-schema.js";
import { createSettingsWindow, systemAccent } from "./settings-window.js";
import { configStore, flushSettings, loadSettings, saveSettings } from "./settings.js";

// Dev-only launch profiler: SMD_TRACE=1 prints where startup time goes.
const T0 = performance.now();
const tracing = !!process.env.SMD_TRACE;
const trace = (mark: string) => {
  perfMark(mark.replace(/ .*/, ""));
  if (tracing) console.error(`trace ${mark}: ${(performance.now() - T0).toFixed(0)}ms`);
};
trace("main-bundle-loaded");

app.setName("SimpleMD");
if (process.platform === "win32") app.setAppUserModelId("com.jonathanreed.simplemd");

const testProfile = !app.isPackaged && !!process.env.SMD_USER_DATA;
const traceEditIpc = testProfile && process.env.SMD_PERF_EDIT_IPC === "1";
if (testProfile) app.setPath("userData", path.resolve(process.env.SMD_USER_DATA!));
else app.setPath("userData", path.join(app.getPath("appData"), app.name));

const recentOS = testProfile ? isolatedRecents() : app;
const here = path.dirname(fileURLToPath(import.meta.url));
const INDEX = path.join(here, "renderer", "index.html");
const resourcePolicy = new DocumentResourcePolicy(path.dirname(INDEX), () => settings.remoteImages);

let settings: Settings;
let showTypographyNotice = false;
let tray: Tray | undefined;
const cliWaiters = new DocumentWaiters();
let cliServer: Awaited<ReturnType<typeof startOptionalCliServer>> | undefined;
let cliStartup: Promise<void> | undefined;
let recoveryWarning = false;
const recovery = new RecoveryJournal(app.getPath("userData"), error => {
  console.error("simplemd: could not update recovery", error);
  if (recoveryWarning || !app.isReady() || quitting) return;
  recoveryWarning = true;
  void dialog.showMessageBox({ type: "error", message: "SimpleMD could not update crash recovery.", detail: "Save your changes to protect your current text." });
});
const registry = new DocumentRegistry(id => {
  if (!quitting) recovery.update(id, undefined);
  cliWaiters.closed(id); releaseStream(id); releaseDocumentDelta(id);
}, releaseRender);
const updateRecovery = (doc: DocumentSession) => {
  const text = doc.recoveryText;
  recovery.update(doc.documentId, text === undefined ? undefined : { text, name: doc.name, path: doc.path ?? undefined });
};
const documents = new DocumentQueue();
const closedTabs = new ClosedTabs();
const history = new OpenHistory(path.join(app.getPath("userData"), "opened-files.json"));
interface WindowContext {
  quitFrozen?: boolean;
  win: BrowserWindow;
  layout: TabLayout;
  paneModes: Map<ReturnType<typeof makePaneId>, import("../shared/types.js").ViewMode>;
  mainPane: { paneId: ReturnType<typeof makePaneId>; documentId: DocumentId };
  rendererReady: boolean;
  needsRestore?: boolean;
  rendererGeneration?: number;
  lastRendererReload?: number;
  rendererPrompt?: boolean;
  transitions?: number;
  /** Restored tabs the window has not been sent. Main answers for them until each is first shown. */
  dormant: Set<DocumentId>;
  quickly?: import("./open-quickly.js").QuicklySearch;
  quicklyGeneration?: number;
  nativeContext?: NativeContext;
  loaded: Promise<void>;
  markLoaded(): void;
}
const windows = new Map<number, WindowContext>();
const windowScope = new AsyncLocalStorage<WindowContext>();
let frontmost: WindowContext;
function context(): WindowContext { return windowScope.getStore() ?? frontmost; }
const currentSession = (host = context()) => registry.get(host.mainPane.documentId)!;
// Persist the user-facing spelling, and order or remove pins by their resolved file.
const pinTargets = new Map<string, string>();
const pinTarget = (file: string) => pinTargets.get(file) ?? file;
function storedPin(doc: DocumentSession): string | undefined {
  return settings.pinnedPaths.find(file => pinTarget(file) === doc.path || file === doc.displayPath);
}
function syncLayout(host = context()): void {
  if (settings.pinnedPaths.length || host.layout.state.pinned?.length) {
    const order = new Map<string, number>();
    settings.pinnedPaths.forEach((file, index) => {
      const target = pinTarget(file);
      if (!order.has(target)) order.set(target, index);
    });
    const position = (id: DocumentId) => order.get(registry.get(id)?.path ?? "");
    const pinned = host.layout.state.tabs.filter(id => position(id) !== undefined);
    pinned.sort((a, b) => position(a)! - position(b)!);
    const ids = new Set(pinned);
    host.layout.state.pinned = pinned;
    host.layout.state.tabs = [...pinned, ...host.layout.state.tabs.filter(id => !ids.has(id))];
  }
  const active = host.layout.active;
  if (active) Object.assign(host.mainPane, active);
  sendTo(host, "smd:layout", host.layout.state);
  if (active) updateTitle(host);
  // A document on screen has its file looked at again, in case an event was lost while it was hidden.
  followVisible(host);
  if (host.win.isDestroyed() || !host.win.isVisible()) {
    for (const pane of host.layout.state.panes) registry.get(pane.documentId)?.revalidate();
  }
  refreshMenus();
}
/** Only a document someone can see follows a file while it is still being written. */
function followVisible(host: WindowContext): void {
  const shown = !host.win.isDestroyed() && host.win.isVisible();
  for (const id of host.layout.state.tabs) registry.get(id)?.follow(shown && host.layout.state.panes.some(pane => pane.documentId === id));
}
function createDocumentWindow(): WindowContext {
  let markLoaded!: () => void;
  const loaded = new Promise<void>(resolve => { markLoaded = resolve; });
  const empty = registry.create(null, "");
  const host: WindowContext = {
    win: undefined!, layout: new TabLayout(), paneModes: new Map(),
    mainPane: { paneId: makePaneId(0), documentId: empty.documentId },
    rendererReady: false, dormant: new Set(), loaded, markLoaded,
  };
  host.win = createWindow(host);
  windows.set(host.win.webContents.id, host);
  frontmost = host;
  return host;
}
let updates: ReturnType<typeof import("./updater.js")["createUpdater"]> | undefined;
let quitting = false;
let updateQuitting = false;
let settingsWindow: ReturnType<typeof createSettingsWindow> | undefined;

function sendTo(host: WindowContext, channel: string, ...args: unknown[]): void {
  if (host.win && !host.win.isDestroyed() && !host.win.webContents.isCrashed()) host.win.webContents.send(channel, ...args);
}
const send = (channel: string, ...args: unknown[]) => sendTo(context(), channel, ...args);
/** A toast in the window the user last used, and only if they can see it. */
function notify(message: string): void {
  if (frontmost && !frontmost.win.isDestroyed() && frontmost.win.isVisible()) sendTo(frontmost, "smd:notice", message);
}

function notifyTypographyChange(host: WindowContext): void {
  if (!showTypographyNotice || !host.rendererReady || !host.win.isVisible()) return;
  showTypographyNotice = false;
  sendTo(host, "smd:notice", "Text defaults changed. In Settings under Text, restore the 0.3.0 defaults with Reading width 66 and Writing font system-ui, size 17, line height 1.65, and width 66.");
}

function applySettings(patch: unknown, persist = true): Error | undefined {
  const error = applySettingsPatch(settings, patch, persist, {
    login: applyLoginItem,
    persist(next, patch) {
      const changed = Object.fromEntries(configEntries.filter(([, def]) => patch !== null && typeof patch === "object" && Object.hasOwn(patch, def.setting)).map(([, def]) => [def.setting, next[def.setting]]));
      return Object.keys(changed).length ? { ...next, ...configStore().set(changed) } : next;
    },
    commit(next, prev) {
      next.systemAccent = systemAccent();
      settings = next;
      for (const file of pinTargets.keys()) if (!settings.pinnedPaths.includes(file)) pinTargets.delete(file);
      if (settings.remoteImages !== prev.remoteImages) remoteImagePolicyVersion++;
      if (settings.theme !== prev.theme) nativeTheme.themeSource = settings.theme;
      if (settings.themeLight !== prev.themeLight || settings.themeDark !== prev.themeDark) for (const host of windows.values()) if (!host.win.isDestroyed()) paintWindow(host.win);
      if (settings.spellcheck !== prev.spellcheck) session.defaultSession.setSpellCheckerEnabled(settings.spellcheck);
      saveSettings(settings);
      for (const window of BrowserWindow.getAllWindows()) {
        if (!window.isDestroyed()) window.webContents.send("smd:settings", settings);
      }
      settingsWindow?.changed();
      refreshMenus();
    },
  });
  if (error) console.error("simplemd: could not apply settings", error);
  return error;
}
function applySettingsFromUI(patch: unknown): void {
  const error = applySettings(patch);
  if (error) throw error;
}

function refreshWritingMenu(): void {
  const doc = registry.get(frontmost?.mainPane.documentId);
  const editing = frontmost && ["live", "source", "split"].includes(frontmost.paneModes.get(frontmost.mainPane.paneId) ?? "read");
  for (const definition of commandDefinitions) {
    const item = Menu.getApplicationMenu()?.getMenuItemById(definition.id);
    // Toggle Task also acts on a focused or selected task in Read view.
    if (!item) continue;
    if (writingCommand(definition.id)) item.enabled = !!doc && (reviewMutation(definition.id)
      ? !doc.readOnlyReason && !doc.reviewLocked && (!!editing || definition.id === "toggle-task") : !!editing);
    else if (definition.id === "toggle-review-lock") item.enabled = !!doc?.path;
    else if (definition.id === "check-local-links") item.enabled = !!doc && doc.encoding === "utf8" && !doc.stdinStreaming;
    else if (reviewMutation(definition.id)) item.enabled = !doc?.reviewLocked && (definition.id !== "rename-move" || !!doc?.path);
  }
}

let lastMenuState: ReturnType<typeof menuState> | undefined;
function refreshMenus(): void {
  const recents = recentFiles(recentOS, process.platform, settings.recents);
  if (JSON.stringify(recents) !== JSON.stringify(settings.recents)) {
    settings.recents = recents;
    saveSettings(settings);
  }
  const host = frontmost;
  const mode = host?.paneModes.get(host.mainPane.paneId) ?? settings.mode;
  const activeDoc = registry.get(host?.mainPane.documentId);
  const gitStatus = activeDoc?.gitStatus ?? { available: false as const, reason: "Open a file first." };
  const next = menuState(settings, mode, !!activeDoc?.path, gitStatus, !!host && !!activeDoc && host.layout.isPinned(activeDoc.documentId));
  const lastActiveTab = host?.layout.canSwitchToLastActive ?? false;
  next.application += JSON.stringify([closedTabs.size, updates?.menu(), lastActiveTab, activeDoc?.reviewLocked]);
  if (next.application !== lastMenuState?.application) buildMenu({
    settings: () => settings,
    mode: () => mode,
    changesStatus: () => gitStatus,
    command: cmd => {
      if (settingsWindow?.focused()) {
        const action = settingsMenuCommand(cmd);
        if (action === "close") settingsWindow.close();
        if (action !== "run") return;
      }
      runCommand(cmd);
    },
    openDialog: () => void openDialog(),
    openPath: (p) => void openFile(p, fileOpenIntent(p)),
    patch: applySettings,
    clearRecents: () => {
      history.clear();
      clearNativeRecents(recentOS, process.platform);
      applySettings({ recents: [] });
    },
    share: () => { if (!settingsWindow?.focused()) runCommand("share"); },
    hasDocumentPath: () => !!activeDoc?.path,
    reviewLocked: () => activeDoc?.reviewLocked === true,
    canReopen: () => closedTabs.size > 0,
    canSwitchToLastActive: () => lastActiveTab,
    tabPinned: () => !!host && !!activeDoc && host.layout.isPinned(activeDoc.documentId),
    installCli: () => void installCli(),
    updateMenu: () => updates?.menu() ?? updateMenu({ kind: "idle" }, false),
    checkUpdates: () => void updates?.check(true),
    installUpdate: () => void updates?.install(),
    quit: () => app.quit(),
  });
  if (next.tray !== lastMenuState?.tray) tray?.setContextMenu(trayMenu());
  if (next.recents !== lastMenuState?.recents && process.platform === "win32") recentOS.setJumpList(jumpList(process.execPath, app.isPackaged ? undefined : app.getAppPath(), settings.recents));
  const dockLabels = fileLabels(settings.recents);
  if (next.recents !== lastMenuState?.recents && process.platform === "darwin") app.dock?.setMenu(Menu.buildFromTemplate([
    { label: "New Window", click: () => void newDocumentWindow() },
    ...settings.recents.map((file, i) => ({ label: dockLabels[i], click: () => void openFile(file, fileOpenIntent(file)) })),
  ]));
  lastMenuState = next;
  refreshWritingMenu();
}

function addRecent(file: string): void {
  history.opened(file);
  if (process.platform !== "linux") recentOS.addRecentDocument(file);
  applySettings({ recents: [file, ...settings.recents.filter((p) => p !== file)].slice(0, 12) });
}

function restoredBounds(): Partial<Electron.Rectangle> {
  const b = settings.bounds;
  if (!b) return {};
  const visible = screen.getAllDisplays().some((d) => {
    const w = d.workArea;
    return b.x < w.x + w.width - 80 && b.x + b.width > w.x + 80 && b.y >= w.y - 20 && b.y < w.y + w.height - 80;
  });
  return visible ? b : { width: b.width, height: b.height };
}

// Windows and Linux keep their own window buttons, drawn over our title bar.
function overlayColors(): { color: string; symbolColor: string; height: number } {
  return {
    color: "#00000000",
    symbolColor: windowTheme(settings, nativeTheme.shouldUseDarkColors).muted,
    height: 34,
  };
}

function paintWindow(w: BrowserWindow): void {
  w.setBackgroundColor(windowTheme(settings, nativeTheme.shouldUseDarkColors).background);
  if (process.platform !== "darwin") w.setTitleBarOverlay(overlayColors());
}

function createWindow(host: WindowContext): BrowserWindow {
  const mac = process.platform === "darwin";
  const w = new BrowserWindow({
    width: 860,
    height: 700,
    minWidth: 420,
    minHeight: 320,
    ...restoredBounds(),
    // Shown immediately below: the skeleton paints while the first document renders.
    show: false,
    title: "SimpleMD",
    titleBarStyle: mac ? "hiddenInset" : "hidden",
    titleBarOverlay: mac ? undefined : overlayColors(),
    trafficLightPosition: mac ? { x: 12, y: 10 } : undefined,
    backgroundColor: windowTheme(settings, nativeTheme.shouldUseDarkColors).background,
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(here, "preload.cjs"),
      sandbox: true,
      contextIsolation: true,
      nodeIntegration: false,
      // Tray opens must not wait for a throttled renderer round trip.
      backgroundThrottling: false,
    },
  });
  if (mac) w.setWindowButtonVisibility(!settings.zenMode);
  watchWindowTheme(nativeTheme, w, () => paintWindow(w));
  if (!settings.bounds) w.center();
  resourcePolicy.track(w.webContents, id => host.layout.state.panes.some(pane => pane.documentId === id) ? registry.get(id)?.path : undefined);
  void w.loadFile(INDEX);

  w.webContents.on("context-menu", (_event, params) => {
    const host = windows.get(w.webContents.id);
    if (!host) return;
    host.nativeContext = {
      selectionPresent: params.selectionText.length > 0, editable: params.isEditable,
      linkURL: params.linkURL.startsWith(w.webContents.getURL().split("#")[0] + "#") ? new URL(params.linkURL).hash : params.linkURL, imageURL: unscopedDocumentResource(params.srcURL),
      misspelledWord: params.misspelledWord, suggestions: params.dictionarySuggestions.slice(0, 32),
    };
    w.webContents.send("smd:context-request", host.nativeContext);
  });
  w.webContents.setWindowOpenHandler(({ url }) => {
    void openLink(url, "edit", false, currentSession(host), host);
    return { action: "deny" };
  });
  w.webContents.on("will-navigate", (e, url) => {
    e.preventDefault();
    void openLink(url, "edit", false, currentSession(host), host);
  });

  let boundsTimer: NodeJS.Timeout | undefined;
  const rememberBounds = () => {
    clearTimeout(boundsTimer);
    boundsTimer = setTimeout(() => {
      if (w.isDestroyed() || w.isMaximized() || w.isFullScreen() || w.isMinimized()) return;
      applySettings({ bounds: w.getBounds() });
    }, 400);
  };
  w.on("focus", () => {
    frontmost = windows.get(w.webContents.id) ?? frontmost; trace("win-focus");
    if (quitting) return;
    refreshMenus();
    // Events can be lost, and some volumes send none. Coming back to the app looks at every open file again.
    registry.revalidate();
  });
  w.webContents.on("render-process-gone", () => {
    if (quitting || w.isDestroyed()) return;
    host.rendererReady = false;
    host.needsRestore = true;
    host.rendererGeneration = (host.rendererGeneration ?? 0) + 1;
    for (const id of host.layout.state.tabs) {
      const doc = registry.get(id);
      if (doc?.interruptReload()) updateRecovery(doc);
    }
    flushWaiters.clear(w.webContents.id);
    void recovery.flush();
    const now = Date.now();
    if (!host.lastRendererReload || now - host.lastRendererReload >= 60_000) {
      host.lastRendererReload = now;
      void reloadDocumentWindow(host);
    } else {
      void showRendererProblem(host, true);
    }
  });
  w.on("unresponsive", () => {
    if (host.rendererReady && !host.transitions && !host.quitFrozen && !quitting) void showRendererProblem(host, false);
  });
  w.on("blur", () => trace("win-blur"));
  w.on("hide", () => { host.quickly?.close(); host.quickly = undefined; host.quicklyGeneration = (host.quicklyGeneration ?? 0) + 1; trace("win-hide"); if (!quitting) followVisible(host); });
  w.on("show", () => { trace("win-show"); if (!quitting) followVisible(host); });
  w.on("resize", rememberBounds);
  w.on("move", rememberBounds);

  // Keep the normal document window resident for tray opens after closing it.
  w.on("close", (e) => {
    if (quitting) return;
    e.preventDefault();
    if (host.quitFrozen) return;
    void documents.run(() => closeDocumentWindow(host)).catch(error => showOperationError(host, "Couldn’t close the window.", error));
  });
  const webContentsId = w.webContents.id;
  w.on("closed", () => {
    host.quickly?.close();
    windows.delete(webContentsId);
    if (frontmost?.win === w) frontmost = [...windows.values()].find(host => !host.win.isDestroyed() && host.win.isVisible()) ?? [...windows.values()].at(-1) ?? frontmost;
  });
  return w;
}

function hideWindow(): Promise<void> {
  return documents.run(() => transition(hideCurrentWindow));
}

async function hideCurrentWindow(): Promise<void> {
  trace("hide-requested");
  if (await settle()) {
    context().win.hide();
    if (process.platform === "darwin") app.dock?.hide();
    trace("hide-done");
  } else {
    trace("hide-cancelled");
  }
}

function pinTab(id: DocumentId, pinned: boolean, host = context(), before?: DocumentId): void {
  const doc = registry.get(id);
  if (!doc || pinned && !doc.path || !host.layout.has(id)) return;
  host.layout.pin(id, pinned, before);
  const local = host.layout.state.pinned?.flatMap(tab => {
    const doc = registry.get(tab);
    if (!doc?.path) return [];
    const file = storedPin(doc) ?? doc.displayPath!;
    if (file !== doc.path) pinTargets.set(file, doc.path);
    return [file];
  }) ?? [];
  const localPaths = new Set(host.layout.state.tabs.flatMap(tab => registry.get(tab)?.path ?? []));
  applySettings({ pinnedPaths: [...local, ...settings.pinnedPaths.filter(file => !localPaths.has(pinTarget(file)))] });
  syncLayout(host);
}

async function closeTab(id = currentSession().documentId, host = context(), pinned?: "keep" | "forget"): Promise<boolean> {
  if (!host.layout.has(id) || host.quitFrozen) return false;
  if (!pinned && host.layout.leavePinned(id)) {
    if (host.layout.active?.documentId === id) await windowScope.run(host, () => transition(createNewDocument, host));
    syncLayout(host);
    return true;
  }
  const doc = registry.get(id);
  if (!doc) return false;
  if (!(await transition(() => settle(doc, host), host)) || !host.layout.has(id)) return false;
  if (pinned === "forget" && host.layout.isPinned(id)) pinTab(id, false, host);
  closedTabs.add(doc.displayPath);
  host.dormant.delete(id);
  host.layout.remove(id);
  registry.remove(id);
  sendTo(host, "smd:closed", id, true);
  syncLayout(host);
  if (!host.layout.state.tabs.length) {
    finishClosedWindow(host);
  }
  return true;
}
async function closeDocumentWindow(host = context()): Promise<void> {
  for (const id of [...host.layout.state.tabs]) if (!(await closeTab(id, host, "keep"))) return;
  if (!host.layout.state.tabs.length) finishClosedWindow(host);
}
function finishClosedWindow(host: WindowContext): void {
  if (host.win.isDestroyed()) return;
  if (windows.size > 1) { host.win.destroy(); return; }
  host.paneModes.clear();
  host.win.setTitle("SimpleMD");
  if (process.platform === "darwin") {
    host.win.setDocumentEdited(false);
    host.win.setRepresentedFilename("");
  }
  host.win.hide();
  if (process.platform === "darwin") app.dock?.hide();
}

const flushWaiters = new FlushWaiters();
let flushSeq = 0;

function requestFlush(doc = currentSession(), host = context(), timeout = 1500): Promise<FlushResult | null> {
  return new Promise((resolve) => {
    if (!doc || host.win.isDestroyed()) return resolve(null);
    if (doc.stdinStreaming || doc.reviewLocked || host.needsRestore || host.dormant.has(doc.documentId)) return resolve(doc.flushBuffer());
    if (!host.rendererReady) return resolve(null);
    // A clean encoding-read-only buffer may exceed the IPC edit limit after decoding.
    if (doc.encoding === "unsupported" && !doc.dirty && !doc.conflict) return resolve(doc.flushBuffer());
    const id = makeRequestId(++flushSeq);
    const windowId = host.win.webContents.id;
    const timer = setTimeout(() => {
      flushWaiters.delete(windowId, id);
      resolve(null);
    }, timeout);
    flushWaiters.set(windowId, id, (r) => {
      clearTimeout(timer);
      flushWaiters.delete(windowId, id);
      if (!r && host.needsRestore) return resolve(doc.flushBuffer());
      const revision = doc.revisionId;
      if (r?.documentId !== doc.documentId || !host.layout.has(doc.documentId) || !doc.edit(r.text, r.revisionId)) return resolve(null);
      if (revision !== doc.revisionId) updateRecovery(doc);
      const buffer = doc.flushBuffer();
      resolve({ ...buffer, conflict: buffer.conflict || !doc.conflict && r.conflict, pendingImage: r.pendingImage });
    });
    sendTo(host, "smd:flush-request", id, doc.documentId);
  });
}

/** Saves or discards pending edits before the window changes document or hides. False means the user cancelled. */
async function transition<T>(operation: () => Promise<T>, host = context()): Promise<T> {
  host.transitions = (host.transitions ?? 0) + 1;
  if (host.transitions === 1) sendTo(host, "smd:transition", true);
  try {
    return await operation();
  } finally {
    if (--host.transitions === 0 && !host.quitFrozen) sendTo(host, "smd:transition", false);
  }
}

function revealDocument(doc: DocumentSession, host: WindowContext): void {
  if (host.win.isDestroyed()) return;
  if (host.layout.has(doc.documentId) && host.layout.active?.documentId !== doc.documentId) {
    host.layout.activate(doc.documentId);
    syncLayout(host);
  }
  reveal(host);
}

async function showOperationError(host: WindowContext, message: string, error: unknown): Promise<void> {
  if (host.win.isDestroyed()) return;
  await dialog.showMessageBox(host.win, { type: "error", message, detail: fileErrorDetail(error, "write") });
}

async function saveDocumentCopy(doc: DocumentSession, host: WindowContext, text = doc.text, useLocalFolder = false): Promise<string | null> {
  if (doc.reviewLocked && !doc.conflict) return null;
  const ext = path.extname(doc.name) || ".md";
  const name = path.basename(doc.name, path.extname(doc.name));
  const result = await dialog.showSaveDialog(host.win, {
    defaultPath: path.join(!useLocalFolder && !stalledDocuments.has(doc) && doc.path ? path.dirname(doc.path) : app.getPath("documents"), `${name} copy${ext}`),
    buttonLabel: "Save copy",
  });
  if (result.canceled || !result.filePath || doc.reviewLocked && !doc.conflict) return null;
  const target = result.filePath;
  const abort = new AbortController();
  try {
    await documentDeadline(writeConflictCopy(doc.path, target, text, abort.signal), abort, saveDeadlineMs(text));
    return path.basename(target);
  } catch (error) {
    await showOperationError(host, `Couldn’t save “${path.basename(target)}”.`, error);
    return null;
  }
}

async function restoreDocumentWindow(host: WindowContext): Promise<void> {
  const restored = new Set<DocumentId>();
  const generation = host.rendererGeneration;
  const live = () => host.needsRestore && host.rendererReady && !host.win.isDestroyed() && generation === host.rendererGeneration;
  while (live()) {
    const id = host.layout.state.tabs.find(id => !restored.has(id));
    if (id === undefined) break;
    restored.add(id);
    const doc = registry.get(id);
    if (!doc) continue;
    const pane = host.layout.state.panes.find(pane => pane.documentId === id);
    if (!pane) {
      host.dormant.add(id);
      sendTo(host, "smd:doc", {
        dormant: true, documentId: id, revisionId: doc.revisionId, paneId: host.mainPane.paneId,
        path: doc.path, logicalPath: doc.logicalPath, name: doc.name, text: "", dirty: doc.dirty,
        blocks: [], title: doc.name, intent: doc.intent, baseUrl: doc.baseUrl, readOnlyReason: doc.readOnlyReason,
      } satisfies DocPayload);
    } else {
      host.dormant.delete(id);
      const mode = host.paneModes.get(pane.paneId);
      const payload = await payloadFor(doc, false, doc.text, mode === "read" ? "read" : "edit", host);
      if (!host.layout.has(id) || !live()) continue;
      sendTo(host, "smd:doc", { ...payload, paneId: pane.paneId, initialMode: mode === "read" ? undefined : mode });
    }
    const incoming = doc.diskChange;
    if (incoming) sendTo(host, "smd:disk-changed", incoming, id);
  }
  if (!live()) return;
  sendTo(host, "smd:transition", !!host.quitFrozen || !!host.transitions);
  syncLayout(host);
  host.needsRestore = false;
}

async function offerCrashRecovery(host: WindowContext): Promise<void> {
  const drafts = await recovery.readPrevious();
  if (!drafts.length || quitting || host.win.isDestroyed()) return;
  const { response } = await dialog.showMessageBox(host.win, {
    type: "warning", message: drafts.length === 1 ? "Recover an unsaved file?" : `Recover ${drafts.length} unsaved files?`,
    detail: "Recovered text opens in a new unsaved file.", buttons: ["Recover", "Discard"], defaultId: 0, cancelId: 1,
  });
  if (response === 0) {
    await host.loaded;
    await documents.run(async () => {
      if (host.win.isDestroyed() || quitting) return;
      for (const draft of drafts) {
        const doc = registry.create(null, draft.text, "edit");
        doc.displayName = draft.name;
        doc.dirty = true;
        recovery.restore(doc.documentId, draft);
        attachDocument(host, doc);
        sendTo(host, "smd:doc", {
          documentId: doc.documentId, revisionId: doc.revisionId, paneId: host.mainPane.paneId, path: null,
          name: doc.name, title: doc.name, text: doc.text, savedText: "", dirty: true, intent: "edit",
          initialMode: "source", blocks: [], baseUrl: null,
        } satisfies DocPayload);
      }
      syncLayout(host);
    });
  } else await recovery.consume(drafts);
}

async function reloadDocumentWindow(host: WindowContext): Promise<void> {
  try { await host.win.loadFile(INDEX); }
  catch (error) { await showOperationError(host, "Couldn’t reload the document window.", error); }
}

async function showRendererProblem(host: WindowContext, crashed: boolean): Promise<void> {
  if (host.rendererPrompt || host.win.isDestroyed()) return;
  host.rendererPrompt = true;
  try {
    const doc = currentSession(host);
    const { response } = await dialog.showMessageBox(host.win, {
      type: "warning",
      message: crashed ? "The document window closed unexpectedly." : "The document window isn’t responding.",
      detail: "SimpleMD can reload the window with the last text it received.",
      buttons: ["Wait", "Reload window", ...(doc?.text ? ["Save a copy…"] : [])],
      defaultId: 0, cancelId: 0,
    });
    if (response === 1) {
      if (crashed) await reloadDocumentWindow(host);
      else if (!host.win.isDestroyed()) host.win.webContents.forcefullyCrashRenderer();
    } else if (response === 2 && doc) await saveDocumentCopy(doc, host);
  } finally { host.rendererPrompt = false; }
}

async function settle(current = currentSession(), host = context(), preserve: "move" | "share" | false = false): Promise<boolean> {
  if (!current || current.stdinStreaming) return true;
  if (current.reviewLocked && !current.conflict) {
    // Close can beat the watcher's notification when a file disappears.
    current.revalidate();
    // An unresponsive volume must not trap Close or Quit. The text the app holds is the last read from disk.
    try { await documentDeadline(current.checked(), undefined, 1500); }
    catch (error) { console.error("simplemd: could not check a locked file on disk", error); }
  }
  let discarded = false;
  let useMainBuffer = false;
  let saveError: unknown;
  const ask = async (options: Electron.MessageBoxOptions) => {
    revealDocument(current, host);
    return (await dialog.showMessageBox(host.win, options)).response;
  };
  const flush = async (): Promise<FlushResult | null> => {
    if (useMainBuffer) return current.flushBuffer();
    const reply = await requestFlush(current, host);
    if (reply) return reply;
    const response = await ask({
      type: "warning", message: `“${current.name}” is taking too long to respond.`,
      detail: "You can wait or use the last text SimpleMD received.",
      buttons: ["Wait", "Use last received text", "Cancel"], defaultId: 0, cancelId: 2,
    });
    if (response === 1) { useMainBuffer = true; return current.flushBuffer(); }
    if (response === 0) {
      const retry = await requestFlush(current, host, 4000);
      if (retry) return retry;
      await ask({ type: "warning", message: `“${current.name}” is still busy.`, buttons: ["OK"] });
    }
    return null;
  };
  const save = async (text: string, saveAs = false, recreate = false) => {
    try { return await saveText(text, saveAs, current.documentId, host, recreate, true); }
    catch (error) { saveError = error; return null; }
  };
  const settled = await settleDocument({
    documentId: current.documentId,
    autosave: () => settings.autosave && current.canAutosave,
    hasPath: current.path !== null,
    allowDiscard: !preserve,
    flush,
    save: async text => !!(await save(text)),
    resolveUnavailable: async () => {
      const response = await ask({
        type: "warning", message: `“${current.name}” has not been saved.`,
        detail: `${current.unavailableReason} Save your text before closing, or discard it.`,
        buttons: ["Recreate file", "Save As…", ...(preserve ? [] : ["Discard"]), "Cancel"],
        defaultId: 1, cancelId: preserve ? 2 : 3,
      });
      if (!preserve && response === 2) { discarded = true; return "discard"; }
      if (response > 1) return "cancel";
      if (await save(current.text, response === 1, response === 0)) return "saved";
      if (saveError) await showOperationError(host, `Couldn’t save “${current.name}”.`, saveError);
      return "cancel";
    },
    resolveConflict: async () => {
      const text = current.text, revision = current.revisionId;
      const incoming = current.diskChange;
      const keep = !current.reviewLocked && incoming?.kind === "text" && !incoming.readOnlyReason;
      const buttons = ["Save mine as…", ...(keep ? ["Keep mine"] : []), ...(preserve ? [] : ["Use disk version"]), "Cancel"];
      const response = await ask({
        type: "warning", message: `“${current.name}” changed on disk.`,
        detail: "Choose which version to keep.", buttons, defaultId: 0, cancelId: buttons.length - 1,
      });
      if (!current.isCurrent(revision) || current.diskChange?.kind !== incoming?.kind) return "cancel";
      switch (buttons[response]) {
        case "Save mine as…":
          if (preserve) return await save(text, true) ? "saved" : "cancel";
          if (await saveDocumentCopy(current, host, text)) { discarded = true; return "copy"; }
          return "cancel";
        case "Keep mine":
          if (incoming?.kind !== "text") return "cancel";
          try {
            if (await runDocumentIo(current, signal => current.acceptDisk(incoming.text, false, undefined, signal)) && await save(text)) {
              useMainBuffer = true;
              return "saved";
            }
          } catch (error) { saveError = error; }
          await showOperationError(host, `Couldn’t save “${current.name}”.`, saveError);
          return "cancel";
        case "Use disk version": discarded = true; return "disk";
        default: return "cancel";
      }
    },
    resolveSaveFailure: async () => {
      if (!saveError) return "cancel";
      const response = await ask({
        type: "warning", message: `Couldn’t save “${current.name}”.`,
        detail: fileErrorDetail(saveError, "write"), buttons: ["Save a copy…", "Cancel"], defaultId: 0, cancelId: 1,
      });
      if (response !== 0 || !await saveDocumentCopy(current, host, current.text, true)) return "cancel";
      discarded = true;
      return "copy";
    },
    choose: async () => {
      const response = await ask(saveChangesPrompt(current.name, preserve));
      if (preserve) return response === 0 ? "save" : "cancel";
      discarded = response === 1;
      return response === 0 ? "save" : response === 1 ? "discard" : "cancel";
    },
  });
  if (!settled && saveError && preserve) await showOperationError(host, `Couldn’t save “${current.name}”.`, saveError);
  if (settled && discarded && !host.quitFrozen) cliWaiters.closed(current.documentId);
  return settled;
}

type DiskRender = Pick<DocPayload, "title" | "blocks" | "mdx" | "stream">;

/**
 * Renders a file as it was just read: from the disk cache when it holds this version, otherwise
 * in the worker. A caller that already holds the file's stat is not made to wait for one, so the
 * render is on its way to the worker before this function first yields.
 */
async function renderFromDisk(file: string, text: string, intent: OpenIntent, owner: () => StreamOwner | undefined, known?: fs.Stats | null, ownsFile?: () => boolean): Promise<DiskRender> {
  const isMdx = path.extname(file).toLowerCase() === ".mdx";
  const stat = known !== undefined ? known : await fs.promises.stat(file).catch(() => null);
  if (ownsFile && !ownsFile()) throw new Error("This document has been replaced.");
  perfMark("read-and-hash-start", { path: file });
  const hit = stat && getCachedRender(file, stat.mtimeMs, stat.size, text);
  perfMark("read-and-hash-end", { path: file, diskRenderCache: hit ? "hit" : "miss" });
  if (hit && (!isMdx || hit.mdx !== undefined)) return hit;
  let title = "";
  let mdxResult: DocPayload["mdx"];
  // A Read open streams its render, so the cache entry is written when the stream completes.
  const rendered = await (intent === "read"
    ? startBlocks(text, file, owner, stat ? complete => setCachedRender(file, stat.mtimeMs, stat.size, title, complete, text, mdxResult) : undefined)
    : renderBlocks(text, file, isMdx, true));
  title = rendered.title;
  mdxResult = rendered.mdx;
  if (stat && rendered.stream === undefined) setCachedRender(file, stat.mtimeMs, stat.size, title, rendered.blocks, text, rendered.mdx);
  return rendered;
}

// The first document of a launch is read here and its render sent to the worker while the window is still being made.
const LAUNCH_PREFETCH_BYTES = 4 * 1024 * 1024;
const launchPrefetch = new LaunchPrefetch(
  (file: string) => {
    perfMark("launch-read-start", { path: file });
    try { return readDocumentSync(file, LAUNCH_PREFETCH_BYTES); }
    finally { perfMark("launch-read-end", { path: file }); }
  },
  (file, read, intent) => {
    perfMark("launch-prefetch", { path: file });
    // The test payloadFor makes: an editing open outside Side by side shows the source and renders nothing.
    if (!read.readOnlyReason && intent === "edit" && settings.mode !== "split") return undefined;
    return renderFromDisk(file, read.text, intent, () => undefined, read.stat);
  },
);
const launchIntent = (file: string): OpenIntent => testProfile && process.env.SMD_INTENT === "edit" ? "edit" : fileOpenIntent(file);
function prefetchLaunchFile(file: string): void {
  // SMD_LAUNCH_PREFETCH=0 measures a launch without it. Test profiles only.
  if (testProfile && process.env.SMD_LAUNCH_PREFETCH === "0") return;
  if (!isMarkdown(file) && !opensInSource(file)) return;
  try { launchPrefetch.offer(fs.realpathSync.native(file), launchIntent(file)); }
  catch { /* The ordinary open reports a missing or unreadable file. */ }
}

/** A render started before the window existed belongs to nobody. This window takes it, or renders again when its stream is gone. */
async function claimEarlyRender(early: Promise<DiskRender>, doc: DocumentSession, file: string, intent: OpenIntent, host: WindowContext): Promise<DiskRender> {
  const owner = () => ({ sender: host.win.webContents.id, documentId: doc.documentId, revisionId: doc.revisionId });
  const rendered = await early.catch(() => undefined);
  if (rendered && (rendered.stream === undefined || adoptStream(rendered.stream, owner()))) return rendered;
  return renderFromDisk(file, doc.text, intent, owner);
}

type LoadedPin = Awaited<ReturnType<typeof readDocument>> & { canonical: string };
async function loadPin(file: string): Promise<LoadedPin | undefined> {
  const canonical = await fs.promises.realpath(file);
  if (!(await existingPinnedPaths([canonical])).length) return undefined;
  return { ...await readDocument(canonical), canonical };
}
// Pinned files load beside the launch, never ahead of the document the user asked for.
let pinRestore: { pins: PinRestore<LoadedPin>; host?: WindowContext; restored: string[] } | undefined;

/**
 * Adds the pins that have finished loading as tabs the window has not been sent. Each gets a
 * name in the tab strip and nothing more: its document is rendered when the tab is first shown.
 * Nothing here waits. True when there are pins to reconcile in the layout.
 */
function attachRestoredPins(host: WindowContext): boolean {
  if (!pinRestore || pinRestore.host !== host) return false;
  const ready = pinRestore.pins.takeReady();
  if (!ready.length) return false;
  const canonical = (file: string) => { try { return fs.realpathSync.native(file); } catch { return file; } };
  const open = new Set([...windows.values()].flatMap(other => other.layout.state.tabs).flatMap(id => {
    const file = registry.get(id)?.path;
    return file ? [file, canonical(file)] : [];
  }));
  for (const { file, value } of ready) {
    pinRestore.restored.push(file);
    if (file !== value.canonical) pinTargets.set(file, value.canonical);
    // The document the user asked for can be one of the pins. It is already a tab.
    if (open.has(file) || open.has(value.canonical)) continue;
    const doc = registry.create(value.canonical, value.text, "read", value.readOnlyReason);
    if (file !== value.canonical) doc.logicalPath = file;
    doc.diskSignature = value.signature;
    attachDocument(host, doc, "background");
    host.dormant.add(doc.documentId);
    sendTo(host, "smd:doc", {
      dormant: true, documentId: doc.documentId, revisionId: doc.revisionId, paneId: host.mainPane.paneId, path: doc.path, name: doc.name,
      text: "", blocks: [], title: doc.name, intent: doc.intent, baseUrl: doc.baseUrl, logicalPath: doc.logicalPath, readOnlyReason: doc.readOnlyReason,
    } satisfies DocPayload);
    open.add(file); open.add(value.canonical);
  }
  return true;
}

/** Adds the pins that were still loading when the launch documents opened, then puts the recent files in their usual order. */
async function finishPinRestore(opened: readonly string[]): Promise<void> {
  const restore = pinRestore;
  const host = restore?.host;
  if (!restore || !host) { pinRestore = undefined; return; }
  await restore.pins.settled;
  await documents.run(async () => {
    if (host.win.isDestroyed()) return;
    await host.loaded;
    const added = attachRestoredPins(host);
    // The document that was asked for could not be opened, so nothing is on screen. The last pin is shown instead.
    const idle = !host.layout.active && host.layout.state.tabs.length > 0;
    if (idle) host.layout.activate(host.layout.state.tabs.at(-1)!);
    if (added || idle) syncLayout(host);
  });
  pinRestore = undefined;
  // Each pin used to open in turn ahead of the launch documents. Recent files keep that order.
  const pins = new Set(restore.restored);
  for (const file of settings.pinnedPaths) if (pins.has(file)) addRecent(file);
  for (const file of opened) addRecent(file);
}

async function payloadFor(doc: DocumentSession, fromDisk = false, text = doc.text, intent = doc.intent, host = context(), early?: Promise<DiskRender>, ownsFile?: () => boolean): Promise<DocPayload & { autosaveHeld?: boolean }> {
  const file = doc.path;
  const revision = doc.revisionId;
  const readOnlyReason = doc.readOnlyReason;
  let stream: number | undefined;
  let title: string;
  let blocks: DocPayload["blocks"];
  let mdx: DocPayload["mdx"];
  const isMdx = isMdxDocument(doc);
  // Only this window can continue the stream, for this document, at the revision the payload carries.
  const sender = host.win.webContents.id;
  const owner = () => ({ sender, documentId: doc.documentId, revisionId: doc.revisionId });
  if (!readOnlyReason && intent === "edit" && settings.mode !== "split") {
    title = doc.name;
    blocks = [];
    if (isMdx) mdx = await mdxRanges(text);
  } else if (readOnlyReason === FOLLOW_NOTICE) {
    ({ title, blocks, mdx } = await renderFollowBlocks(text, isMdx));
  } else if (file && fromDisk) {
    ({ title, blocks, mdx, stream } = await (early ?? renderFromDisk(file, text, intent, owner, undefined, ownsFile)));
  } else {
    ({ title, blocks, mdx, stream } = await renderBlocks(text, file, isMdx));
  }
  if (ownsFile && !ownsFile()) {
    if (stream !== undefined) abandonStream(stream);
    throw new Error("This document has been replaced.");
  }
  if (readOnlyReason === FOLLOW_NOTICE && (revision !== doc.revisionId || readOnlyReason !== doc.readOnlyReason)) {
    return payloadFor(doc, false, doc.text, intent, host, undefined, ownsFile);
  }
  return {
    documentId: doc.documentId,
    firstAutosaveAllowed: doc.firstAutosave.allowed,
    autosaveHeld: doc.autosaveHeld || undefined,
    savedText: doc.dirty || readOnlyReason === FOLLOW_NOTICE ? doc.diskText ?? "" : undefined,
    dirty: doc.dirty,
    revisionId: doc.revisionId,
    paneId: host.mainPane.paneId,
    stream,
    path: file,
    logicalPath: doc.logicalPath,
    name: doc.name,
    text,
    blocks,
    mdx,
    title,
    intent,
    baseUrl: doc.baseUrl,
    readOnlyReason,
    reviewLocked: doc.reviewLocked,
  };
}

function updateTitle(host = context()): void {
  const current = currentSession(host);
  if (host.win.isDestroyed()) return;
  host.win.setTitle(process.platform === "darwin" ? current.name : `${current.name}${current.dirty ? " (Edited)" : ""} | SimpleMD`);
  if (process.platform === "darwin") {
    host.win.setDocumentEdited(current.dirty);
    host.win.setRepresentedFilename(current.displayPath ?? "");
  }
}

const firstDocumentPaint = Promise.withResolvers<void>();
function watch(doc: DocumentSession, host: WindowContext): void {
  doc.pollingReady = firstDocumentPaint.promise;
  let folderNotice: ReturnType<typeof setTimeout> | undefined;
  // Throttled rather than debounced, so a folder that never stops changing is still reported.
  doc.onFolderChanged = () => {
    folderNotice ??= setTimeout(() => {
      folderNotice = undefined;
      const owner = [...windows.values()].find(candidate => candidate.layout.has(doc.documentId));
      if (owner && settings.folderFiles) sendTo(owner, "smd:folder-changed", doc.documentId);
    }, 300);
    folderNotice.unref();
  };
  doc.onHeadChanged = () => {
    const owner = [...windows.values()].find(candidate => candidate.layout.has(doc.documentId));
    if (owner) sendTo(owner, "smd:head-changed", doc.documentId);
  };
  doc.onExternalPathChanged = (previous, previousDisplay) => {
    updateRecovery(doc);
    const owner = [...windows.values()].find(candidate => candidate.layout.has(doc.documentId)) ?? host;
    const next = doc.path!;
    history.moved(previousDisplay, next);
    invalidateUrlContext(path.dirname(previous));
    invalidateUrlContext(path.dirname(next));
    if (doc.logicalPath) pinTargets.set(doc.logicalPath, next);
    else {
      moveRecentDocument(recentOS, process.platform, previousDisplay, next);
      applySettings({
        recents: settings.recents.map(file => file === previousDisplay ? next : file),
        pinnedPaths: settings.pinnedPaths.map(file => pinTarget(file) === previous ? next : file),
      });
    }
    sendTo(owner, "smd:saved", {
      moved: true, documentId: doc.documentId, revisionId: doc.revisionId, text: doc.diskText ?? "",
      path: next, logicalPath: doc.logicalPath, name: doc.name, baseUrl: doc.baseUrl!,
    } satisfies SaveResult);
    syncLayout(owner);
  };
  doc.watch(change => {
    if (change.kind === "unavailable") updateRecovery(doc);
    const owner = [...windows.values()].find(candidate => candidate.layout.has(doc.documentId)) ?? host;
    sendTo(owner, "smd:disk-changed", change, doc.documentId);
  });
}

function attachDocument(host: WindowContext, doc: DocumentSession, placement: "active" | "other" | "background" = "active"): void {
  if (placement === "background") host.layout.addBackground(doc.documentId);
  else if (placement === "other") host.layout.openOther(doc.documentId);
  else host.layout.add(doc.documentId);
  watch(doc, host);
  if (doc.recoveryText !== undefined) updateRecovery(doc);
}

const documentWaiters = new Map<string, Set<() => void>>();
function waitUntilUsable(id: DocumentId, host = context()): Promise<void> {
  const key = `${host.win.webContents.id}:${id}`;
  const waiters = documentWaiters.get(key) ?? new Set<() => void>();
  documentWaiters.set(key, waiters);
  return new Promise<void>((resolve, reject) => {
    const remove = () => { waiters.delete(done); if (!waiters.size) documentWaiters.delete(key); };
    const timer = setTimeout(() => { remove(); reject(new Error("The document did not finish loading.")); }, 15_000);
    const done = () => {
      clearTimeout(timer); remove();
      trace(`document-usable id=${id} name=${registry.get(id)?.name}`);
      resolve();
    };
    waiters.add(done);
  });
}
async function present(payload: DocPayload, host = context(), otherPane = false): Promise<void> {
  await host.loaded;
  const previous = host.mainPane.documentId;
  attachDocument(host, registry.get(payload.documentId)!, otherPane ? "other" : "active");
  if (payload.path && payload.logicalPath && settings.pinnedPaths.includes(payload.logicalPath)) {
    pinTargets.set(payload.logicalPath, payload.path);
  }
  // Pins that have loaded join the tab strip in the same batch of messages as this document.
  attachRestoredPins(host);
  Object.assign(host.mainPane, host.layout.active);
  payload.paneId = host.mainPane.paneId;
  if (!host.layout.has(previous)) registry.remove(previous);
  updateTitle(host);
  const usable = waitUntilUsable(payload.documentId, host);
  perfMark("renderer-send", { path: payload.path, documentId: payload.documentId });
  sendTo(host, "smd:doc", payload);
  syncLayout(host);
  trace(`doc-sent name=${payload.name} blocks=${payload.blocks.length} intent=${payload.intent}`);
  await usable;
}

function reveal(host = context()): void {
  if (!host || host.win.isDestroyed()) {
    if (documents.paused) return;
    host = createDocumentWindow();
  }
  if (process.platform === "darwin" && !app.dock?.isVisible()) void app.dock?.show();
  if (process.platform === "darwin") app.focus({ steal: true });
  if (!host.win.isVisible()) host.win.show();
  host.win.focus();
  notifyTypographyChange(host);
}

function openFile(file: string | undefined, intent: OpenIntent, inPlace = false, documentId?: DocumentId, origin = context(), location?: import("../shared/types.js").DocumentLocation, logicalPath?: string): Promise<boolean> {
  return documents.run(async () => {
    if (inPlace && (origin.win.isDestroyed() || documentId !== undefined && !origin.layout.has(documentId))) return false;
    if (!frontmost || frontmost.win.isDestroyed()) createDocumentWindow();
    const host = inPlace ? origin : frontmost;
    return windowScope.run(host, () => openCurrentFile(file, intent, inPlace, documentId, host, false, opensInSource(file ?? ""), undefined, false, location, logicalPath));
  });
}

async function openCurrentFile(file: string | undefined, intent: OpenIntent, inPlace = false, documentId?: DocumentId, host = context(), cli = false, forceSource = opensInSource(file ?? ""), quickly?: { otherPane: boolean }, restoringPins = false, location?: import("../shared/types.js").DocumentLocation, logicalPath?: string): Promise<boolean> {
  if (!file) {
    reveal(host);
    return true;
  }
  if (!cli && !opensAsText(file)) {
    void dialog.showMessageBox({ type: "info", message: refusedFile(file) });
    return false;
  }
  if (forceSource) intent = "edit";
  if (inPlace && host.layout.isPinned(documentId ?? host.mainPane.documentId)) inPlace = false;
  const abs = path.resolve(file);
  const resolved = await fs.promises.realpath(abs).catch(() => null);
  for (const host of windows.values()) {
    const session = await registry.findOpenPath(host.layout.state.tabs, abs, resolved ?? abs);
    if (session) return windowScope.run(host, async () => {
      const existing = session.documentId;
      const usable = waitUntilUsable(existing, host);
      perfMark("file-open-arrival", { path: abs });
      if (quickly?.otherPane) host.layout.openOther(existing);
      else host.layout.activate(existing);
      syncLayout(host); reveal(host);
      addRecent(session.displayPath ?? abs);
      await usable;
      const mode = existingTabMode(session.reviewLocked, forceSource, intent);
      if (mode) sendTo(host, "smd:cmd", mode, existing);
      if (location) sendTo(host, "smd:navigate", existing, location);
      return true;
    });
  }
  if (!quickly && !restoringPins && !inPlace && settings.openIn === "window" && host.layout.state.tabs.length) {
    const host = createDocumentWindow();
    return windowScope.run(host, () => openCurrentFile(abs, intent, false, undefined, host, cli, forceSource, undefined, restoringPins, location, logicalPath));
  }
  const replaced = inPlace ? documentId ?? host.mainPane.documentId : undefined;
  perfMark("file-open-arrival", { path: abs });
  let prepared: DocumentSession | undefined;
  try {
    // A missing file can still have an open tab. New sessions always need a resolved disk path.
    const canonical = resolved ?? await fs.promises.realpath(abs);
    const displayAlias = logicalPath ?? (abs === canonical ? undefined : abs);
    const opened = await openPreparedDocument({
      prepare: async () => {
        invalidateUrlContext(path.dirname(canonical));
        // The file named at launch was read, and its render started, before the window existed.
        const early = cli || replaced !== undefined ? undefined : launchPrefetch.take(canonical, intent);
        perfMark("read-start", { path: abs });
        const { text, readOnlyReason, signature } = early?.read ?? await readDocument(canonical);
        if (cli && readOnlyReason === ENCODING_NOTICE) throw new Error(ENCODING_NOTICE);
        perfMark("read-end", { path: abs });
        prepared = registry.create(canonical, text, intent, readOnlyReason);
        prepared.logicalPath = displayAlias;
        prepared.diskSignature = signature;
        return payloadFor(prepared, true, prepared.text, intent, host, early?.render && claimEarlyRender(early.render, prepared, canonical, intent, host));
      },
      transition: operation => transition(operation, host),
      settle: () => replaced !== undefined ? settle(registry.get(replaced), host) : Promise.resolve(true),
      refresh: async (payload) => {
        // When stat proves the file is the one just read, the same bytes are not read a second time.
        if (await unchangedSince(canonical, prepared?.diskSignature)) return payload;
        const latest = await readDocument(canonical);
        if (cli && latest.readOnlyReason === ENCODING_NOTICE) throw new Error(ENCODING_NOTICE);
        if (latest.text === payload.text && latest.readOnlyReason === payload.readOnlyReason) {
          if (prepared) prepared.diskSignature = latest.signature;
          return payload;
        }
        if (prepared) registry.remove(prepared.documentId);
        prepared = registry.create(canonical, latest.text, intent, latest.readOnlyReason);
        prepared.logicalPath = displayAlias;
        prepared.diskSignature = latest.signature;
        return payloadFor(prepared, true, prepared.text, intent, host);
      },
      present: async (payload) => {
        if (!restoringPins) reveal(host);
        if (replaced !== undefined) {
          host.layout.replace(replaced, payload.documentId);
          registry.remove(replaced);
          sendTo(host, "smd:closed", replaced);
        }
        if (forceSource) payload.initialMode = "source";
        payload.initialLocation = location;
        await present(payload, host, quickly?.otherPane);
        addRecent(displayAlias ?? canonical);
      },
    });
    // The destination must be interactive before keyboard navigation can focus it.
    if (opened && prepared && location) sendTo(host, "smd:navigate", prepared.documentId, location);
    return opened;
  } catch (err) {
    console.error("simple-md: failed to open", abs, err);
    if (cli) { const { cliFileError } = await import("./cli-open.js"); throw cliFileError(abs, err); }
    const missing = ["ENOENT", "ENOTDIR"].includes((err as NodeJS.ErrnoException).code ?? "");
    const listed = logicalPath ?? abs;
    void dialog.showMessageBox(host.win, {
      type: "error", message: `Couldn’t open “${path.basename(abs)}”.`, detail: fileErrorDetail(err, "open"),
      buttons: missing && settings.recents.includes(listed) ? ["OK", "Remove from Recents"] : ["OK"], defaultId: 0, cancelId: 0,
    }).then(({ response }) => {
      if (response !== 1) return;
      removeRecentDocument(recentOS, process.platform, listed);
      applySettings({ recents: settings.recents.filter(file => file !== listed) });
    });
    return false;
  } finally {
    if (prepared && !host.layout.has(prepared.documentId)) registry.remove(prepared.documentId);
  }
}

async function createNewDocument(): Promise<void> {
  reveal();
  const folder = currentSession()?.path ? path.dirname(currentSession().path!) : undefined;
  const doc = registry.create(null, "", "edit");
  doc.suggestedFolder = folder;
  try { await present(await payloadFor(doc)); }
  finally { if (!context().layout.has(doc.documentId)) registry.remove(doc.documentId); }
}
function newDoc(): Promise<void> { return documents.run(() => transition(createNewDocument)); }

function openDialog(): Promise<boolean> {
  return documents.run(async () => {
    reveal();
    const res = await dialog.showOpenDialog(context().win, {
      properties: ["openFile", "multiSelections"],
      filters: [{ name: "Markdown", extensions: ["md", "markdown", "mdown", "mkd", "mdx", "txt"] }],
    });
    if (res.canceled || !res.filePaths[0]) return false;
    let opened = true;
    for (const file of res.filePaths) opened = await openCurrentFile(file, fileOpenIntent(file)) && opened;
    return opened;
  });
}

const stalledDocuments = new WeakSet<DocumentSession>();
async function runDocumentIo<T>(doc: DocumentSession, use: (signal: AbortSignal) => Promise<T>, deadlineMs?: number): Promise<T> {
  if (stalledDocuments.has(doc)) throw new DocumentDeadlineError();
  const abort = new AbortController();
  const pending = use(abort.signal);
  try { return await documentDeadline(pending, abort, deadlineMs); }
  catch (error) {
    if (abort.signal.aborted) {
      stalledDocuments.add(doc);
      const resolved = () => stalledDocuments.delete(doc);
      void pending.then(resolved, resolved);
    }
    throw error;
  }
}

async function saveText(text: string, forceDialog: boolean, documentId: DocumentId, host = context(), recreate = false, reportToCaller = false): Promise<SaveResult | null> {
  const doc = registry.get(documentId);
  if (!doc || doc.stdinStreaming || doc.text !== text || doc.encoding === "unsupported") return null;
  const recovery = recreate || forceDialog && doc.conflict;
  if (!recovery && (doc.reviewLocked || doc.conflict)) return null;
  const revisionId = doc.revisionId;
  let target = doc.path ?? (!forceDialog ? doc.draftPath : undefined);
  if (!target || forceDialog) {
    const res = await dialog.showSaveDialog(host.win, {
      defaultPath: doc.path ?? doc.draftPath ?? saveSuggestion(doc.name, doc.suggestedFolder ?? app.getPath("documents")),
      filters: [{ name: "Markdown", extensions: ["md", "markdown", "mdx"] }],
    });
    if (res.canceled || !res.filePath) return null;
    target = res.filePath;
    if (doc.reviewLocked && doc.unavailableReason && target === doc.path) recreate = true;
  }
  const previousPath = doc.path;
  const pin = host.layout.isPinned(documentId) ? storedPin(doc) : undefined;
  const moved = target !== previousPath;
  try {
    if (doc.readOnlyReason && target === doc.path) throw new Error(doc.readOnlyReason);
    const result = await runDocumentIo(doc, async signal => {
      const saved = await doc.save(target, revisionId, forceDialog, recreate, signal);
      if (saved) updateRecovery(doc);
      return saved;
    }, saveDeadlineMs(text, doc.diskText ?? ""));
    if (!result) return null;
    if (moved && pin) applySettings({ pinnedPaths: settings.pinnedPaths.map(file => file === pin ? target : file) });
    if (moved) addRecent(target);
    if (moved) syncLayout(host);
    updateTitle(host);
    sendTo(host, "smd:saved", { ...result, resolvesConflict: !doc.conflict });
    return result;
  } catch (err) {
    if (reportToCaller) throw err;
    await showOperationError(host, `Couldn’t save “${path.basename(target)}”.`, err);
    return null;
  }
}

const defaultAppTarget = () => ({ platform: process.platform, packaged: app.isPackaged, resources: process.resourcesPath, executable: process.execPath });
async function defaultAppStatus(): Promise<boolean | null> {
  const { queryDefaultMarkdownApp } = await import("./default-app.js");
  return queryDefaultMarkdownApp(defaultAppTarget());
}
let defaultAppBusy = false;
async function makeDefaultApp(): Promise<void> {
  if (defaultAppBusy) return;
  defaultAppBusy = true;
  try {
    const { setDefaultMarkdownApp } = await import("./default-app.js");
    const message = await setDefaultMarkdownApp({ ...defaultAppTarget(), openExternal: url => shell.openExternal(url) });
    await dialog.showMessageBox({ type: "info", message });
  } catch (error) {
    console.error("simplemd: default app change failed", error);
    const byHand = process.platform === "darwin" ? "In Finder, select a .md file, choose Get Info, pick SimpleMD under Open With, then choose Change All."
      : "Choose SimpleMD for Markdown files in your system’s default apps settings.";
    await dialog.showMessageBox({ type: "error", message: "Couldn’t change the default Markdown app.",
      detail: error instanceof Error && error.message.startsWith("Install SimpleMD") ? error.message : byHand });
  }
  finally { defaultAppBusy = false; }
}

async function duplicateFile(doc: DocumentSession): Promise<void> {
  if (!await requestFlush(doc)) return;
  if (!doc.path) { await saveText(doc.text, true, doc.documentId); return; }
  const result = await dialog.showSaveDialog(context().win, { defaultPath: duplicateSuggestion(doc.path), filters: [{ name: "Markdown", extensions: [path.extname(doc.path).slice(1) || "md"] }] });
  if (result.canceled || !result.filePath) return;
  const target = path.resolve(result.filePath);
  if (target === doc.path || await sameOpenDocument(target)) { await fileActionError("Choose a different file."); return; }
  try {
    const expected = await destinationState(target);
    await duplicateDocumentFile(target, doc.text, expected);
    await openCurrentFile(target, "edit", false, undefined, context(), true, opensInSource(target), { otherPane: false });
  } catch (error) { await showOperationError(context(), "Couldn’t duplicate the file.", error); }
}
async function sameOpenDocument(target: string, except?: DocumentId): Promise<boolean> {
  const canonical = await fs.promises.realpath(target).catch(() => target);
  for (const host of windows.values()) for (const id of host.layout.state.tabs) {
    if (id === except) continue;
    const file = registry.get(id)?.path;
    if (file && (file === target || await fs.promises.realpath(file).catch(() => file) === canonical)) return true;
  }
  return false;
}
async function fileActionError(message: string): Promise<void> {
  await dialog.showMessageBox(context().win, { type: "error", message });
}
async function renameMove(doc: DocumentSession): Promise<void> {
  if (!doc.path || !await settle(doc, context(), "move")) return;
  const previous = doc.path;
  const previousDisplay = doc.displayPath ?? previous;
  const result = await dialog.showSaveDialog(context().win, { defaultPath: previous, title: "Rename or Move", buttonLabel: "Move", message: "Choose an unused destination." });
  if (result.canceled || !result.filePath || result.filePath === previous) return;
  const target = path.resolve(result.filePath);
  if (await sameOpenDocument(target, doc.documentId)) { await fileActionError("Close the destination tab first."); return; }
  try {
    const moved = await doc.move(target);
    invalidateUrlContext(path.dirname(previous)); invalidateUrlContext(path.dirname(target));
    history.moved(previousDisplay, target);
    moveRecentDocument(recentOS, process.platform, previousDisplay, target);
    applySettings({ recents: settings.recents.map(file => file === previousDisplay ? target : file), pinnedPaths: settings.pinnedPaths.map(file => pinTarget(file) === previous ? target : file) });
    send("smd:saved", moved); syncLayout(); updateTitle();
    if (path.dirname(previous) !== path.dirname(target) && hasRelativeResources(doc.text)) {
      await dialog.showMessageBox(context().win, { type: "info", message: "Relative links and images may need updating in this folder." });
    }
  } catch (error) { await showOperationError(context(), "Couldn’t move the file.", error); }
}

function openLink(href: string, intent: OpenIntent = "edit", newTab = false, current = currentSession(), host = context(), keyboard = false): Promise<boolean> {
  return openDocumentLink(href, intent, newTab, current, {
    external: url => shell.openExternal(url),
    // Reveal only. A link never launches the file it names.
    unsupported: (file, folder) => {
      const definition = commandDefinition("reveal")!;
      void dialog.showMessageBox(host.win, {
        type: "info", message: folder ? "This link points to a folder." : "SimpleMD can’t open this kind of file.", detail: path.basename(file),
        buttons: ["OK", process.platform === "darwin" ? definition.macLabel! : definition.label], defaultId: 0, cancelId: 0,
      }).then(({ response }) => { if (response === 1) shell.showItemInFolder(file); });
    },
    open: (file, intent, inPlace, id, location, logicalPath) => openFile(file, intent, inPlace, id, host, keyboard && location?.kind === "heading" ? { ...location, focus: true } : location, logicalPath),
  });
}

async function togglePanes(axis: "horizontal" | "vertical"): Promise<void> {
  const layout = context().layout;
  const active = layout.active;
  if (!active) return;
  if (layout.state.panes.length === 2) {
    layout.split(axis, layout.state.axis === axis ? active.documentId : layout.state.panes.find(p => p !== active)!.documentId);
  } else {
    let companion = layout.state.tabs.find(id => id !== active.documentId);
    if (companion === undefined) {
      const empty = registry.create(null, "", "edit");
      const payload = await payloadFor(empty);
      attachDocument(context(), empty, "background");
      send("smd:doc", payload);
      companion = empty.documentId;
    }
    layout.split(axis, companion);
  }
  syncLayout();
}
async function moveTabToWindow(): Promise<void> {
  if (!context().layout.active) return;
  await transition(moveTabWindow);
}
async function moveTabWindow(): Promise<void> {
  const origin = context();
  const doc = currentSession();
  const buffer = await requestFlush(doc);
  if (!buffer || buffer.pendingImage) return;
  const target = createDocumentWindow();
  await windowScope.run(target, async () => {
    await present(await payloadFor(doc));
    reveal();
  });
  origin.dormant.delete(doc.documentId);
  origin.layout.remove(doc.documentId);
  releaseStream(doc.documentId);
  windowScope.run(origin, () => { send("smd:closed", doc.documentId); syncLayout(); });
  if (!origin.layout.state.tabs.length) origin.win.destroy();
}
function releaseQuitWindows(): void {
  quitting = false;
  releaseWindows(windows.values(), (host, value) => sendTo(host, "smd:transition", value));
  documents.resume();
}

async function settleAllWindows(): Promise<boolean> {
  await documents.pause();
  return settleWindows(windows.values(), (host, value) => sendTo(host, "smd:transition", value), host => windowScope.run(host, async () => {
    for (const id of [...host.layout.state.tabs]) {
      if (!(await settle(registry.get(id)!, host))) { trace(`quit-cancelled document=${id}`); return false; }
    }
    return true;
  }));
}

async function newDocumentWindow(): Promise<void> {
  if (documents.paused) return;
  await documents.run(() => {
    const host = createDocumentWindow();
    return windowScope.run(host, () => transition(createNewDocument, host));
  });
}

function runCommand(cmd: Command, target = context().layout.active?.documentId): void {
  const current = target === undefined ? undefined : registry.get(target);
  if (current?.reviewLocked && reviewMutation(cmd)) return;
  switch (cmd) {
    case "copy-path": if (current?.displayPath) clipboard.writeText(current.displayPath); return;
    case "copy-relative-path": if (current?.path) void copyRelativePath(current.path, value => clipboard.writeText(value), message => { void dialog.showMessageBox({ type: "info", message }); }); return;
    case "duplicate-file": if (current) void documents.run(() => transition(() => duplicateFile(current))); return;
    case "rename-move": if (current?.path) void documents.run(() => transition(() => renameMove(current))); return;
    case "share": if (current) void documents.run(() => transition(async () => {
      if (await settle(current, context(), "share") && current.path && !current.dirty && !current.conflict) shareDocument(context().win, current.path);
    })); return;
    case "reopen-closed-tab": void documents.run(async () => {
      let file: string | undefined;
      while ((file = closedTabs.take())) {
        if (await fs.promises.stat(file).then(stat => stat.isFile(), () => false)) {
          const previousTabs = new Set([...windows.values()].flatMap(host => host.layout.state.tabs));
          await openCurrentFile(file, fileOpenIntent(file), false, undefined, context(), false, opensInSource(file), { otherPane: false });
          for (const host of windows.values()) for (const id of host.layout.state.tabs) {
            if (!previousTabs.has(id) && registry.get(id)?.displayPath === file && host.layout.isPinned(id)) pinTab(id, false, host);
          }
          break;
        }
      }
      refreshMenus();
    }); return;
    case "close-other-tabs":
    case "close-tabs-below": {
      const host = context();
      if (target !== undefined) void documents.run(() => closeTabs(tabsToClose(host.layout.state.tabs, host.layout.state.pinned ?? [], target, cmd === "close-tabs-below"), id => closeTab(id, host)));
      return;
    }
    case "default-markdown-app": void makeDefaultApp(); return;
    case "toggle-zen": applySettings({ zenMode: !settings.zenMode }); return;
    case "toggle-pin-tab": if (target !== undefined) pinTab(target, !context().layout.isPinned(target)); return;
    case "close-pinned-tab": {
      const host = context();
      if (target !== undefined && host.layout.isPinned(target)) void documents.run(() => closeTab(target, host, "forget"));
      return;
    }
    case "toggle-tab-sidebar": applySettings(sidebarToggle(settings)); return;
    case "close-tab": {
      const host = context();
      void documents.run(async () => {
        if (host.layout.state.tabs.length && target !== undefined) await closeTab(target, host);
        else if (!host.layout.state.tabs.length) finishClosedWindow(host);
      }).catch(error => showOperationError(host, "Couldn’t close the tab.", error));
      return;
    }
    case "mark-seen":
    case "toggle-head-changes":
    case "next-change":
    case "previous-change": send("smd:cmd", cmd, target); return;
    case "move-tab-window": void documents.run(moveTabToWindow); return;
    case "next-tab": context().layout.cycle(1); syncLayout(); return;
    case "previous-tab": context().layout.cycle(-1); syncLayout(); return;
    case "last-active-tab": if (context().layout.switchToLastActive()) syncLayout(); return;
    case "focus-pane": context().layout.focusOther(); syncLayout(); return;
    case "split-panes":
    case "stack-panes": void documents.run(() => togglePanes(cmd === "split-panes" ? "horizontal" : "vertical")); return;
    case "preferences":
      settingsWindow?.open();
      return;
    case "new":
      void newDoc();
      return;
    case "reveal":
      if (current?.path) shell.showItemInFolder(current.path);
      return;
    case "mode-read":
    case "mode-live":
    case "mode-split":
    case "mode-source":
      reveal();
      send("smd:cmd", cmd, target);
      return;
    case "zoom-in":
    case "zoom-out":
    case "zoom-reset":
      applySettings({ zoom: cmd === "zoom-reset" ? 1 : settings.zoom + (cmd === "zoom-in" ? 0.2 : -0.2) });
      return;
    default:
      reveal();
      send("smd:cmd", cmd, target);
  }
}

let exportModule: typeof import("./export-job.js") | undefined;
let exportJobs: ReturnType<typeof import("./export-job.js")["createExportJobs"]> | undefined;
async function getExportJobs() {
  exportModule ??= await import("./export-job.js");
  return exportJobs ??= exportModule.createExportJobs(here, () => settings, renderBlocks, resourcePolicy);
}
let dragExports: DragExports | undefined;
let remoteImagePolicyVersion = 0;
async function getDragExports() {
  if (dragExports) return dragExports;
  const { DragExports } = await import("./drag-export.js");
  return dragExports ??= new DragExports(undefined, () => remoteImagePolicyVersion);
}

async function exportDocumentBytes(source: ExportSource, format: ExportFormat): Promise<Buffer> {
  const jobs = await getExportJobs();
  return format === "pdf" ? jobs.makePdf(source) : Buffer.from(await jobs.makeHtml(source));
}

async function saveExport(source: ExportSource, format: ExportFormat): Promise<void> {
  const win = context().win;
  const result = await saveDocumentExport(source, format, async filename => {
    const answer = await dialog.showSaveDialog(win, {
      defaultPath: path.join(source.path ? path.dirname(source.path) : app.getPath("documents"), filename),
      filters: [{ name: format.toUpperCase(), extensions: [format] }],
    });
    return answer.canceled ? undefined : answer.filePath;
  }, snapshot => exportDocumentBytes(snapshot, format));
  if (result) shell.showItemInFolder(result);
}

async function printDoc(source: ExportSource): Promise<void> {
  const jobs = await getExportJobs();
  await jobs.withPrintWindow(
    source,
    (pw, _doc, settings) => new Promise<void>((resolve, reject) => pw.webContents.print({ printBackground: true, pageSize: paperSize(settings.paperSize, app.getSystemLocale()) }, (ok, reason) =>
      ok || /cancel/i.test(reason) ? resolve() : reject(new Error(reason || "Printing failed.")))),
  );
}

const pendingExports = new Set<Promise<void>>();
async function trackExport(operation: () => Promise<void>): Promise<void> {
  const pending = operation();
  pendingExports.add(pending);
  try { await pending; }
  finally { pendingExports.delete(pending); }
}

function runExport(host: WindowContext, message: string, operation: () => Promise<void>): Promise<void> {
  if (documents.paused) return Promise.reject(new Error("SimpleMD is quitting. Try again."));
  return trackExport(() => retryExport(host, message, operation));
}

async function retryExport(host: WindowContext, message: string, operation: () => Promise<void>): Promise<void> {
  for (;;) {
    try { await operation(); return; }
    catch (error) {
      if (host.win.isDestroyed() || quitting) return;
      const { response } = await dialog.showMessageBox(host.win, {
        type: "error", message, detail: fileErrorDetail(error, "write"),
        buttons: ["Try Again", "Cancel"], defaultId: 0, cancelId: 1,
      });
      if (response !== 0) return;
    }
  }
}

function actualLoginItem(): boolean {
  if (!app.isPackaged || testProfile) return false;
  if (process.platform === "linux") return readLinuxLogin(app.getPath("home"), process.execPath);
  return loginEnabled(process.platform, app.getLoginItemSettings({ path: process.execPath, args: ["--background"] }));
}
function applyLoginItem(enabled: boolean): void {
  if (!app.isPackaged || testProfile) throw new Error("Launch at Login requires an installed release.");
  if (process.platform === "linux") {
    const desktop = linuxLoginFile(app.getPath("home"));
    if (enabled) {
      fs.mkdirSync(path.dirname(desktop), { recursive: true });
      fs.writeFileSync(desktop, `[Desktop Entry]\nType=Application\nName=SimpleMD\nExec="${process.execPath}" --background\nX-GNOME-Autostart-enabled=true\n`);
    } else fs.rmSync(desktop, { force: true });
  } else app.setLoginItemSettings({ openAtLogin: enabled, args: ["--background"] });
}

function trayMenu(): Electron.Menu {
  const radio = <K extends keyof Settings>(label: string, key: K, value: Settings[K]) => ({
    label,
    type: "radio" as const,
    checked: settings[key] === value,
    click: () => applySettings({ [key]: value } as Partial<Settings>),
  });
  return Menu.buildFromTemplate([
    { label: "Settings…", click: () => runCommand("preferences") },
    { type: "separator" },
    { label: "New File", click: () => runCommand("new") },
    { label: "Open…", click: () => void openDialog() },
    { type: "separator" },
    {
      label: "Editing Mode",
      submenu: [radio("Live Preview", "mode", "live"), radio("Side by Side", "mode", "split"), radio("Source", "mode", "source")],
    },
    {
      label: "Appearance",
      submenu: [radio("System", "theme", "system"), radio("Light", "theme", "light"), radio("Dark", "theme", "dark")],
    },
    { type: "separator" },
    {
      label: "Launch at Login",
      type: "checkbox",
      checked: settings.launchAtLogin,
      click: (item) => {
        try { applySettingsFromUI({ launchAtLogin: item.checked }); }
        catch (error) {
          console.error("simplemd: launch at login failed", error);
          void dialog.showMessageBox({ type: "error", message: "Couldn’t change Launch at Login.", detail: error instanceof Error && error.message.startsWith("Launch at Login") ? error.message : "Check your system’s login items settings." });
        }
      },
    },
    { label: "Quit SimpleMD", click: () => app.quit() },
  ]);
}

function createTray(): void {
  // Only macOS tints a template image; elsewhere a black glyph vanishes on a dark taskbar.
  const icon = nativeImage.createFromPath(path.join(here, "assets", process.platform === "darwin" ? "trayTemplate.png" : "tray.png"));
  icon.setTemplateImage(true);
  tray = new Tray(icon);
  tray.setToolTip("SimpleMD");
  tray.setContextMenu(trayMenu());
  tray.on("click", () => {
    if (!context().win.isDestroyed() && context().win.isVisible() && context().win.isFocused()) void hideWindow();
    else reveal();
  });
}

function mainSender(e: Electron.IpcMainEvent | Electron.IpcMainInvokeEvent): boolean {
  return !quitting && !!context().win && !context().win.isDestroyed() && e.sender === context().win.webContents && e.senderFrame === context().win.webContents.mainFrame;
}

function ipcSession(value: unknown): DocumentSession {
  if (!isDocumentId(value) || !context().layout.has(value)) throw new Error("This document has been replaced.");
  const doc = registry.get(value);
  if (!doc) throw new Error("Unknown document.");
  return doc;
}

function ipcDocument(value: unknown): DocumentId { return ipcSession(value).documentId; }

function ipcRevision(doc: DocumentSession, value: unknown): RevisionId {
  if (!isRevisionId(value) || !doc.isCurrent(value)) throw new Error("Stale document revision.");
  return value;
}

function ipcIntent(value: unknown): OpenIntent {
  if (value === undefined || value === "read") return "read";
  if (value === "edit") return "edit";
  throw new TypeError("Unsupported open intent.");
}

// The development driver can hold exactly one render reply before its revision is checked.
let holdRenderReply: (() => Promise<void>) | undefined;

function registerIpc(): void {
  const handle = (channel: string, use: (...args: unknown[]) => unknown) => {
    ipcMain.handle(channel, (e, ...args: unknown[]) => {
      const host = windows.get(e.sender.id);
      if (!host || e.senderFrame !== e.sender.mainFrame || quitting) throw new Error("Untrusted IPC sender.");
      return windowScope.run(host, () => use(...args));
    });
  };
  const on = (channel: string, use: (e: Electron.IpcMainEvent, ...args: unknown[]) => void) => {
    ipcMain.on(channel, (e, ...args: unknown[]) => {
      const host = windows.get(e.sender.id);
      if (host && e.senderFrame === e.sender.mainFrame && !quitting) windowScope.run(host, () => use(e, ...args));
    });
  };
  on("smd:chrome-visible", (_event, visible: unknown) => {
    if (process.platform === "darwin" && typeof visible === "boolean") context().win.setWindowButtonVisibility(!settings.zenMode || visible);
  });
  handle("smd:move-tab", (id, pinned, before) => {
    const tab = ipcDocument(id);
    if (typeof pinned !== "boolean" || before !== undefined && !isDocumentId(before)) throw new TypeError("Invalid tab move.");
    if (before !== undefined) ipcDocument(before);
    pinTab(tab, pinned, context(), before);
  });
  handle("smd:activate-tab", id => { context().layout.activate(ipcDocument(id)); syncLayout(); });
  handle("smd:focus-pane", id => {
    if (!isPaneId(id)) throw new TypeError("Invalid pane.");
    context().layout.focus(id); syncLayout();
    return context().layout.active?.documentId;
  });
  handle("smd:wake", async id => {
    const host = context(), doc = ipcSession(id);
    if (!host.dormant.has(doc.documentId)) throw new Error("This document is already open.");
    const ownsTab = () => host.dormant.has(doc.documentId) && host.layout.has(doc.documentId) && registry.get(doc.documentId) === doc;
    while (ownsTab()) {
      const file = doc.path;
      try { return await payloadFor(doc, !doc.dirty && !doc.conflict, doc.text, doc.intent, host, undefined, () => ownsTab() && doc.path === file); }
      catch (error) {
        // Save As can change the path during Wake. Restart only while this window still owns the pin.
        if (doc.path === file) throw error;
      }
    }
    throw new Error("This document has been replaced.");
  });
  handle("smd:close-tab", id => { const host = context(); const doc = ipcSession(id); return documents.run(() => closeTab(doc.documentId, host)); });
  handle("smd:tab-context-menu", async id => {
    const host = context();
    const doc = ipcSession(id);
    const action = (cmd: Command) => () => windowScope.run(host, () => runCommand(cmd, doc.documentId));
    const menu = Menu.buildFromTemplate([
      { label: "Copy Path", enabled: !!doc.path, click: action("copy-path") },
      { label: "Copy Relative Path", enabled: !!doc.path, click: action("copy-relative-path") },
      { label: "Duplicate…", click: action("duplicate-file") },
      { label: "Rename or Move…", enabled: !!doc.path, click: action("rename-move") },
      { label: "Close Other Tabs", click: action("close-other-tabs") },
      { label: settings.tabStyle === "sidebar" ? "Close Tabs Below" : "Close Tabs to the Right", click: action("close-tabs-below") },
      { type: "separator" },
      { label: host.layout.isPinned(doc.documentId) ? "Unpin Tab" : "Pin Tab", enabled: !!doc.path, click: () => windowScope.run(host, () => pinTab(doc.documentId, !host.layout.isPinned(doc.documentId), host)) },
      { label: host.layout.isPinned(doc.documentId) ? "Close Pinned Tab" : "Close Tab", click: () => { void windowScope.run(host, () => documents.run(async () => host.layout.has(doc.documentId) ? closeTab(doc.documentId, host, "forget") : false)); } },
      { label: "Move Tab to New Window", click: () => { void windowScope.run(host, () => documents.run(async () => {
        if (!host.layout.has(doc.documentId)) return;
        host.layout.activate(doc.documentId); syncLayout(); await moveTabToWindow();
      })); } },
      { label: process.platform === "darwin" ? "Reveal in Finder" : "Show in File Manager", enabled: !!doc.path, click: () => { if (doc.path) shell.showItemInFolder(doc.path); } },
    ]);
    menu.popup({ window: host.win });
  });
  handle("smd:ready", () => {
    trace("renderer-ready");
    const host = context();
    sendTo(host, "smd:performance-tracing", testProfile && process.env.SMD_PERF === "1");
    host.rendererReady = true;
    if (host.needsRestore) void restoreDocumentWindow(host).catch(error => showOperationError(host, "Couldn’t restore the document window.", error));
    // A document that is already prepared is sent as soon as the window counts as loaded, which is
    // before this reply leaves. The settings go ahead of it, so its pane opens in the saved mode.
    sendTo(context(), "smd:settings", settings);
    context().markLoaded();
    notifyTypographyChange(host);
    return { settings, platform: process.platform, accent: systemAccent() };
  });
  on("smd:pane-mode", (_e, id, mode) => {
    if (!isPaneId(id) || !context().layout.state.panes.some(p => p.paneId === id) || (mode !== "read" && mode !== "live" && mode !== "source" && mode !== "split")) return;
    if (context().paneModes.get(id) === mode) return;
    context().paneModes.set(id, mode); refreshMenus();
  });
  on("smd:release-view", (_e, id) => { if (isDocumentId(id) && context().layout.has(id)) releaseDocumentDelta(id); });
  on("smd:editing", (e, id: unknown) => {
    const doc = currentSession();
    if (!mainSender(e) || !doc || id !== doc.documentId) return;
    doc.intent = "edit";
    if (process.platform === "darwin" && !app.dock?.isVisible()) void app.dock?.show();
  });
  on("smd:perf-marker", (e, id: unknown, marker: unknown, rendererEpochMs: unknown) => {
    const doc = currentSession();
    if (testProfile && mainSender(e) && doc && id === doc.documentId && typeof marker === "string" &&
        ["renderer-receive", "renderer-mount", "first-readable", "fully-highlighted", "diagrams-ready", "ready-for-input", "editor-preload", "editor-ready"].includes(marker)) {
      perfMark(marker, { documentId: id, path: doc.displayPath,
        rendererEpochMs: typeof rendererEpochMs === "number" && Number.isFinite(rendererEpochMs) ? rendererEpochMs : null,
        receiverEpochMs: performance.timeOrigin + performance.now(), windowVisible: context().win.isVisible() });
    }
  });
  on("smd:pin-mounted", (e, id: unknown) => {
    if (mainSender(e) && isDocumentId(id)) context().dormant.delete(id);
  });
  on("smd:document-ready", (e, id: unknown) => {
    if (mainSender(e) && isDocumentId(id) && id === currentSession()?.documentId) {
      firstDocumentPaint.resolve();
      documentWaiters.get(`${e.sender.id}:${id}`)?.forEach(done => done());
    }
  });
  on("smd:flush-response", (e, id: unknown, r: unknown) => {
    if (!mainSender(e) || !isRequestId(id) || !r || typeof r !== "object") return;
    if (!("text" in r) || !isDocumentText(r.text) || !("dirty" in r) || typeof r.dirty !== "boolean" ||
        !("documentId" in r) || !isDocumentId(r.documentId) || !("conflict" in r) || typeof r.conflict !== "boolean" || !("revisionId" in r) || !isRevisionId(r.revisionId)) return;
    flushWaiters.respond(e.sender.id, id, { text: r.text, dirty: r.dirty, documentId: r.documentId, revisionId: r.revisionId, conflict: r.conflict, unavailable: "unavailable" in r && r.unavailable === true, pendingImage: "pendingImage" in r && r.pendingImage === true });
  });
  on("smd:dirty", (e, value: unknown, id: unknown, revision: unknown) => {
    if (!mainSender(e) || !isDocumentId(id) || !context().layout.has(id) || typeof value !== "boolean" || !isRevisionId(revision)) return;
    const doc = ipcSession(id);
    if (!doc.isCurrent(revision)) return;
    doc.dirty = value;
    updateTitle();
  });
  handle("smd:review-lock", (id, locked, revision) => {
    const doc = ipcSession(id), host = context();
    if (typeof locked !== "boolean") throw new TypeError("Expected review lock state.");
    return documents.run(async () => {
      const accepted = host.layout.has(doc.documentId) && (!locked || isRevisionId(revision) && doc.isCurrent(revision)) && doc.setReviewLocked(locked);
      sendTo(host, "smd:review-lock", doc.documentId, doc.reviewLocked);
      refreshMenus();
      return accepted;
    });
  });
  handle("smd:edit", (change, id, revision) => {
    if (!isDocumentId(id) || !context().layout.has(id) || !isRevisionId(revision)) return false;
    const owner = context().layout.state.panes.find(pane => pane.documentId === id);
    const doc = ipcSession(id);
    if (doc.stdinStreaming) return false;
    const dirty = doc.dirty;
    const deliberate = !!owner && context().paneModes.get(owner.paneId) === "read";
    const beforeCpu = traceEditIpc ? process.cpuUsage() : undefined;
    const accepted = typeof change === "string" ? isDocumentText(change) && doc.edit(change, revision, deliberate)
      : doc.editDelta(change, revision, deliberate);
    if (accepted) {
      updateRecovery(doc);
      if (dirty !== doc.dirty && doc === currentSession()) updateTitle();
    }
    if (beforeCpu) {
      const cpu = process.cpuUsage(beforeCpu);
      const snapshot = typeof change === "string";
      let textBytes = snapshot ? Buffer.byteLength(change) : 0;
      if (accepted && !snapshot && change && typeof change === "object" && "changes" in change && Array.isArray(change.changes)) {
        for (const span of change.changes as import("../shared/document-edit.js").TextChange[]) textBytes += Buffer.byteLength(span.insert);
      }
      perfMark("edit-ipc", { documentId: id, revisionId: revision, accepted, snapshot, textBytes, mainCpuUs: cpu.user + cpu.system });
    }
    return accepted;
  });
  handle("smd:next-blocks", (stream, id) => {
    const doc = ipcSession(id);
    if (typeof stream !== "number" || !Number.isSafeInteger(stream) || stream < 1) throw new TypeError("Expected render stream.");
    return nextBlocks(stream, { sender: context().win.webContents.id, documentId: doc.documentId, revisionId: doc.revisionId });
  });
  handle("smd:render-blocks", async (id, revision, known) => {
    const doc = ipcSession(id);
    const revisionId = ipcRevision(doc, revision);
    const text = doc.text;
    const out = await doc.render(revisionId, async () => {
      const result = await (doc.stdinStreaming ? renderFollowBlocks(text, isMdxDocument(doc)) : renderBlocks(text, doc.path, isMdxDocument(doc)));
      if (holdRenderReply) await holdRenderReply();
      return result;
    });
    trace("render-done");
    return documentDelta(doc.documentId, out, known !== true);
  });
  handle("smd:mdx-ranges", async (id, revision) => {
    const doc = ipcSession(id);
    const revisionId = ipcRevision(doc, revision);
    const text = doc.text;
    const out = await doc.render(revisionId, () => mdxRanges(text));
    trace("mdx-ranges-done");
    return out;
  });
  handle("smd:render-fragment", (value, id, revision) => {
    const text = ipcText(value);
    const doc = ipcSession(id);
    return doc.render(ipcRevision(doc, revision), () => renderFragment(text, doc.path ? path.dirname(doc.path) : undefined));
  });
  handle("smd:save", (value, forceDialog, id, recreate = false) => {
    const text = ipcText(value);
    if (typeof forceDialog !== "boolean" || typeof recreate !== "boolean") throw new TypeError("Expected save option.");
    const documentId = ipcDocument(id);
    return saveText(text, forceDialog, documentId, context(), recreate, true)
      .catch(error => { throw new Error(fileErrorDetail(error, "write"), { cause: error }); });
  });
  handle("smd:accept-disk", async (value, id, automatic, revision) => {
    const doc = ipcSession(id);
    const expected = isRevisionId(revision) ? revision : undefined;
    const change = isRequestId(value) && expected !== undefined ? value : ipcText(value);
    try {
      const accepted = await runDocumentIo(doc, signal => doc.acceptDisk(change, automatic === true, expected, signal));
      if (accepted) updateRecovery(doc);
      return accepted;
    } catch (error) { throw new Error(fileErrorDetail(error, "write"), { cause: error }); }
  });
  handle("smd:changes", async (id, revision) => {
    const doc = ipcSession(id);
    const revisionId = ipcRevision(doc, revision);
    const baseline = doc.baseline;
    const generation = doc.baselineGeneration;
    const changes = baseline ? await doc.render(revisionId, () => blockChanges(baseline.text, doc.text, doc.path, `${doc.documentId}:${generation}`)) : { changed: [], deleted: [] };
    if (generation !== doc.baselineGeneration) throw new Error("The change baseline was replaced.");
    return { kind: baseline?.kind ?? null, generation, changes };
  });
  handle("smd:mark-seen", (id, revision, watchOnly) => {
    const doc = ipcSession(id);
    if (!isRevisionId(revision) || !doc.isCurrent(revision) || (watchOnly === true && doc.baseline?.kind !== "watch")) return false;
    doc.markSeen();
    if (doc.gitStatus.available) doc.gitStatus = { available: true, active: false };
    refreshMenus();
    return true;
  });
  handle("smd:git-status", id => ipcSession(id).gitStatus);
  handle("smd:head-changes", async (id, enabled) => {
    if (typeof enabled !== "boolean") throw new TypeError("Expected change view option.");
    const doc = ipcSession(id);
    const generation = doc.baselineGeneration;
    const file = doc.path;
    if (enabled) {
      const { readGitBaseline } = await import("./git-baseline.js");
      const result = await readGitBaseline(doc.baseline?.kind === "head" ? doc.baselinePath ?? file : file);
      if (doc.path !== file || registry.get(doc.documentId) !== doc || generation !== doc.baselineGeneration) throw new Error("The document or change baseline was replaced.");
      doc.gitStatus = result.available ? { available: true, active: true } : result;
      if (result.available) doc.setHeadBaseline(result.text);
    } else {
      doc.markSeen();
      if (doc.gitStatus.available) doc.gitStatus = { available: true, active: false };
    }
    refreshMenus();
    return doc.gitStatus;
  });
  handle("smd:prose-counts", (selection, mdx, id, revision, selectedText) => {
    const doc = ipcSession(id);
    const revisionId = ipcRevision(doc, revision);
    const text = doc.text;
    if (!isDocumentText(text) || typeof mdx !== "boolean") throw new TypeError("Invalid count source.");
    if (selectedText !== undefined && (typeof selectedText !== "string" || selectedText.length > 50_000_000)) throw new TypeError("Invalid selected prose.");
    let range: { from: number; to: number } | undefined;
    if (selection !== undefined) {
      if (typeof selection !== "object" || selection === null || !("from" in selection) || !("to" in selection) || typeof selection.from !== "number" || typeof selection.to !== "number" || !Number.isSafeInteger(selection.from) || !Number.isSafeInteger(selection.to) || selection.from < 0 || selection.to < selection.from || selection.to > text.length) throw new TypeError("Invalid count selection.");
      range = { from: selection.from, to: selection.to };
    }
    return doc.render(revisionId, () => proseCounts(doc.documentId, revisionId, text, range, mdx, selectedText));
  });
  handle("smd:default-app-status", () => defaultAppStatus());
  // Writing commands use the current native menu for availability and dispatch.
  handle("smd:menu-commands", () => {
    const menu = Menu.getApplicationMenu();
    return commandDefinitions.flatMap(definition => {
      const item = menu?.getMenuItemById(definition.id);
      return item && !item.role && paletteCommand(definition.id) && item.visible ? [{ id: definition.id, enabled: item.enabled, label: item.label }] : [];
    });
  });
  handle("smd:invoke-menu", id => {
    if (typeof id !== "string" || !paletteCommand(id) || !commandDefinitions.some(definition => definition.id === id)) throw new TypeError("Invalid command.");
    const item = Menu.getApplicationMenu()?.getMenuItemById(id);
    if (item?.enabled && item.visible && !item.role) item.click(item, context().win, { triggeredByAccelerator: false });
  });
  handle("smd:check-local-links", async (id, revision) => {
    const doc = ipcSession(id), file = doc.path;
    const result = await doc.render(ipcRevision(doc, revision), () => checkLinks(doc.text, file, isMdxDocument(doc), doc.logicalPath));
    if (doc.path !== file) throw new Error("The document moved during the link check.");
    return result;
  });
  handle("smd:clipboard-render", async (value, id, revision) => {
    const text = ipcText(value), doc = ipcSession(id);
    const rendered = await doc.render(ipcRevision(doc, revision), () => renderBlocks(text, doc.path, isMdxDocument(doc)));
    return rendered.blocks;
  });
  handle("smd:paste-markdown", async id => {
    const doc = ipcSession(id);
    if (doc.reviewLocked || doc.readOnlyReason || !["live", "source", "split"].includes(context().paneModes.get(context().mainPane.paneId) ?? "read") || currentSession() !== doc) return null;
    const { pasteAsMarkdown } = await import("../shared/html-to-markdown.js");
    const items = await clipboard.read();
    const html = items.find(item => item.types.includes("text/html"));
    const plain = items.find(item => item.types.includes("text/plain"));
    const [markup, text] = await Promise.all([
      html?.getType("text/html").then(blob => blob.text()) ?? "",
      plain?.getType("text/plain").then(blob => blob.text()) ?? clipboard.readText(),
    ]);
    return doc.reviewLocked ? null : pasteAsMarkdown(markup, text);
  });
  handle("smd:read-image-status", async (url, id) => {
    const doc = ipcSession(id);
    if (!doc.path || typeof url !== "string" || url.length > 8192 || !url.startsWith("file:")) return "blocked";
    try { await containedLocalFile(url, documentAuthorizationContext(doc.path, doc.logicalPath)); return "missing"; }
    catch (error) {
      return (error as NodeJS.ErrnoException).code === "ENOENT" || (error as NodeJS.ErrnoException).code === "ENOTDIR" ? "missing" : "blocked";
    }
  });
  handle("smd:clipboard-write", (text, html) => {
    if (typeof text !== "string" || text.length > 50_000_000 || html !== undefined && (typeof html !== "string" || html.length > 50_000_000)) throw new TypeError("Invalid clipboard content.");
    if (html === undefined) return clipboard.writeText(text);
    return clipboard.write([new ClipboardItem({ "text/plain": text, "text/html": html })]);
  });
  handle("smd:pick-image", async id => {
    const doc = ipcSession(id);
    if (!doc.path || doc.reviewLocked || doc.readOnlyReason) return null;
    const file = doc.path;
    const result = await dialog.showOpenDialog(context().win, { properties: ["openFile"], filters: [{ name: "Images", extensions: IMAGE_EXTENSIONS }] });
    const image = result.filePaths[0];
    if (result.canceled || !image) return null;
    return documents.run(async () => registry.get(doc.documentId) === doc && doc.path === file && !doc.reviewLocked && !doc.readOnlyReason
      ? insertDocumentImage(file, image, settings.imageFolder) : null);
  });
  handle("smd:drop-image", (image, id) => {
    const source = ipcPath(image);
    return documents.run(() => {
      const doc = ipcSession(id);
      return doc.path && !doc.reviewLocked && !doc.readOnlyReason ? insertDocumentImage(doc.path, source, settings.imageFolder) : Promise.resolve(null);
    });
  });
  handle("smd:save-image", (bytes, ext, id) => {
    const documentId = ipcDocument(id);
    if (typeof ext !== "string" || !isImageUpload(bytes, ext)) throw new TypeError("Invalid image.");
    return documents.run(() => {
      const doc = ipcSession(documentId);
      return doc.path && !doc.reviewLocked && !doc.readOnlyReason ? saveImageNextTo(doc.path, bytes, ext, settings.imageFolder) : Promise.resolve(null);
    });
  });
  handle("smd:quickly-query", async (raw, scope, request) => {
    const host = context();
    if (typeof raw !== "string" || raw.length > 256 || (scope !== "repo" && scope !== "everywhere") || !Number.isSafeInteger(request)) throw new TypeError("Invalid search.");
    host.quickly?.cancel();
    const generation = host.quicklyGeneration = (host.quicklyGeneration ?? 0) + 1;
    const { QuicklySearch } = await import("./open-quickly.js");
    if (host.win.isDestroyed() || host.quicklyGeneration !== generation) return [];
    host.quickly ??= new QuicklySearch(currentSession(host)?.path ?? null, undefined, history.searchFiles(settings.recents));
    const tabs = host.layout.state.tabs.flatMap(id => { const file = registry.get(id)?.path; return file ? [{ path: file, source: "tab" as const }] : []; });
    const matches = await host.quickly.search(raw, scope, tabs, matches => { if (host.quicklyGeneration === generation) sendTo(host, "smd:quickly-results", request, matches); });
    return host.quicklyGeneration === generation ? matches : [];
  });
  on("smd:quickly-close", () => {
    const host = context(); host.quicklyGeneration = (host.quicklyGeneration ?? 0) + 1;
    host.quickly?.close(); host.quickly = undefined;
  });
  handle("smd:quickly-open", (file, otherPane) => {
    const host = context();
    const target = ipcPath(file);
    if (!isMarkdown(target)) throw new TypeError("Invalid Markdown path.");
    return documents.run(() => openCurrentFile(target, "read", false, undefined, host, false, false, { otherPane: otherPane === true }));
  });
  handle("smd:folder-files", async id => {
    const file = ipcSession(id).displayPath;
    return file && settings.folderFiles ? (await import("./folder-files.js")).listFolderFiles(file) : null;
  });
  handle("smd:open-dialog", openDialog);
  handle("smd:save-copy", (value, id) => {
    const doc = ipcSession(id), text = ipcText(value);
    if (text !== doc.text) throw new Error("Stale document text.");
    return saveDocumentCopy(doc, context(), text);
  });
  handle("smd:open-path", async (p, intent, id, inPlace, alias) => {
    const documentId = inPlace === true ? ipcDocument(id) : undefined;
    const file = ipcPath(p);
    const openIntent = ipcIntent(intent);
    const host = context();
    const logical = documentId !== undefined && alias !== undefined ? ipcPath(alias) : undefined;
    // History reopens the checked path. Reuse the original spelling only while it names that file.
    const logicalPath = logical && await fs.promises.realpath(logical).catch(() => null) === file ? logical : undefined;
    return openFile(file, openIntent, inPlace === true, documentId, host, undefined, logicalPath);
  });
  handle("smd:open-link", (href, intent, id, newTab, keyboard) => openLink(ipcHref(href), ipcIntent(intent), newTab === true, ipcSession(id), context(), keyboard === true));
  handle("smd:find-read", readFindText);
  handle("smd:find-write", text => {
    const value = ipcText(text);
    if (value.length > 64 * 1024) throw new RangeError("Find text is too large.");
    return writeFindText(value);
  });
  handle("smd:context-menu", async (input, id, fragment, viewImage, copyTable) => {
    const host = context();
    const doc = ipcSession(id);
    const native = host.nativeContext;
    host.nativeContext = undefined;
    if (!native || JSON.stringify(input) !== JSON.stringify(native)) throw new Error("Stale context menu request.");
    const c = await validateContext(input, documentAuthorizationContext(doc.path, doc.logicalPath));
    const heading = !c.editable && typeof fragment === "string" && fragment.length <= 8192 && /^#[^\s\u0000-\u001f\u007f]*$/.test(fragment) ? fragment : null;
    const relative = heading && doc.path ? await relativeGitPath(doc.path) : null;
    if (!host.layout.has(doc.documentId) || host.win.isDestroyed()) return null;
    return new Promise<ContextResult>(resolve => {
      let result: ContextResult = null;
      const menu = Menu.buildFromTemplate(contextTemplate(c, {
        replace: word => { result = { kind: "spelling", replacement: word }; },
        dictionary: word => { host.win.webContents.session.addWordToSpellCheckerDictionary(word); },
        open: (url, newTab) => {
          if (url.startsWith("#")) result = { kind: "fragment", href: url };
          else void windowScope.run(host, () => openLink(url, doc.intent, newTab, doc, host));
        },
        copy: text => { void clipboard.writeText(text); },
        copyTable: !c.editable && copyTable === true ? () => { result = { kind: "copy-table" }; } : undefined,
        viewImage: !c.editable && viewImage === true ? () => { result = { kind: "view-image" }; } : undefined,
        copyHeading: heading ? () => { void clipboard.writeText(heading); } : undefined,
        copyRelativeHeading: heading && relative ? () => {
          const linkPath = relative.replaceAll("\\", "/").replace(/[%#?\s]/g, character => encodeURIComponent(character));
          void clipboard.writeText(linkPath + heading);
        } : undefined,
        reveal: url => { void containedLocalFile(url, documentAuthorizationContext(doc.path, doc.logicalPath)).then(file => shell.showItemInFolder(file)).catch(() => {}); },
        lookup: () => host.win.webContents.showDefinitionForSelection(),
        share: doc.path ? () => windowScope.run(host, () => runCommand("share", doc.documentId)) : undefined,
      }));
      menu.popup({ window: host.win, callback: () => resolve(result) });
    });
  });
  handle("smd:set-settings", patch => applySettingsFromUI(validateEditorSettings(patch)));
  handle("smd:prepare-drag-export", (value, id, revision, format) => {
    const text = ipcText(value);
    const doc = ipcSession(id);
    if (!doc.path && (doc.stdinStreaming || doc.stdinBaseline !== undefined)) return null;
    const revisionId = ipcRevision(doc, revision);
    if (text !== doc.text || (format !== "html" && format !== "pdf")) throw new TypeError("Invalid export source or format.");
    const source = captureExportSource(doc, text);
    return documents.run(() => doc.render(revisionId, async () =>
      (await getDragExports()).prepare(doc.documentId, revisionId, await suggestExportName(source, format), format, () => exportDocumentBytes(source, format))));
  });
  on("smd:start-drag-export", (event, id, revision, token) => {
    try {
      const doc = ipcSession(id);
      const revisionId = ipcRevision(doc, revision);
      if (typeof token !== "string") throw new TypeError("Invalid export token.");
      const exports = dragExports;
      if (!exports) throw new Error("Prepare an export before dragging.");
      const file = exports.take(token, doc.documentId, revisionId);
      void app.getFileIcon(file, { size: "small" }).then(icon => {
        if (event.sender.isDestroyed() || !doc.isCurrent(revisionId)) return;
        event.sender.startDrag({ file: exports.take(token, doc.documentId, revisionId), icon });
      }).catch(error => showOperationError(context(), "Couldn’t drag the exported file.", error));
    } catch (error) { void showOperationError(context(), "Couldn’t drag the exported file.", error); }
  });
  for (const format of ["pdf", "html"] as const) handle(`smd:export-${format}`, (value, id) => {
    const host = context(), doc = ipcSession(id);
    const source = captureExportSource(doc, ipcText(value));
    return runExport(host, `Couldn’t export “${source.name}” as ${format.toUpperCase()}.`, () => saveExport(source, format));
  });
  handle("smd:print", (value, id) => {
    const host = context(), doc = ipcSession(id);
    const source = captureExportSource(doc, ipcText(value));
    return runExport(host, `Couldn’t print “${source.name}”.`, () => printDoc(source));
  });
  ipcMain.on("smd:print-ready", (e, error: unknown) => {
    if (e.senderFrame === e.sender.mainFrame) exportModule?.printWaiters.get(e.sender.id)?.(typeof error === "string" ? error : undefined);
  });
  on("smd:hide", (e, id: unknown) => { if (mainSender(e) && id === context().mainPane.documentId) void hideWindow(); });
  on("smd:command", (e, cmd: unknown, id: unknown) => {
    if (!mainSender(e) || typeof cmd !== "string" || !isDocumentId(id) || (!context().layout.has(id) && context().layout.state.tabs.length)) return;
    const commands: readonly string[] = ["copy-path", "copy-relative-path", "duplicate-file", "rename-move", "reopen-closed-tab", "close-other-tabs", "close-tabs-below", "default-markdown-app", "share", "open-quickly", "toggle-zen", "toggle-pin-tab", "close-pinned-tab", "toggle-tab-sidebar", "mark-seen", "toggle-head-changes", "next-change", "previous-change", "follow-tail", "open-tasks", "close-tab", "move-tab-window", "next-tab", "previous-tab", "last-active-tab", "split-panes", "stack-panes", "focus-pane", "preferences", "new", "save", "save-as", "toggle-edit", "mode-read", "mode-live", "mode-split", "mode-source", "undo", "redo", "find-next", "find-previous", "find", "use-selection-find", "palette", "outline", "zoom-in", "zoom-out", "zoom-reset", "export-pdf", "export-html", "print", "nav-back", "nav-forward", "toggle-task", "reveal", "format-bold", "format-italic", "format-link", "format-code", "format-strike"];
    if (commands.includes(cmd)) runCommand(cmd as Command, id);
  });
}

function hardenSession(): void {
  resourcePolicy.install(session.defaultSession);
  session.defaultSession.setPermissionCheckHandler(() => false);
  session.defaultSession.setPermissionRequestHandler((_wc, _permission, callback) => callback(false));
  app.on("web-contents-created", (_e, contents) => {
    contents.on("will-attach-webview", (event) => event.preventDefault());
  });
}

const dispatchCli: CliDispatch = async (request, stdin, closed, signal, follow) => {
  if (documents.paused || quitting) throw new Error("SimpleMD is quitting. Try again.");
  if (request.command === "export") {
    await trackExport(async () => {
      await checkExportDestination(request.output, request.overwrite);
      const input = await fs.promises.realpath(request.path);
      const { text, readOnlyReason } = await readDocument(input);
      if (readOnlyReason === ENCODING_NOTICE) throw new Error(ENCODING_NOTICE);
      const output = await fs.promises.realpath(request.output).catch(() => path.resolve(request.output));
      if (input === output) throw new Error("Export cannot replace its input.");
      const source = { path: input, name: path.basename(request.path), text };
      const data = await exportDocumentBytes(source, request.format);
      if (signal.aborted) throw new Error("CLI disconnected.");
      await writeExportAtomic(request.output, data, request.overwrite);
    });
    return;
  }
  if (request.command === "open-many") {
    const { openCliBatch } = await import("./cli-open.js");
    return openCliBatch(request.files, (file, done) => dispatchCli({ ...file, id: request.id, command: "open", wait: request.wait }, "", done, signal), closed);
  }
  return documents.run(async () => {
    if (signal.aborted) throw new Error("CLI disconnected.");
    if (!context() || context().win.isDestroyed()) createDocumentWindow();
    let host = frontmost;
    let doc: DocumentSession | undefined;
    if (request.command === "follow") {
      if (!follow) throw new Error("Missing stdin stream.");
      const previous = host;
      const suggested = currentSession(host)?.path;
      if (host.layout.state.tabs.length) {
        host = createDocumentWindow();
        frontmost = previous;
      }
      const session = registry.create(null, "", "read", FOLLOW_NOTICE);
      const id = session.documentId;
      session.stdinStreaming = true;
      session.displayName = request.name;
      session.suggestedFolder = suggested ? path.dirname(suggested) : undefined;
      host.win.showInactive();
      try {
        await present(await payloadFor(session, false, "", "read", host), host);
      } catch (error) {
        host.layout.remove(id);
        registry.remove(id);
        sendTo(host, "smd:closed", id);
        syncLayout(host);
        if (!host.layout.state.tabs.length) finishClosedWindow(host);
        throw error;
      }
      follow.subscribe(async (text, done) => {
        const owner = () => [...windows.values()].find(window => window.layout.has(id) && !(signal.aborted && window.quitFrozen));
        if (!owner()) return;
        let rendered: Awaited<ReturnType<typeof renderFollowBlocks>> | undefined;
        try {
          if (text !== session.text) rendered = await renderFollowBlocks(text, isMdxDocument(session));
        } catch (error) {
          done = true;
          throw error;
        } finally {
          const target = owner();
          if (target && registry.get(id) === session) {
            if (text !== session.text) session.edit(text, makeRevisionId(session.revisionId + 1));
            session.stdinStreaming = !done;
            if (done) session.stdinBaseline = text;
            session.readOnlyReason = done ? undefined : FOLLOW_NOTICE;
            session.dirty = done && !!text;
            sendTo(target, "smd:follow", id, {
              text, done, revisionId: session.revisionId, blocks: rendered?.blocks, mdx: rendered?.mdx,
            } satisfies FollowUpdate);
            if (done && currentSession(target) === session) { updateTitle(target); refreshMenus(); }
          }
        }
      });
      if (!signal.aborted) return cliWaiters.add(id, closed);
      return;
    }
    if (request.command === "stdin") {
      if (Buffer.byteLength(stdin) !== request.length || stdin.includes("\0")) throw new Error("Invalid stdin text.");
      const suggestedFolder = currentSession(host)?.path ? path.dirname(currentSession(host).path!) : undefined;
      if (settings.openIn === "window" && host.layout.state.tabs.length) host = createDocumentWindow();
      doc = registry.create(null, stdin, "edit"); doc.suggestedFolder = suggestedFolder; doc.displayName = request.name; doc.dirty = stdin.length > 0;
      updateRecovery(doc);
      const payload = await payloadFor(doc, false, doc.text, "edit", host);
      if (request.wait) payload.initialMode = "source";
      reveal(host); await present(payload, host);
    } else {
      const { cliOpenTarget } = await import("./cli-open.js");
      const target = await cliOpenTarget(request.path, request.create ?? false);
      if (target.kind === "draft") {
        if (request.location.kind === "heading") throw new Error(`Heading not found: #${request.location.heading}`);
        for (const candidate of windows.values()) for (const id of candidate.layout.state.tabs) {
          const session = registry.get(id);
          if (session?.draftPath === target.path) { host = candidate; doc = session; }
        }
        if (doc) { host.layout.activate(doc.documentId); syncLayout(host); reveal(host); }
        else {
          if (settings.openIn === "window" && host.layout.state.tabs.length) host = createDocumentWindow();
          doc = registry.create(null, "", "edit"); doc.draftPath = target.path; doc.displayName = path.basename(target.path);
          const payload = await payloadFor(doc, false, doc.text, "edit", host); payload.initialMode = "source";
          reveal(host); await present(payload, host);
        }
        sendTo(host, "smd:navigate", doc.documentId, request.location);
        if (request.wait && !signal.aborted) return cliWaiters.add(doc.documentId, closed);
        return;
      }
      if (request.location.kind === "heading") {
        const { cliFileError, requireHeading } = await import("./cli-open.js");
        const input = await fs.promises.realpath(request.path).catch(error => { throw cliFileError(request.path, error); });
        const source = await readDocument(input).catch(error => { throw cliFileError(request.path, error); });
        if (source.readOnlyReason === ENCODING_NOTICE) throw cliFileError(request.path, new Error(ENCODING_NOTICE));
        requireHeading((await renderBlocks(source.text, input, /\.mdx$/i.test(input))).blocks, request.location.heading);
      }
      const location = request.location.kind === "start" ? undefined : request.location;
      const intent = fileOpenIntent(request.path, request.wait, location);
      const source = opensInSource(request.path, request.wait, location);
      if (!(await openCurrentFile(request.path, intent, false, undefined, host, true, source, undefined, false, location))) throw new Error("The file could not be opened.");
      const canonical = await fs.promises.realpath(request.path);
      for (const candidate of windows.values()) {
        for (const id of candidate.layout.state.tabs) {
          const session = registry.get(id);
          if (session?.path && await fs.promises.realpath(session.path).catch(() => null) === canonical) { host = candidate; doc = session; break; }
        }
        if (doc) break;
      }
      if (!doc) throw new Error("The document closed before acceptance.");
      if (request.follow) sendTo(host, "smd:command", "follow-tail", doc.documentId);
    }
    if (request.wait && !signal.aborted) return cliWaiters.add(doc.documentId, closed);
  });
};
let urlRefusalShown = false;
function rejectedOpenUrl(error: unknown): void {
  console.error("simplemd: rejected open URL", error instanceof Error ? error.message : String(error));
  // One at a time and then a pause, because a web page can fire this scheme in a loop.
  if (urlRefusalShown || testProfile) return;
  urlRefusalShown = true;
  void app.whenReady()
    .then(() => dialog.showMessageBox({ type: "info", message: "SimpleMD couldn’t open that link.", detail: "A simplemd link can only open a Markdown file that exists and that SimpleMD can read." }))
    .finally(() => setTimeout(() => { urlRefusalShown = false; }, 10_000));
}

async function openUrl(target: Extract<OpenRequest, { kind: "url" }>): Promise<boolean> {
  try {
    const canonical = await fs.promises.realpath(target.path);
    if (!/\.(?:md|markdown|mdown|mkd|mdx)$/i.test(canonical) || !(await fs.promises.stat(canonical)).isFile()) throw new Error("Unsupported URL file.");
    await dispatchCli({ id: "url", command: "open", path: canonical, location: target.location, wait: false }, "", () => {}, new AbortController().signal);
    return true;
  } catch (error) { rejectedOpenUrl(error); return false; }
}

function scheduleCliServer(): void {
  if (cliStartup || quitting) return;
  cliStartup = new Promise<void>(resolve => setImmediate(resolve)).then(async () => {
    if (quitting) return;
    trace("cli-start");
    const { startOptionalCliServer } = await import("./cli-server.js");
    if (quitting) return;
    const binary = testProfile && process.platform === "win32" ? path.join(app.getAppPath(), "native/target/cli-tests/release/simplemd.exe") : bundledCli();
    const server = await startOptionalCliServer({ binary, profile: testProfile ? app.getPath("userData") : undefined, dispatch: dispatchCli });
    if (quitting) server?.close();
    else cliServer = server;
    trace(server ? "cli-ready" : "cli-unavailable");
  }).catch(error => { console.error("simplemd: CLI unavailable", error); trace("cli-unavailable"); });
}

async function prepareQuit(): Promise<void> {
  trace("quit-cleanup-start");
  await cleanupForQuit({
    starting: cliStartup,
    pendingExports,
    closeRecovery: () => recovery.close(),
    disposeExports: async () => { await dragExports?.dispose(); },
    closeWaiters: () => cliWaiters.closeAll(),
    transport: () => cliServer,
    disposeRenderer,
    report: error => console.error("simplemd: quit cleanup failed", error),
    finish() {
      quitting = true;
      trace("quit-worker-stopped");
      configStore().close();
      settingsWindow?.close();
      flushSettings();
      history.flush();
      updates?.stop();
      tray?.destroy();
      tray = undefined;
      registry.dispose();
      trace("quit-resources-closed");
      for (const host of windows.values()) if (!host.win.isDestroyed()) host.win.destroy();
      trace("quit-window-destroyed");
    },
  });
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  settings = loadSettings();
  showTypographyNotice = configStore().typeDefaultsMigrated;
  const openedAtLaunch: string[] = [];
  const pendingOpens = new OpenRequests(async request => {
    const file = request.path;
    const opened = request.kind === "url" ? await openUrl(request) : await openFile(file, launchIntent(file));
    if (opened && pinRestore) openedAtLaunch.push(path.resolve(file));
    return opened;
  });
  const launchOpens = openArgs(process.argv, process.cwd(), rejectedOpenUrl);
  pendingOpens.add(launchOpens);
  if (launchOpens[0]?.kind === "file") prefetchLaunchFile(launchOpens[0].path);
  if (settings.pinnedPaths.length) pinRestore = { pins: new PinRestore(settings.pinnedPaths, loadPin), restored: [] };
  let startupComplete = false;
  app.on("open-url", (event, value) => { event.preventDefault(); pendingOpens.add(urlOpenRequest(value, rejectedOpenUrl)); });

  app.setAboutPanelOptions({ applicationName: "SimpleMD", copyright: "© Jonathan Ray Reed. MIT License." });

  app.on("second-instance", (_e, argv, cwd) => {
    const hasUrl = argv.some(arg => /^simplemd:/i.test(arg));
    const newWindow = !hasUrl && argv.includes("--new-window");
    if (newWindow) void newDocumentWindow();
    const requests = openArgs(argv, cwd, rejectedOpenUrl);
    pendingOpens.add(requests);
    if (!hasUrl && !newWindow && !requests.length && startupComplete) reveal();
  });
  app.on("open-file", (e, file) => {
    e.preventDefault();
    // Finder names the document before the app is ready. The first one starts rendering now.
    if (!app.isReady() && !pendingOpens.size) prefetchLaunchFile(file);
    pendingOpens.add([{ kind: "file", path: file }]);
  });
  let quitRequest: Promise<boolean> | undefined;
  app.on("before-quit", (e) => {
    if (quitting || !app.isReady()) return;
    e.preventDefault();
    if (quitRequest || updateQuitting || updates?.installOnQuit()) return;
    quitRequest = quitAfterSettle({
      settle: settleAllWindows,
      cleanup: prepareQuit,
      cancel: releaseQuitWindows,
      exit: () => app.exit(0),
    }).finally(() => { quitRequest = undefined; });
    void quitRequest.catch(error => showOperationError(context(), "Couldn’t quit SimpleMD.", error));
  });
  app.on("will-quit", () => {
    cliServer?.close();
    registry.dispose();
    flushSettings();
    disposeRenderer();
  });
  app.on("activate", () => {
    if (!quitting) reveal();
  });
  app.on("window-all-closed", () => {});

  void app.whenReady().then(async () => {
    trace("app-ready");
    const recheckFiles = () => { if (!quitting) registry.revalidate(true); };
    powerMonitor.on("resume", recheckFiles);
    powerMonitor.on("unlock-screen", recheckFiles);
    nativeTheme.themeSource = settings.theme;
    session.defaultSession.setSpellCheckerEnabled(settings.spellcheck);
    hardenSession();
    registerIpc();
    settings.systemAccent = systemAccent();
    settingsWindow = createSettingsWindow({ here, config: configStore(), apply: applySettingsFromUI, login: actualLoginItem,
      defaultApp: makeDefaultApp,
      isDefaultApp: defaultAppStatus,
      openConfig: () => documents.run(async () => {
        const file = configStore().file;
        // Config is deliberately opened as plain source, despite its extensionless name.
        if (!frontmost || frontmost.win.isDestroyed()) createDocumentWindow();
        await openCurrentFile(file, "edit", false, undefined, frontmost, true, true);
      }),
      revealConfig: () => shell.showItemInFolder(configStore().file),
    });
    let lastConfigProblem = "";
    configStore().watch(value => {
      applySettings(value, false);
      // Whoever just saved a bad line hears about it without opening Settings.
      const problem = configProblem(configStore().document.issues);
      if (problem && problem !== lastConfigProblem) notify(problem);
      lastConfigProblem = problem;
    });
    nativeTheme.on("updated", () => applySettings({}, false));
    if (process.platform === "darwin") {
      const accentSubscription = systemPreferences.subscribeNotification("AppleColorPreferencesChangedNotification", () => { if (!quitting) applySettings({}, false); });
      app.once("will-quit", () => systemPreferences.unsubscribeNotification(accentSubscription));
    } else if (process.platform === "win32") systemPreferences.on("accent-color-changed", () => { if (!quitting) applySettings({}, false); });
    createDocumentWindow();
    trace("window-created");
    // A login launch stays invisible until the first file open; a real launch shows its skeleton
    // immediately (backgroundColor, not a white flash) and the first document swaps in over it.
    // A launch that names a document always shows its window, so the system is asked about a login launch only when none was named.
    const backgroundLaunch = !pendingOpens.size && (
      process.argv.includes("--background") ||
      (process.platform === "darwin" && app.isPackaged && app.getLoginItemSettings().wasOpenedAtLogin));
    if (backgroundLaunch && process.platform === "darwin") app.dock?.hide();
    if (!backgroundLaunch) reveal();
    context().win.webContents.once("did-finish-load", () => trace("page-loaded"));
    if (pinRestore) {
      pinRestore.host = context();
      if (!pendingOpens.size) {
        // No document was asked for, so the last pin goes on screen, as before. The other pins wait in the tab strip.
        await pinRestore.pins.settled;
        const shown = pinRestore.pins.last();
        if (shown) {
          pinRestore.pins.skip(shown);
          pinRestore.restored.push(shown);
          await documents.run(() => openCurrentFile(shown, "read", false, undefined, context(), false, false, undefined, true));
        }
      }
    }
    await pendingOpens.start();
    // A prepared document that no open took leaves a stream nobody may continue.
    void launchPrefetch.discard()?.then(rendered => { if (rendered.stream !== undefined) abandonStream(rendered.stream); }, () => {});
    await finishPinRestore(openedAtLaunch);
    // Startup can finish without a painted note when no file opens or the renderer fails.
    firstDocumentPaint.resolve();
    createTray();
    refreshMenus();
    trace("tray-ready");
    startupComplete = true;
    void offerCrashRecovery(context()).catch(error =>
      showOperationError(context(), "Couldn’t open crash recovery.", error));
    // File and URL opens have painted. Blank and background launches wait for the renderer,
    // then yield an idle tick. CLI imports and runtime probes never gate the first window.
    void context().loaded.then(scheduleCliServer);
    if (app.isPackaged) void context().loaded.then(async () => {
      const { createUpdater } = await import("./updater.js");
      if (quitting) return;
      updates = createUpdater(() => settings.autoUpdate, async () => {
        if (quitRequest || quitting) return false;
        updateQuitting = true;
        return settleAllWindows();
      }, () => {
        if (!updateQuitting) return;
        updateQuitting = false;
        releaseQuitWindows();
      }, refreshMenus, prepareQuit, undefined, notify);
      void updates.check();
    });
    const drive = process.env.SMD_DRIVE;
    if (drive && !app.isPackaged) {
      try {
        await context().loaded;
        // The test driver never loads in an installed app.
        const { runDriver } = await import("./driver.js");
        let renderHeld: ReturnType<typeof Promise.withResolvers<void>> | undefined;
        let renderResume: ReturnType<typeof Promise.withResolvers<void>> | undefined;
        const outcome = await runDriver(context().win, drive, async (target) => {
          const flushed = await requestFlush();
          const doc = flushed && registry.get(flushed.documentId);
          if (!doc) throw new Error("The renderer did not provide export text.");
          await fs.promises.writeFile(target, await exportDocumentBytes(captureExportSource(doc, flushed.text), "pdf"));
        }, async (target) => {
          const flushed = await requestFlush();
          const doc = flushed && registry.get(flushed.documentId);
          if (!doc) throw new Error("The renderer did not provide export text.");
          await fs.promises.writeFile(target, await exportDocumentBytes(captureExportSource(doc, flushed.text), "html"));
        }, () => app.quit(), async () => {
          const flushed = await requestFlush();
          if (!flushed || !(await documents.run(() => saveText(flushed.text, false, flushed.documentId)))) {
            throw new Error("The document could not be saved.");
          }
        }, undefined, async action => {
          if (action === "hold") {
            const held = renderHeld = Promise.withResolvers<void>();
            const resume = renderResume = Promise.withResolvers<void>();
            holdRenderReply = () => {
              holdRenderReply = undefined;
              held.resolve();
              return resume.promise;
            };
          } else if (action === "held") await renderHeld?.promise;
          else renderResume?.resolve();
        });
        if (outcome === "menu-quit") return;
        await prepareQuit();
        app.exit(0);
      } catch (err) {
        console.error("simple-md: driver failed", err);
        await prepareQuit();
        app.exit(1);
      }
    }
  }).catch(error => { console.error("simplemd: startup failed", error); cliServer?.close(); app.exit(1); });
}
