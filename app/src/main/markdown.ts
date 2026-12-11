import { cacheBudget } from "./cache-budget.js";
import { ByteCache } from "../shared/byte-cache.js";
import { hash } from "node:crypto";
import path from "node:path";
import { perfMark } from "./perf.js";
import { urlContext } from "./document-urls.js";
import type { Token } from "markdown-it";
import { createRenderCore, highlightLanguage } from "../shared/render-core.js";
import type { HighlighterCore, LanguageRegistration } from "shiki/core";

let highlighterPromise: Promise<HighlighterCore> | undefined;
let highlighter: HighlighterCore | undefined;
const loadedLanguages = new Set<string>();

type LanguageLoader = () => Promise<{ default: LanguageRegistration[] }>;

// Curated lazy-loaded grammar registry (~73 languages covering modern dev, docs,
// systems, mobile, data, DevOps, config, and every language in the test corpus).
// Avoids bundling Shiki's 230+ grammars (e.g. emacs-lisp, wolfram) or any themes.
const SHIKI_LOADERS: Record<string, LanguageLoader> = {
  // Web & JS/TS
  javascript: () => import("@shikijs/langs/javascript"),
  typescript: () => import("@shikijs/langs/typescript"),
  jsx: () => import("@shikijs/langs/jsx"),
  tsx: () => import("@shikijs/langs/tsx"),
  html: () => import("@shikijs/langs/html"),
  css: () => import("@shikijs/langs/css"),
  scss: () => import("@shikijs/langs/scss"),
  less: () => import("@shikijs/langs/less"),
  json: () => import("@shikijs/langs/json"),
  jsonc: () => import("@shikijs/langs/jsonc"),
  json5: () => import("@shikijs/langs/json5"),
  xml: () => import("@shikijs/langs/xml"),
  vue: () => import("@shikijs/langs/vue"),
  svelte: () => import("@shikijs/langs/svelte"),
  astro: () => import("@shikijs/langs/astro"),
  graphql: () => import("@shikijs/langs/graphql"),
  http: () => import("@shikijs/langs/http"),
  // Shell, DevOps & Config
  shellscript: () => import("@shikijs/langs/shellscript"),
  shellsession: () => import("@shikijs/langs/shellsession"),
  powershell: () => import("@shikijs/langs/powershell"),
  bat: () => import("@shikijs/langs/bat"),
  fish: () => import("@shikijs/langs/fish"),
  yaml: () => import("@shikijs/langs/yaml"),
  toml: () => import("@shikijs/langs/toml"),
  ini: () => import("@shikijs/langs/ini"),
  dotenv: () => import("@shikijs/langs/dotenv"),
  docker: () => import("@shikijs/langs/docker"),
  hcl: () => import("@shikijs/langs/hcl"),
  nix: () => import("@shikijs/langs/nix"),
  nginx: () => import("@shikijs/langs/nginx"),
  cmake: () => import("@shikijs/langs/cmake"),
  make: () => import("@shikijs/langs/make"),
  diff: () => import("@shikijs/langs/diff"),
  // Systems, Backend & Mobile
  python: () => import("@shikijs/langs/python"),
  rust: () => import("@shikijs/langs/rust"),
  go: () => import("@shikijs/langs/go"),
  c: () => import("@shikijs/langs/c"),
  cpp: () => import("@shikijs/langs/cpp"),
  csharp: () => import("@shikijs/langs/csharp"),
  java: () => import("@shikijs/langs/java"),
  kotlin: () => import("@shikijs/langs/kotlin"),
  swift: () => import("@shikijs/langs/swift"),
  "objective-c": () => import("@shikijs/langs/objective-c"),
  ruby: () => import("@shikijs/langs/ruby"),
  php: () => import("@shikijs/langs/php"),
  zig: () => import("@shikijs/langs/zig"),
  lua: () => import("@shikijs/langs/lua"),
  elixir: () => import("@shikijs/langs/elixir"),
  erlang: () => import("@shikijs/langs/erlang"),
  haskell: () => import("@shikijs/langs/haskell"),
  ocaml: () => import("@shikijs/langs/ocaml"),
  scala: () => import("@shikijs/langs/scala"),
  clojure: () => import("@shikijs/langs/clojure"),
  dart: () => import("@shikijs/langs/dart"),
  r: () => import("@shikijs/langs/r"),
  julia: () => import("@shikijs/langs/julia"),
  solidity: () => import("@shikijs/langs/solidity"),
  asm: () => import("@shikijs/langs/asm"),
  wasm: () => import("@shikijs/langs/wasm"),
  groovy: () => import("@shikijs/langs/groovy"),
  perl: () => import("@shikijs/langs/perl"),
  // Data, Docs & Git
  sql: () => import("@shikijs/langs/sql"),
  prisma: () => import("@shikijs/langs/prisma"),
  proto: () => import("@shikijs/langs/proto"),
  regexp: () => import("@shikijs/langs/regexp"),
  csv: () => import("@shikijs/langs/csv"),
  markdown: () => import("@shikijs/langs/markdown"),
  mdx: () => import("@shikijs/langs/mdx"),
  latex: () => import("@shikijs/langs/latex"),
  typst: () => import("@shikijs/langs/typst"),
  "git-commit": () => import("@shikijs/langs/git-commit"),
  "git-rebase": () => import("@shikijs/langs/git-rebase"),
  log: () => import("@shikijs/langs/log"),
};

