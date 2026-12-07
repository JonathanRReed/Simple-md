import { cp, mkdir, rm, writeFile } from "node:fs/promises";

const out = "dist";
await rm(out, { recursive: true, force: true });
await mkdir(`${out}/renderer`, { recursive: true });

// Packages with a "development" export, micromark among them, ship assertions and debug logging there.
// Every bundle of the app resolves the production code instead.
const production = { "process.env.NODE_ENV": '"production"' };

async function bundle(config: Parameters<typeof Bun.build>[0]) {
  const res = await Bun.build({ ...config, define: { ...production, ...config.define } });
  if (!res.success) {
    for (const log of res.logs) console.error(log);
    process.exit(1);
  }
}

await bundle({
  entrypoints: ["src/main/main.ts", "src/main/render-worker.ts"],
  outdir: out,
  target: "node",
  format: "esm",
  splitting: true,
  external: ["electron", "electron-updater"],
  naming: { entry: "[name].mjs", chunk: "chunks/[name]-[hash].mjs", asset: "chunks/[name]-[hash].[ext]" },
  // Whitespace and syntax only. Names are kept, so an error stack from main or the worker still names its functions.
  minify: { whitespace: true, syntax: true, identifiers: false },
});

await Bun.write(`${out}/main-app.mjs`, Bun.file(`${out}/main.mjs`));
await writeFile(`${out}/main.mjs`, `import { enableCompileCache } from "node:module";
try { enableCompileCache?.(); } catch {}
if (process.env.SMD_PERF === "1") console.log("smd-perf " + JSON.stringify({ kind: "marker", marker: "main-import-start", at: performance.now() }));
await import("./main-app.mjs");
`);

await bundle({
  entrypoints: ["src/preload.ts"],
  outdir: out,
  target: "node",
  format: "cjs",
  external: ["electron"],
  naming: "preload.cjs",
});

await bundle({ entrypoints: ["src/print-preload.ts"], outdir: out, target: "node", format: "cjs", external: ["electron"], naming: "print-preload.cjs" });
await bundle({ entrypoints: ["src/settings-preload.ts"], outdir: out, target: "node", format: "cjs", external: ["electron"], naming: "settings-preload.cjs" });

await bundle({
  entrypoints: ["src/renderer/app.ts", "src/renderer/settings.ts", "src/renderer/read-find-worker.ts"],
  outdir: `${out}/renderer`,
  target: "browser",
  format: "esm",
  splitting: true,
  minify: true,
});


await cp("src/renderer/index.html", `${out}/renderer/index.html`);
await cp("src/renderer/style.css", `${out}/renderer/style.css`);
await cp("src/renderer/motion.css", `${out}/renderer/motion.css`);
await cp("node_modules/katex/dist/katex.min.css", `${out}/renderer/katex.min.css`);
// The window only ever requests the WOFF2 files. HTML export embeds every format katex.min.css names, so all are shipped.
await cp("node_modules/katex/dist/fonts", `${out}/renderer/fonts`, { recursive: true });
await cp("assets", `${out}/assets`, { recursive: true });

await cp("src/renderer/settings.html", `${out}/renderer/settings.html`);
await cp("src/renderer/settings.css", `${out}/renderer/settings.css`);
