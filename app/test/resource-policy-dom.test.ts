import { expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import electron from "electron";

test("Electron checks document and print image requests against local roots and remote settings", async () => {
  const dir = await mkdtemp(path.join(os.tmpdir(), "smd-resource-policy-"));
  try {
    const result = await Bun.build({
      entrypoints: [path.join(import.meta.dir, "fixtures/resource-window.ts")],
      external: ["electron"], target: "node", format: "cjs", naming: "resource-window.cjs", outdir: dir,
    });
    expect(result.success).toBe(true);
    const env = { ...process.env };
    delete env.ELECTRON_RUN_AS_NODE;
    delete env.NODE_OPTIONS;
    const sandbox = process.platform === "linux" && process.env.CI ? ["--no-sandbox"] : [];
    const child = Bun.spawn([String(electron), ...sandbox, path.join(dir, "resource-window.cjs"), dir], {
      env, stdout: "pipe", stderr: "pipe", signal: AbortSignal.timeout(30_000),
    });
    const [exit, stderr] = await Promise.all([child.exited, new Response(child.stderr).text()]);
    expect(exit, stderr).toBe(0);
  } finally { await rm(dir, { recursive: true, force: true }); }
}, 35_000);
