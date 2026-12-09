import { expect, test } from "bun:test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { linkCli } from "../src/main/cli-link";

test.skipIf(process.platform === "win32")("installing again repairs an older SimpleMD link and leaves anything else alone", async () => {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), "smd-cli-link-"));
  const target = path.join(directory, "simplemd");
  const current = "/Applications/SimpleMD.app/Contents/Resources/native/simplemd";
  try {
    await fs.symlink("/Users/me/Downloads/SimpleMD 2.app/Contents/Resources/native/simplemd", target);
    expect(await linkCli(current, directory)).toBeUndefined();
    expect(await fs.readlink(target)).toBe(current);
    await fs.unlink(target);
    await fs.symlink("/usr/bin/true", target);
    expect(await linkCli(current, directory)).toContain("Another simplemd already exists");
    expect(await fs.readlink(target)).toBe("/usr/bin/true");
    expect(await linkCli("/Volumes/SimpleMD 1.0.0/SimpleMD.app/Contents/Resources/native/simplemd", directory)).toStartWith("Move SimpleMD to the Applications folder");
  } finally { await fs.rm(directory, { recursive: true, force: true }); }
});
