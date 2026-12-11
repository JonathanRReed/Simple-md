import { cp, mkdir, readFile, rm, writeFile } from "node:fs/promises";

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
  entrypoints: ["src/main/main.ts", "src/main/render-worker.ts", "src/main/local-link-worker.ts"],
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
if (process.env.SMD_PERF === "1") console.log("smd-perf " + JSON.stringify({ kind: "marker", marker: "main-import-start", at: performance.now(), pid: process.pid }));
await import("./main-app.mjs");
`);

for (const worker of ["render-worker", "local-link-worker"]) {
  await Bun.write(`${out}/${worker}-app.mjs`, Bun.file(`${out}/${worker}.mjs`));
  await writeFile(`${out}/${worker}.mjs`, `import { enableCompileCache } from "node:module";
try { enableCompileCache?.(); } catch {}
await import("./${worker}-app.mjs");
`);
}

await bundle({
  entrypoints: ["src/preload.ts"],
  outdir: out,
  target: "node",
  format: "cjs",
  external: ["electron"],
  naming: "preload.cjs",
  minify: true,
});

await bundle({ entrypoints: ["src/print-preload.ts"], outdir: out, target: "node", format: "cjs", external: ["electron"], naming: "print-preload.cjs", minify: true });
await bundle({ entrypoints: ["src/settings-preload.ts"], outdir: out, target: "node", format: "cjs", external: ["electron"], naming: "settings-preload.cjs", minify: true });

await bundle({
  entrypoints: ["src/renderer/app.ts", "src/renderer/settings.ts", "src/renderer/read-find-worker.ts"],
  outdir: `${out}/renderer`,
  target: "browser",
  format: "esm",
  splitting: true,
  minify: true,
});


// Lossless CSS minifier: strips comments and collapses whitespace outside string literals
// while preserving calc(+/-) spacing, descendant combinators before `:`, empty custom
// properties (`--x: ;`), and modern CSS (light-dark, color-mix, ::highlight) untouched.
function minifyCss(css: string): string {
  const strings: string[] = [];
  let stripped = "";
  let i = 0;
  let chunkStart = 0;
  while (i < css.length) {
    const ch = css.charCodeAt(i);
    if (ch === 34 || ch === 39) {
      stripped += css.slice(chunkStart, i);
      const quote = ch;
      const start = i++;
      while (i < css.length) {
        const c = css.charCodeAt(i++);
        if (c === 92 && i < css.length) i++;
        else if (c === quote) break;
      }
      stripped += `\0${strings.length}\0`;
      strings.push(css.slice(start, i));
      chunkStart = i;
      continue;
    }
    if (ch === 47 && css.charCodeAt(i + 1) === 42) {
      stripped += css.slice(chunkStart, i) + " ";
      const end = css.indexOf("*/", i + 2);
      i = end === -1 ? css.length : end + 2;
      chunkStart = i;
      continue;
    }
    i++;
  }
  stripped += css.slice(chunkStart);
  return stripped
    .replace(/\s+/g, " ")
    .replace(/\s*([{};,>~])\s*/g, "$1")
    .replace(/:\s+(?![;}])/g, ":")
    .replace(/\(\s+/g, "(")
    .replace(/\s+\)/g, ")")
    .replace(/;}/g, "}")
    .trim()
    .replace(/\0(\d+)\0/g, (_, idx: string) => strings[Number(idx)]!);
}

await cp("src/renderer/index.html", `${out}/renderer/index.html`);
await writeFile(`${out}/renderer/style.css`, minifyCss(await readFile("src/renderer/style.css", "utf8")));
await writeFile(`${out}/renderer/motion.css`, minifyCss(await readFile("src/renderer/motion.css", "utf8")));
const katex = "node_modules/katex/dist";
const originalKatex = await readFile(`${katex}/katex.min.css`, "utf8");
const woff2 = new Set<string>();
const katexCss = originalKatex.replace(/src:url\(fonts\/([^)]*\.woff2)\) format\("woff2"\)(?:,[^}]+)?/g, (_, font: string) => {
  woff2.add(font);
  return `src:url(fonts/${font}) format("woff2")`;
});
if (woff2.size !== 20 || /url\([^)]*\.(?:woff|ttf)\)/.test(katexCss)) throw new Error("Unexpected KaTeX font stylesheet");
await mkdir(`${out}/renderer/fonts`, { recursive: true });
await writeFile(`${out}/renderer/katex.min.css`, katexCss);
await Promise.all([...woff2].map(font => cp(`${katex}/fonts/${font}`, `${out}/renderer/fonts/${font}`)));
await cp("assets", `${out}/assets`, { recursive: true });

await cp("src/renderer/settings.html", `${out}/renderer/settings.html`);
await writeFile(`${out}/renderer/settings.css`, minifyCss(await readFile("src/renderer/settings.css", "utf8")));
