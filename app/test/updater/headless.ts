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
const electronUpdater = new EventEmitter();
let exits = 0;
const exited = Promise.withResolvers<void>();
mock.module("electron", () => ({ app: { isPackaged: true, getPath: () => root, exit() { exits++; exited.resolve(); }, quit() {} }, dialog: { showMessageBox: async (options: { message: string }) => { notices.push(options.message); return { response: answer }; } }, autoUpdater: electronUpdater }));
const native = new EventEmitter();
let checks = 0, launches = 0, downloads = 0, failInstall = true;
const launchOptions: boolean[][] = [];
const updater = Object.assign(native, {
  autoRunAppAfterInstall: true,
  setFeedURL() {},
  checkForUpdates: async () => { checks++; if (checks === 1) throw new Error("offline"); return { isUpdateAvailable: true }; },
  downloadUpdate: async () => { downloads++; native.emit("update-downloaded"); },
  quitAndInstall(silent: boolean, forceRun: boolean) {
    launchOptions.push([silent, forceRun, this.autoRunAppAfterInstall]);
    launches++;
    if (failInstall) native.emit("error", new Error("installer launch failed"));
    else setImmediate(() => electronUpdater.emit("before-quit-for-update"));
  },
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
if (Number(checks) !== 0 || Number(launches) !== 0 || controller.installOnQuit() || !notices.some(message => message.includes("unavailable on Linux"))) throw new Error("AppImage updates must be disabled");

Object.defineProperty(process, "platform", { value: "win32" });
for (const metadata of ["provider: github", "publisherName: []", "publisherName: [' ']", "publisherName: 123", "publisherName: [broken"]) {
  fs.writeFileSync(metadataFile, metadata);
  await controller.check();
  await controller.check(true);
}
await controller.install();
if (Number(checks) !== 0 || Number(launches) !== 0 || controller.installOnQuit() || !notices.some(message => message.includes("require a signed release"))) throw new Error("Invalid or missing Windows publisher allowed updates");
fs.writeFileSync(metadataFile, "publisherName: [Example Publisher]\n");
await controller.check();
if (fs.existsSync(path.join(root, "update-check.json"))) throw new Error("A failed check consumed the daily allowance");
await controller.check();
if (checks !== 2 || !fs.existsSync(path.join(root, "update-check.json")) || !controller.menu().installEnabled) throw new Error("The automatic retry did not download the update");
answer = 0;
await controller.install();
if (quitStarted !== 0 || settles !== 1 || launches !== 1 || releases !== 1 || !notices.some(message => message.startsWith("Couldn’t install the update."))) throw new Error("An installer failure did not restore the app");
updater.checkForUpdates = async () => { throw new Error("net::ERR_INTERNET_DISCONNECTED"); };
await controller.check(true);
if (notices.at(-1) !== "You appear to be offline. Connect, then check again.") throw new Error("An offline check did not say so");
updater.checkForUpdates = async () => ({ isUpdateAvailable: true });
answer = 0;
await controller.check(true);
if (Number(launches) !== 2 || launchOptions.at(-1)?.join(",") !== "false,true,true") throw new Error("Restart Now did not request a relaunch");
controller.stop();

const quitCalls: string[] = [];
let allowSettle = false;
answer = 1;
const manualOnly = createUpdater(() => false, async () => { quitCalls.push("settle"); return allowSettle; }, () => { quitCalls.push("release"); }, () => {}, async () => { quitCalls.push("cleanup"); });
updater.checkForUpdates = async () => { checks++; return { isUpdateAvailable: true }; };
const previousChecks = checks, previousDownloads = downloads;
await manualOnly.check();
if (checks !== previousChecks || downloads !== previousDownloads || manualOnly.installOnQuit()) throw new Error("Automatic updates ran despite the disabled preference");
await manualOnly.check(true);
if (downloads !== previousDownloads + 1 || !manualOnly.installOnQuit()) throw new Error("Normal quit did not take the manually downloaded update");
await new Promise(setImmediate);
if (quitCalls.join(",") !== "settle,release" || launches !== 2 || exits !== 0) throw new Error("Cancelled quit launched an update");
allowSettle = true;
failInstall = false;
if (!manualOnly.installOnQuit()) throw new Error("The cancelled quit did not leave the update ready");
await exited.promise;
if (quitCalls.join(",") !== "settle,release,settle,cleanup" || launchOptions.at(-1)?.join(",") !== "true,false,false" || Number(exits) !== 1) throw new Error("Normal quit did not install without relaunching");
manualOnly.stop();
console.log("passed");
