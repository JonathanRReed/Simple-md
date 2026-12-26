// Run from pkg/code. Resolve everything in the installed, read-only old app.
import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { createRequire } from "node:module";
const old = createRequire(process.env.HOME + "/.t3/projects/simple-md-blood/old-app/package.json");
const load = id => import(old.resolve(id));
const { createHighlighterCore, createCssVariablesTheme } = await load("shiki/core");
const { createOnigurumaEngine } = await load("shiki/engine/oniguruma");
const h = await createHighlighterCore({
  themes: [createCssVariablesTheme({name:"simplemd",variablePrefix:"--smd-"})],
  langs: [], engine: createOnigurumaEngine(load("shiki/wasm"))
});
const langs = readdirSync("samples").sort();
await h.loadLanguage(...langs.map(lang => load("@shikijs/langs/" + lang)));
const colors = {foreground:0, keyword:1, string:2, "string-expression":2, constant:3,
  comment:4, function:5, parameter:6, punctuation:0, link:7, inserted:2, deleted:1, changed:6};
export function reference(lang,src) {
  return encode(lang,src,h.codeToTokensBase(src,{lang,theme:"simplemd",tokenizeTimeLimit:0}));
}

function encode(lang,src,lines) {
  const encoded = lines.map(line => line.map(t => {
    const key = (t.color || "var(--smd-foreground)").replace(/^var\(--smd-(token-)?|\)$/g,"");
    if (!(key in colors)) throw Error(key);
    return String(colors[key]).repeat(Buffer.byteLength(t.content));
  }).join("")).join("0");
  if (encoded.length !== Buffer.byteLength(src)) throw Error(lang);
  return encoded;
}

const standalone = process.argv[1].endsWith("/judge.mjs");
const scores = {};
if (standalone) for (const lang of langs) {
  const src = readFileSync("samples/"+lang,"utf8");
  const run = () => h.codeToTokensBase(src,{lang,theme:"simplemd",tokenizeTimeLimit:0});
  const lines = run();
  const encoded = encode(lang,src,lines);
  writeFileSync("build/"+lang+".ref",encoded);
  if (process.env.MAC_SLOT_HELD) {
    const times = [];
    for(let i=0;i<11;i++) {
      const start=performance.now();
      run();
      times.push(performance.now()-start);
    }
    scores[lang] = encoded.length / times.sort((a,b)=>a-b)[5] / 1000;
  }
}
if (standalone) writeFileSync("build/shiki.json", JSON.stringify(scores));
