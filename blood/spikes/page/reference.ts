// Test driver for the existing TypeScript app only. Never imported by the Blood program.
import {pathToFileURL} from "node:url";
import {mkdirSync} from "node:fs";
const old = process.env.HOME + "/.t3/projects/simple-md-blood/old-app";
const {chromium} = await import(process.env.PW || process.env.HOME + "/.bun/install/cache/playwright-core@1.65.2@@@1/index.mjs");
const {renderBlocks, renderMarkdown} = await import(old + "/src/main/markdown.ts");
const {DEFAULT_SETTINGS} = await import(old + "/src/shared/types.ts");
const file = (path:string) => Bun.file(path).text();
const work = process.env.READER_OUT || import.meta.dir + "/.work";
mkdirSync(work, {recursive:true});
const katex = old + "/node_modules/katex/dist";
const fixture = process.env.READER_FILE || import.meta.dir + "/sample.md";
const {blocks} = await renderBlocks(await file(fixture), fixture);

const browser = await chromium.launch({executablePath:process.env.CHROME || process.env.HOME +
  "/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell"});
try {
  const page = await browser.newPage({viewport:{width:760,height:process.env.READER_FILE ? 760 : 2400},deviceScaleFactor:2});
  await page.route(/^https?:/, r => r.abort());
  page.on("pageerror", e=>console.error(e));
  await Bun.write(work+"/reader.html", `<!doctype html><meta charset="utf-8">
<link rel="stylesheet" href="${pathToFileURL(katex+"/katex.min.css")}">
<link rel="stylesheet" href="${pathToFileURL(old+"/src/renderer/style.css")}">
<main id="stage" data-panes="1"><div class="document-pane" data-view="read">
<section class="pane"><div class="scroller" data-element="read-scroll">
<article class="prose" data-element="doc"></article></div></section></div></main>`);
  await page.goto(pathToFileURL(work+"/reader.html").href);
  {
    await Bun.write(work+"/legacy.ts", `
      import {mountRenderedHtml,updateFragments} from "${old}/src/renderer/author-html.ts";
      import {applyDocumentStyle} from "${old}/src/renderer/document-style.ts";
      import {renderDiagrams} from "${old}/src/renderer/diagrams.ts";
      import {containRenderedTables} from "${old}/src/renderer/table-scroll.ts";
      import {normalizeHtml,compare} from "${old}/test/corpus/normalize.ts";
      Object.assign(window,{applyDocumentStyle,mountRenderedHtml,updateFragments,renderDiagrams,containRenderedTables,normalizeHtml,compare});`);
    const result = await Bun.build({entrypoints:[work+"/legacy.ts"],target:"browser",format:"iife"});
    if (!result.success) throw result.logs;
    await page.addScriptTag({content:await result.outputs[0].text()});
  }
  await page.evaluate(async ({blocks,settings,checkSample})=>{
    document.documentElement.dataset.theme="light";
    window.applyDocumentStyle(settings);
    const doc = document.querySelector("article");
    for(const block of blocks) {
      const el=document.createElement("div");
      el.className="block";
      window.mountRenderedHtml(el,block,settings.remoteImages);
      for(const copy of el.querySelectorAll(".code-block > .copy-code")) {
        const wrap = document.createElement("button");
        wrap.className="wrap-code";
        wrap.textContent="Wrap";
        wrap.setAttribute("aria-pressed","false");
        copy.before(wrap);
      }
      doc.append(el);
    }
    {
      window.updateFragments(doc);
      window.containRenderedTables(doc,true);
      await window.renderDiagrams(doc,{eager:true});
      if(checkSample && (doc.querySelectorAll(".diagram-canvas svg").length!==2 || doc.querySelectorAll("pre.shiki").length!==2)) throw Error("Missing diagrams or tokens");
    }
    await Promise.all([...document.images].map(i=>i.decode()));
    await document.fonts.ready;
  },{blocks,settings:DEFAULT_SETTINGS,checkSample:!process.env.READER_FILE});
  for(const theme of ["light","dark"]) {
    const rects=await page.evaluate(async theme=>{
      document.documentElement.dataset.theme=theme;
      document.documentElement.style.colorScheme=theme;
      await new Promise(requestAnimationFrame);
      await document.fonts.ready;
      return [...document.querySelectorAll("article,.block>*,li,th,td,pre,img,.diagram-canvas svg,.footnotes")].map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect();
        return [el.tagName,el.textContent.trim().slice(0,13),...[x,y,width,height].map(Math.round)].join(" ");
      });
    },theme);
    if(theme==="light") console.log(rects.join("\n"));

    await page.screenshot({path:work+"/old-"+theme+".png"});
  }
  if(process.argv.includes("--compare")) {
    const {compareCases}=await import("./cases.ts");
    await compareCases(old,work,page,renderMarkdown);
  }
} finally {await browser.close()}
