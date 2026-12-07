// Stable Bun falls through to the package script for unknown commands.
const revision = "626d013105f3e5cb3019c7de6b7337e3a6b30684";
if (Bun.revision !== revision || !Bun.version.includes("-canary.") || process.env.SIMPLEMD_LINT_RUNNING) {
  console.error("Lint requires Bun canary 1.4.5-canary.20261205.1. Run: npm exec --yes --package=bun@1.4.5-canary.20261205.1 -- bun run lint");
  process.exit(1);
}

const result = Bun.spawnSync([process.execPath, "lint", "--no-script"], {
  env: { ...process.env, SIMPLEMD_LINT_RUNNING: "1" },
  stdin: "inherit",
  stdout: "inherit",
  stderr: "inherit",
});
process.exit(result.exitCode ?? 1);
