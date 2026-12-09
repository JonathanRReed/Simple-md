import { expect, test } from "bun:test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { parseDefaultAppResults, defaultAppMessage, queryDefaultMarkdownApp, setDefaultMarkdownApp } from "../src/main/default-app";
import { flushSettings, patchSettings, sanitizeSettings, saveState, validateEditorSettings } from "../src/main/settings-store";
import { DEFAULT_SETTINGS } from "../src/shared/types";
test("default-app results distinguish success, system refusal, unregistered extensions and malformed helper output", () => {
  const results = [{ type: "net.daringfireball.markdown", extensions: ["md", "markdown", "mdown", "mkd"], handler: "/Applications/SimpleMD.app", success: true, error: null }, { type: "mdx.type", extensions: ["mdx"], handler: null, success: false, error: "Declined" }];
  expect(parseDefaultAppResults(JSON.stringify(results))).toEqual(results);
  expect(defaultAppMessage(results)).toContain("mdx.type");
  expect(defaultAppMessage([results[0]!])).toBe("SimpleMD is the default for .md, .markdown, .mdown, .mkd.");
  expect(defaultAppMessage(results)).toContain("SimpleMD is the default for .md, .markdown, .mdown, .mkd.");
  expect(defaultAppMessage(results.map(result => ({ ...result, success: true })))).toBe("SimpleMD is the default for .md, .markdown, .mdown, .mkd, .mdx.");
  for (const raw of ["[]", "{}", "null", '[{"type":"md","success":true}]']) expect(() => parseDefaultAppResults(raw)).toThrow();
});
test("Windows default-app action opens only the OS settings page", async () => {
  const urls: string[] = [];
  const message = await setDefaultMarkdownApp({ platform: "win32", packaged: true, resources: "/unused", executable: "/unused", openExternal: async url => { urls.push(url); } });
  expect(urls).toEqual(["ms-settings:defaultapps"]); expect(message).toContain(".md, .markdown and .mdx");
});
test("Linux default-app action verifies both registered Markdown types and reports partial changes", async () => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-linux-default-"));
  const previous = process.env.XDG_DATA_HOME;
  process.env.XDG_DATA_HOME = dir;
  try {
    await fs.mkdir(path.join(dir, "applications"));
    await fs.writeFile(path.join(dir, "applications/simplemd.desktop"), "fixture");
    const calls: string[][] = [];
    const options = { platform: "linux" as const, packaged: true, resources: "/unused", executable: "/unused", openExternal: async () => {} };
    const message = await setDefaultMarkdownApp(options, async (command, args) => {
      calls.push([command, ...args]);
      return { stdout: args[2] === "text/markdown" ? "simplemd.desktop\n" : "other.desktop\n" };
    });
    expect(calls).toEqual([
      ["xdg-mime", "default", "simplemd.desktop", "text/markdown", "text/x-markdown"],
      ["xdg-mime", "query", "default", "text/markdown"],
      ["xdg-mime", "query", "default", "text/x-markdown"],
    ]);
    expect(message).toContain("SimpleMD is the default for text/markdown.");
    expect(message).toContain("Couldn’t confirm SimpleMD as the default for text/x-markdown.");
    expect(message).toContain("Check .mdx separately");
  } finally {
    if (previous === undefined) delete process.env.XDG_DATA_HOME;
    else process.env.XDG_DATA_HOME = previous;
    await fs.rm(dir, { recursive: true, force: true });
  }
});

test("the default-app offer is made only when the system says another app opens Markdown", async () => {
  const mac = { platform: "darwin" as const, packaged: true, resources: "/r", executable: "/Applications/SimpleMD.app/Contents/MacOS/SimpleMD" };
  const answer = (success: boolean) => async () => ({ stdout: JSON.stringify([{ type: "md", extensions: ["md"], handler: null, success, error: null }]) });
  expect(await queryDefaultMarkdownApp(mac, answer(true))).toBe(true);
  expect(await queryDefaultMarkdownApp(mac, answer(false))).toBe(false);
  expect(await queryDefaultMarkdownApp(mac, async () => { throw new Error("helper failed"); })).toBeNull();
  expect(await queryDefaultMarkdownApp({ ...mac, packaged: false }, answer(false))).toBeNull();
});
test("hiding the offer is permanent", async () => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-offer-"));
  try {
    const file = path.join(dir, "settings.json");
    saveState(patchSettings(DEFAULT_SETTINGS, validateEditorSettings({ defaultAppOfferDismissed: true })), file);
    flushSettings();
    expect(sanitizeSettings(JSON.parse(await fs.readFile(file, "utf8"))).defaultAppOfferDismissed).toBe(true);
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});