const SHIKI_ALIASES: Record<string, string> = {
  js: "javascript",
  cjs: "javascript",
  mjs: "javascript",
  ts: "typescript",
  cts: "typescript",
  mts: "typescript",
  py: "python",
  py3: "python",
  python3: "python",
  sh: "shellscript",
  bash: "shellscript",
  zsh: "shellscript",
  shell: "shellscript",
  console: "shellsession",
  yml: "yaml",
  rs: "rust",
  md: "markdown",
  rb: "ruby",
  cs: "csharp",
  "c#": "csharp",
  "c++": "cpp",
  cc: "cpp",
  cxx: "cpp",
  hpp: "cpp",
  hh: "cpp",
  h: "c",
  objc: "objective-c",
  dockerfile: "docker",
  ps: "powershell",
  ps1: "powershell",
  pwsh: "powershell",
  batch: "bat",
  cmd: "bat",
  tf: "hcl",
  terraform: "hcl",
  tex: "latex",
  typ: "typst",
  makefile: "make",
  patch: "diff",
  properties: "ini",
  cfg: "ini",
  conf: "ini",
  env: "dotenv",
  gql: "graphql",
  protobuf: "proto",
  regex: "regexp",
  kt: "kotlin",
  kts: "kotlin",
  erl: "erlang",
  ex: "elixir",
  exs: "elixir",
  hs: "haskell",
  ml: "ocaml",
  clj: "clojure",
  cljs: "clojure",
  cljc: "clojure",
  jl: "julia",
  sol: "solidity",
  pl: "perl",
  wat: "wasm",
  wast: "wasm",
  svg: "xml",
  rss: "xml",
  xsl: "xml",
  plist: "xml",
};

function resolveShikiLang(lang: string): string {
  return Object.hasOwn(SHIKI_ALIASES, lang) ? SHIKI_ALIASES[lang]! : lang;
}

function getHighlighter(): Promise<HighlighterCore> {
  highlighterPromise ??= Promise.all([
    import("shiki/core"),
    import("shiki/engine/oniguruma"),
  ]).then(([{ createHighlighterCore, createCssVariablesTheme }, { createOnigurumaEngine }]) => createHighlighterCore({
    themes: [createCssVariablesTheme({ name: "simplemd", variablePrefix: "--smd-" })],
    langs: [],
    engine: createOnigurumaEngine(import("shiki/wasm")),
  })).then((h) => (highlighter = h)).catch((error) => {
    highlighterPromise = undefined;
    throw error;
  });
  return highlighterPromise;
}

