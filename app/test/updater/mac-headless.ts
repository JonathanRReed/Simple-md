import { mock } from "bun:test";
import { EventEmitter } from "node:events";
import fs from "node:fs";
import path from "node:path";
const root = process.argv[2]!;
const relaunch = process.argv[3] === "restart";
Object.defineProperty(process, "platform", { value: "darwin" });
Object.defineProperty(process, "resourcesPath", { value: root });
fs.writeFileSync(path.join(root, "app-update.yml"), "fixture");
const native = new EventEmitter();
let staged = () => {}, stages = 0, allowSettle = true;
const stage = Object.assign(native, { checkForUpdates() { stages++; staged(); } });
const notices: string[] = [], calls: string[] = [];
let exits = 0, cleanupAttempts = 0, checks = 0;
mock.module("electron", () => ({ app: { isPackaged: true, getPath: () => root, exit() { exits++; }, quit() { calls.push("quit-again"); } },
  dialog: { showMessageBox: async (options: { message: string; buttons?: string[] }) => { notices.push(options.message); return { response: options.buttons?.[0] === "Restart" ? 0 : 1 }; } }, autoUpdater: stage }));
const updater = Object.assign(new EventEmitter(), {
  autoInstallOnAppQuit: true,
  autoRunAppAfterInstall: true,
  setFeedURL() {},
  checkForUpdates: async () => { checks++; return { isUpdateAvailable: true }; },
  downloadUpdate: async () => { updater.emit("update-downloaded"); },
  quitAndInstall() { calls.push(this.autoRunAppAfterInstall ? "relaunch" : "quit"); },
});
mock.module("electron-updater", () => ({ default: { autoUpdater: updater } }));
const { createUpdater } = await import("../../src/main/updater");
const controller = createUpdater(() => true, async () => { calls.push("settle"); return allowSettle; }, () => { calls.push("release"); }, () => {}, async () => {
  calls.push("cleanup"); if (++cleanupAttempts === 1) throw new Error("cleanup failed");
}, async () => {});
const install = async () => {
  if (relaunch) await controller.install();
  else {
    if (!controller.installOnQuit()) throw new Error("Normal quit did not take the downloaded update");
    await new Promise(setImmediate);
  }
};
try {
  await controller.check(true);
  if (updater.autoInstallOnAppQuit) throw new Error(`Ordinary quit must never install: ${notices.join(";")}`);
  allowSettle = false;
  await install();
  if (stages !== 0 || calls.join(",") !== "settle,release" || !controller.menu().installEnabled) throw new Error("Cancelled settlement staged an update");
  calls.length = 0; allowSettle = true;
  const staging = new Promise<void>(resolve => { staged = resolve; });
  const first = install();
  await staging;
  if (calls.join(",") !== "settle") throw new Error("Staging did not wait for settlement or cleaned up resources early");
  native.emit("update-downloaded"); await first;
  // A failed install on quit still quits: it asks again and the failed update is skipped.
  const failed = relaunch ? "settle,cleanup,release" : "settle,cleanup,release,quit-again";
  if (calls.join(",") !== failed || !controller.menu().checkEnabled || !controller.menu().installEnabled) throw new Error("Cleanup failure did not restore update controls");
  if (native.listenerCount("before-quit-for-update") !== 0) throw new Error("Cleanup failure left a native quit observer armed");
  native.emit("before-quit-for-update");
  if (calls.join(",") !== failed) throw new Error("Cleanup failure armed Squirrel");
  if (notices.some(message => message.startsWith("Couldn’t install the update.")) !== relaunch) throw new Error("Only a requested restart reports a failed install");
  if (!relaunch && controller.installOnQuit()) throw new Error("A failed install would hold the next quit");
  await controller.check(true);
  if (checks !== 2) throw new Error("Check for Updates was stuck");
  staged = () => { queueMicrotask(() => native.emit("update-downloaded")); };
  await install();
  if (calls.slice(-3).join(",") !== `settle,cleanup,${relaunch ? "relaunch" : "quit"}` || exits !== 0) throw new Error("The installer used the wrong macOS quit path");
  console.log("passed");
} finally { controller.stop(); }
