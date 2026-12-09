import { mock } from "bun:test";
import { EventEmitter } from "node:events";
import fs from "node:fs";
import path from "node:path";
const root = process.argv[2]!;
Object.defineProperty(process, "platform", { value: "linux" });
Object.defineProperty(process, "resourcesPath", { value: root });
process.env.APPIMAGE = "fixture";
const metadataFile = path.join(root, "app-update.yml");
fs.writeFileSync(metadataFile, "publisherName: [Example Publisher]\n");
const notices: string[] = [];
let answer = 1;
mock.module("electron", () => ({ app: { isPackaged: true, getPath: () => root }, dialog: { showMessageBox: async (options: { message: string }) => { notices.push(options.message); return { response: answer }; } }, autoUpdater: new EventEmitter() }));
const native = new EventEmitter();
let checks = 0, launches = 0;
const updater = Object.assign(native, {
  setFeedURL() {},
  checkForUpdates: async () => { checks++; if (checks === 1) throw new Error("offline"); return { isUpdateAvailable: true }; },
  downloadUpdate: async () => { native.emit("update-downloaded"); },
  quitAndInstall: () => { launches++; native.emit("error", new Error("installer launch failed")); },
});
mock.module("electron-updater", () => ({ default: { autoUpdater: updater } }));
const { createUpdater } = await import("../../src/main/updater");
let settles = 0, releases = 0, quitStarted = 0;
const stateFile = path.join(root, "update-check.json");
fs.writeFileSync(stateFile, JSON.stringify(Date.now()).padEnd(1024));
const controller = createUpdater(() => true, async () => { settles++; return true; }, () => { releases++; }, () => {}, async () => { quitStarted++; });
fs.unlinkSync(stateFile);
await controller.check();
await controller.check(true);
await controller.install();
if (Number(checks) !== 0 || Number(launches) !== 0 || !notices.some(message => message.includes("unavailable on Linux"))) throw new Error("AppImage updates must be disabled");

Object.defineProperty(process, "platform", { value: "win32" });
for (const metadata of ["provider: github", "publisherName: []", "publisherName: [' ']", "publisherName: 123", "publisherName: [broken"]) {
  fs.writeFileSync(metadataFile, metadata);
  await controller.check();
  await controller.check(true);
}
await controller.install();
if (Number(checks) !== 0 || Number(launches) !== 0 || !notices.some(message => message.includes("require a signed release"))) throw new Error("Invalid or missing Windows publisher allowed updates");
fs.writeFileSync(metadataFile, "publisherName: [Example Publisher]\n");
await controller.check();
if (fs.existsSync(path.join(root, "update-check.json"))) throw new Error("A failed check consumed the daily allowance");
await controller.check();
if (checks !== 2 || !fs.existsSync(path.join(root, "update-check.json")) || !controller.menu().installEnabled) throw new Error("The automatic retry did not download the update");
await controller.install();
if (quitStarted !== 0 || settles !== 1 || launches !== 1 || releases !== 1 || !notices.some(message => message.startsWith("Couldn’t install the update."))) throw new Error("An installer failure did not restore the app");
updater.checkForUpdates = async () => { throw new Error("net::ERR_INTERNET_DISCONNECTED"); };
await controller.check(true);
if (notices.at(-1) !== "You appear to be offline. Connect, then check again.") throw new Error("An offline check did not say so");
updater.checkForUpdates = async () => ({ isUpdateAvailable: true });
answer = 0;
await controller.check(true);
if (Number(launches) !== 2) throw new Error("Restart Now did not start the installer");
controller.stop();
console.log("passed");
