import { readProfileFile } from "./profile-read.js";
import { UpdateInstall, installMacUpdate } from "./update-install.js";
import { updateMenu, type UpdateState } from "../shared/update-state.js";
import { app, dialog, autoUpdater as nativeUpdater } from "electron";
import fs from "node:fs";
import path from "node:path";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { updateDecision, updateInterval } from "../shared/update-policy.js";

async function verifyUpdateSignature(): Promise<void> {
  await promisify(execFile)("/usr/bin/codesign", ["--verify", "--strict",
    // The leading "=" makes codesign read an inline requirement, not a file path.
    '-R=anchor apple generic and certificate leaf[subject.OU] = "AJ9VWBRNZN"', path.resolve(process.execPath, "../../..")]);
}

async function hasWindowsPublisher(file: string): Promise<boolean> {
  try {
    const { parse } = await import("yaml");
    const metadata = parse(readProfileFile(file, 16 * 1024).toString("utf8")) as { publisherName?: unknown } | null;
    const name = metadata?.publisherName;
    const publishers = Array.isArray(name) ? name : [name];
    return publishers.length > 0 && publishers.every(name => typeof name === "string" && name.trim().length > 0);
  } catch { return false; }
}

const OFFLINE = /net::ERR_(?:INTERNET_DISCONNECTED|NAME_NOT_RESOLVED|NETWORK_CHANGED|CONNECTION|TIMED_OUT)|ENOTFOUND|ECONNREFUSED|ETIMEDOUT|ENETUNREACH|EAI_AGAIN/;

