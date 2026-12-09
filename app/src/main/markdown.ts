import { cacheBudget } from "./cache-budget.js";
import { ByteCache } from "../shared/byte-cache.js";
import { hash } from "node:crypto";
import path from "node:path";
import { perfMark } from "./perf.js";
import { urlContext } from "./document-urls.js";
import type { Token } from "markdown-it";
import { createRenderCore, highlightLanguage } from "../shared/render-core.js";
import type { HighlighterCore } from "shiki/core";

let highlighterPromise: Promise<HighlighterCore> | undefined;
let highlighter: HighlighterCore | undefined;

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

type LanguageLoader = (typeof import("shiki/langs").bundledLanguages)[keyof typeof import("shiki/langs").bundledLanguages];
let languageLoaders: Promise<Map<string, LanguageLoader>> | undefined;

async function prepareHighlighting(tokens: Token[]): Promise<ReadonlySet<string>> {
  const wanted = new Set(tokens.map(highlightLanguage).filter(Boolean));
  if (!wanted.size) return wanted;
  const loaders = await (languageLoaders ??= import("shiki/langs").then(({ bundledLanguages }) => new Map(Object.entries(bundledLanguages))));
  const supported = new Set([...wanted].filter(lang => loaders.has(lang)));
  if (!supported.size) return supported;
  const h = await getHighlighter();
  const missing = [...supported].filter(lang => !h.getLoadedLanguages().includes(lang));
  if (missing.length) await h.loadLanguage(...missing.map(lang => loaders.get(lang)!()));
  return supported;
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
  const html = highlighter!.codeToHtml(code, { lang, theme: "simplemd", tokenizeTimeLimit: 0 });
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
  highlight: (code, lang) => highlighter?.getLoadedLanguages().includes(lang) ? highlight(code, lang) : "",
  dirname: path.dirname,
  urls: urlContext,
  mark: perfMark,
  byteLength: Buffer.byteLength,
});
const core = createWorkerRenderCore();
export const { renderBlocks, renderBlockBatches, renderStream, renderMarkdown, renderFragment, releaseDocument } = core;
/** Deterministic work counts for the shared worker core. Tests and the bench read them. */
export const renderWork = () => ({ ...core.work, fencesHighlighted });
export type { RenderedBlocks, RenderedDoc, RenderedBlock } from "../shared/render-core.js";

export { urlContext } from "./document-urls.js";
