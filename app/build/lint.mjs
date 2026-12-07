// Stable Bun has no built-in linter, so `bun lint` falls through to this package script again.
// The variable marks that second entry: stop there instead of recursing.
if (process.env.SIMPLEMD_LINT_RUNNING) {
  console.error("This Bun has no built-in linter. Run: npm exec --yes --package=bun@1.4.5-canary.20261205.1 -- bun run lint");
  process.exit(1);
}

const result = Bun.spawnSync([process.execPath, "lint", "--no-script"], {
  env: { ...process.env, SIMPLEMD_LINT_RUNNING: "1" },
  stdin: "inherit",
  stdout: "inherit",
  stderr: "inherit",
});
process.exit(result.exitCode ?? 1);