async function prepareHighlighting(tokens: Token[]): Promise<ReadonlySet<string>> {
  const wanted = new Set<string>();
  for (let i = 0; i < tokens.length; i++) {
    const lang = highlightLanguage(tokens[i]!);
    if (lang) wanted.add(lang);
  }
  if (!wanted.size) return wanted;
  const supported = new Set<string>();
  const canonicalWanted = new Set<string>();
  for (const lang of wanted) {
    const canonical = resolveShikiLang(lang);
    if (Object.hasOwn(SHIKI_LOADERS, canonical)) {
      supported.add(lang);
      canonicalWanted.add(canonical);
    }
  }
  if (!supported.size) return supported;
  const h = await getHighlighter();
  const missing: string[] = [];
  for (const canonical of canonicalWanted) {
    if (!loadedLanguages.has(canonical)) missing.push(canonical);
  }
  if (missing.length) {
    await h.loadLanguage(...missing.map(canonical => SHIKI_LOADERS[canonical]!()));
    for (const canonical of missing) loadedLanguages.add(canonical);
    for (const lang of h.getLoadedLanguages()) loadedLanguages.add(lang);
  }
  return supported;
}

const CODE_ESCAPE_RE = /[&<>]/;
function escapeCodeHtml(s: string): string {
  if (!CODE_ESCAPE_RE.test(s)) return s;
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// A file watcher re-renders the same document on every save; most fences are unchanged.
// Capped by bytes, not entries: a count cap below a document's fence count thrashes
// (every insert evicts a block the same render still needs), which is worse than no cache.
const highlightCache = new ByteCache<string>(cacheBudget);
let fencesHighlighted = 0;

function highlight(code: string, lang: string): string {
  const key = `${lang}\0${code}`;
  const hit = highlightCache.get(key);
  if (hit !== undefined) return hit;
  perfMark("highlight-start");
  // Without a limit. A line that times out on a busy machine keeps the last colour to its end,
  // and that result would stay in the caches and on disk. Fence size is bounded above.
  const lines = highlighter!.codeToTokensBase(code, { lang, theme: "simplemd", tokenizeTimeLimit: 0 });
  let html = '<pre class="shiki simplemd" style="background-color:var(--smd-background);color:var(--smd-foreground)" tabindex="0"><code>';
  for (let i = 0; i < lines.length; i++) {
    if (i > 0) html += "\n";
    html += '<span class="line">';
    const line = lines[i]!;
    for (let j = 0; j < line.length; j++) {
      const token = line[j]!;
      let style = "";
      if (token.color) style = `color:${token.color}`;
      if (token.bgColor) style += (style ? ";" : "") + `background-color:${token.bgColor}`;
      const fs = token.fontStyle;
      if (fs && fs > 0) {
        if (fs & 1) style += (style ? ";" : "") + "font-style:italic";
        if (fs & 2) style += (style ? ";" : "") + "font-weight:bold";
        if (fs & 12) {
          const deco = (fs & 4) && (fs & 8) ? "underline line-through" : (fs & 4) ? "underline" : "line-through";
          style += (style ? ";" : "") + `text-decoration:${deco}`;
        }
      }
      const content = escapeCodeHtml(token.content);
      html += style ? `<span style="${style}">${content}</span>` : `<span>${content}</span>`;
    }
    html += "</span>";
  }
  html += "</code></pre>";
  fencesHighlighted++;
  perfMark("highlight-end");
  const bytes = Buffer.byteLength(key) + Buffer.byteLength(html);
  highlightCache.set(key, html, 2 * bytes);
  return html;
}


export const createWorkerRenderCore = () => createRenderCore({
  cacheBudget,
  prepareHighlighting,
  // One call per block. It returns the same digest as a createHash chain at less than half the cost.
  hash: (text) => hash("sha256", text, "hex"),
  highlight: (code, lang) => {
    const canonical = resolveShikiLang(lang);
    return loadedLanguages.has(canonical) ? highlight(code, canonical) : "";
  },
  dirname: path.dirname,
  urls: urlContext,
  mark: perfMark,
  byteLength: Buffer.byteLength,
});
const core = createWorkerRenderCore();
export const { renderBlocks, renderBlockBatches, renderStream, renderMarkdown, renderFragment, releaseDocument, cachedMdxRanges } = core;
/** Deterministic work counts for the shared worker core. Tests and the bench read them. */
export const renderWork = () => ({ ...core.work, fencesHighlighted });
export type { RenderedBlocks, RenderedDoc, RenderedBlock } from "../shared/render-core.js";

export { urlContext } from "./document-urls.js";
