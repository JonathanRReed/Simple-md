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
