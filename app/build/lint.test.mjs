import { expect, test } from "bun:test";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import YAML from "yaml";

const app = path.resolve(import.meta.dir, "..");
const root = path.dirname(app);
const manifest = JSON.parse(readFileSync(path.join(app, "package.json"), "utf8"));

test("lint requires the pinned linter and never dispatches unsupported Bun lint", () => {
  // Check the entry point before spawning anything. The old entry point recurses.
  expect(manifest.scripts.lint).toBe("bun build/lint.mjs");
  const workflow = YAML.parse(readFileSync(path.join(root, ".github/workflows/desktop.yml"), "utf8"));
  expect(workflow.jobs.lint.steps.some(step => step.run === "npm exec --yes --package=bun@1.4.5-canary.20261205.1 -- bun run lint")).toBe(true);
  for (const cwd of [app, root]) {
    const result = spawnSync(process.execPath, ["run", "lint"], { cwd, encoding: "utf8", timeout: 950 });
    expect(result.error).toBeUndefined();
    expect(result.status).toBe(1);
    expect(result.stderr).toContain("Lint requires Bun canary");
  }
});
