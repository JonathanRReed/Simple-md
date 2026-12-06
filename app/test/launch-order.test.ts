import { expect, test } from "bun:test";
import fs from "node:fs";
import path from "node:path";

const main = fs.readFileSync(path.resolve(import.meta.dir, "../src/main/main.ts"), "utf8");
const at = (text: string, from = 0) => {
  const index = main.indexOf(text, from);
  expect(index).toBeGreaterThanOrEqual(0);
  return index;
};

test("the renderer has the saved settings before a prepared document can reach it", () => {
  // Marking the window loaded lets a waiting document go out at once, ahead of the ready reply.
  const ready = at('handle("smd:ready"');
  const settings = at('sendTo(context(), "smd:settings", settings);', ready);
  const loaded = at("context().markLoaded();", ready);
  expect(settings).toBeLessThan(loaded);
  expect(loaded).toBeLessThan(at("return { settings, platform: process.platform, accent: systemAccent() };", ready));
});

test("the launch document is read and sent to the worker before the app waits to become ready", () => {
  // Everything up to app.whenReady() runs before the window exists. The offer reads and dispatches inside the call.
  const offer = at("if (launchFiles[0]) prefetchLaunchFile(launchFiles[0]);");
  expect(offer).toBeLessThan(at("void app.whenReady().then("));
  expect(at("if (!app.isReady() && !pendingOpens.size) prefetchLaunchFile(file);")).toBeLessThan(at("void app.whenReady().then("));
  // The render is started with the stat the read already holds, so nothing waits before the worker has it.
  expect(main).toContain("return renderFromDisk(file, read.text, intent, () => undefined, read.stat);");
  expect(main).toContain("const stat = known !== undefined ? known : await fs.promises.stat(file).catch(() => null);");
  // Only an ordinary open of that file takes it: never a CLI open, and never one that replaces a document in place.
  expect(main).toContain("const early = cli || replaced !== undefined ? undefined : launchPrefetch.take(abs, intent);");
});