export function createUpdater(enabled: () => boolean, beforeInstall: () => Promise<boolean>, release: () => void, changed: () => void, beginQuit: () => Promise<void>, verifySignature = verifyUpdateSignature, progress: (message: string) => void = () => {}) {
  const stateFile = path.join(app.getPath("userData"), "update-check.json");
  let lastCheck = 0;
  try {
    const value: unknown = JSON.parse(readProfileFile(stateFile, 1024).toString("utf8"));
    if (typeof value === "number" && Number.isFinite(value) && value >= 0) lastCheck = value;
  } catch { /* no saved check time yet */ }
  let signedMac = false;
  let busy = false;
  let stopped = false;
  let downloaded = false;
  let announced = false;
  let state: UpdateState = { kind: "idle" };
  const setState = (next: UpdateState) => { state = next; changed(); };
  let cancelStaging: (() => void) | undefined;
  let updater: typeof import("electron-updater")["autoUpdater"] | undefined;
  const notice = (message: string) => dialog.showMessageBox({ type: "info", message, buttons: ["OK"] });
  const installation = new UpdateInstall({ settle: beforeInstall, release, failed(error) {
    cancelStaging?.(); cancelStaging = undefined;
    nativeUpdater.removeListener("before-quit-for-update", nativeQuit);
    setState({ kind: "error", message: "Install Failed" });
    console.error("simplemd: update install failed", error);
    void notice("Couldn’t install the update. Try again, or download it from GitHub Releases.");
  } });
  const nativeQuit = () => { void beginQuit().then(() => app.exit(0), error => installation.failed(error)); };
  async function check(manual = false): Promise<void> {
    if (busy || stopped || installation.active) return;
    busy = true;
    let restartNow = false;
    // A manual check that takes more than a moment says that it is still working.
    const slow = manual ? setTimeout(() => progress("Checking for updates…"), 1000) : undefined;
    try {
      const metadataFile = path.join(process.resourcesPath, "app-update.yml");
      const gate = { packaged: app.isPackaged, metadata: fs.existsSync(metadataFile), platform: process.platform,
        enabled: enabled(), manual, now: Date.now(), lastCheck };
      let signed = signedMac;
      if (updateDecision({ ...gate, signed: true }) === "check") {
        if (process.platform === "darwin" && !signedMac) {
          try { await verifySignature(); signedMac = true; }
          catch { /* unsigned: updates stay off */ }
        }
        signed = process.platform === "win32" ? await hasWindowsPublisher(metadataFile) : signedMac;
      }
      const decision = updateDecision({ ...gate, signed });
      if (decision !== "check") {
        if (manual) {
          let message = "Install a signed release from GitHub to use in-app updates.";
          if (process.platform === "linux") message = "In-app updates are unavailable on Linux. Manage DEB installations through your package manager.";
          else if (decision === "unsigned") message = "In-app updates require a signed release. Download updates from GitHub Releases.";
          await notice(message);
        }
        return;
      }
      if (!updater) {
        const { default: module } = await import("electron-updater");
        updater = module.autoUpdater;
        updater.autoDownload = false;
        updater.autoInstallOnAppQuit = false;
        updater.allowPrerelease = false;
        updater.allowDowngrade = false;
        updater.disableDifferentialDownload = true;
        // Pin the provider in code. No renderer or user config can supply another feed.
        updater.setFeedURL({ provider: "github", owner: "JonathanRReed", repo: "Simple-md" });
        updater.on("error", error => {
          console.error("simplemd: update failed", error.message);
          if (installation.active) installation.failed(error);
          else setState({ kind: "error", message: "Check Failed" });
        });
        updater.on("update-downloaded", () => { downloaded = true; if (!installation.active) setState({ kind: "ready" }); });
      }
      if (stopped) return;
      setState({ kind: "checking" });
      const result = await updater.checkForUpdates();
      clearTimeout(slow);
      if (result?.isUpdateAvailable && (manual || enabled()) && !stopped) {
        setState({ kind: "downloading" });
        if (manual) progress("Downloading the update…");
        await updater.downloadUpdate();
      }
      if (stopped) return;
      setState({ kind: downloaded ? "ready" : "current" });
      // Failed checks and failed downloads do not consume the daily allowance.
      lastCheck = Date.now();
      fs.writeFileSync(stateFile, JSON.stringify(lastCheck), { mode: 0o600 });
      // Windows keeps the item under Help.
      const menu = process.platform === "darwin" ? "app" : "Help";
      if (manual && downloaded) {
        const { response } = await dialog.showMessageBox({ type: "info", message: "The update is ready.", detail: `Restart now, or choose Restart to Install Update from the ${menu} menu later.`, buttons: ["Restart Now", "Later"], defaultId: 1, cancelId: 1 });
        restartNow = response === 0;
      } else if (manual) await notice("SimpleMD is up to date.");
      else if (downloaded && !announced) progress(`An update is ready. Restart from the ${menu} menu to install it.`);
      announced ||= downloaded;
    } catch (error) {
      setState({ kind: "error", message: "Check Failed" });
      console.error("simplemd: update check failed", error);
      if (manual && !stopped) await notice(OFFLINE.test(String(error)) ? "You appear to be offline. Connect, then check again." : "Couldn’t check for updates. Try again later.");
    } finally { clearTimeout(slow); busy = false; }
    if (restartNow) await restart();
  }
  async function restart(): Promise<void> {
    if (installation.active || !updater) return;
    const installer = updater;
    setState({ kind: "installing" });
    await installation.start(async () => {
      if (process.platform === "darwin") {
        await stageMacUpdate();
        await installMacUpdate({ cleanup: beginQuit, install: () => installer.quitAndInstall(false, true), exit: () => app.exit(0) });
      }
      else { nativeUpdater.once("before-quit-for-update", nativeQuit); installer.quitAndInstall(false, true); }
    });
    if (!installation.active && state.kind === "installing") setState({ kind: "ready" });
  }
  function stageMacUpdate(): Promise<void> {
    return new Promise((resolve, reject) => {
      const finish = (error?: Error) => {
        clearTimeout(timer);
        nativeUpdater.removeListener("update-downloaded", ready);
        cancelStaging = undefined;
        if (error) reject(error); else resolve();
      };
      const ready = () => finish();
      const timer = setTimeout(() => finish(new Error("macOS did not finish preparing the update. Try again.")), 60_000);
      cancelStaging = () => finish(new Error("Update preparation stopped."));
      nativeUpdater.once("update-downloaded", ready);
      try { nativeUpdater.checkForUpdates(); }
      catch (error) { finish(error instanceof Error ? error : new Error(String(error))); }
    });
  }
  const timer = setInterval(() => { void check(); }, updateInterval);
  timer.unref();
  return {
    menu: () => updateMenu(state, downloaded),
    check,
    async install(): Promise<void> {
      if (installation.active) return;
      if (!downloaded || !updater) { await notice("No update is ready. Choose Check for Updates first."); return; }
      const { response } = await dialog.showMessageBox({ type: "question", message: "Restart SimpleMD to install the update?", buttons: ["Cancel", "Restart"], defaultId: 0, cancelId: 0 });
      if (response !== 1) return;
      await restart();
    },
    stop() { stopped = true; cancelStaging?.(); nativeUpdater.removeListener("before-quit-for-update", nativeQuit); clearInterval(timer); },
  };
}
