// Use the old app's own comparison, with two distinct sources of expected HTML.
import {execFileSync} from "node:child_process";
import {readFileSync} from "node:fs";

const read = (p: string) => readFileSync(p, "utf8");
function collect(old: string, work: string) {
  // Instrument a disposable copy of the legacy tests to collect expanded
  // inputs, including loop iterations and interpolated entities.
  const source = read(old+"/test/github-fidelity.test.ts")
    .replaceAll('"../src/', '"'+old+'/src/')
    .replace("const html =", `import {afterAll} from "bun:test";
      const inputs = new Set<string>();
      afterAll(async () => { await Bun.write(import.meta.dir+"/inputs.json", JSON.stringify([...inputs])) });
      const capture = (src:string) => {inputs.add(src); return src};
      const html =`)
    .replace("core.renderMarkdown(source,", "core.renderMarkdown(capture(source),")
    .replace("core.renderBlocks(source,", "core.renderBlocks(capture(source),");
  return Bun.write(work+"/collect.test.ts", source).then(()=>{
    execFileSync("bun", ["test", work+"/collect.test.ts"], {stdio:"inherit"});
    const inputs = JSON.parse(read(work+"/inputs.json"));
    const dom = read(old+"/test/github-fidelity-dom.test.ts").match(/const source = ('[^\n]+');/);
    if (!dom) throw Error("DOM input changed");
    inputs.push(JSON.parse('"'+dom[1].slice(1,-1).replaceAll('"','\\"')+'"'));
    return inputs;
  });
}

export async function compareCases(old:string, work:string, page:any, renderMarkdown:Function) {
  const corpus = old+"/test/corpus/";
  const cases = JSON.parse(read(corpus+"manifest.json")).map(context=>({
    group:"github",id:context.id,context,expected:read(corpus+"snapshots/"+context.id+".html"),
    file:corpus+"snapshots/"+context.id+".md"
  }));
  const inputs = await collect(old,work);
  for (const [i,src] of inputs.entries()) {
    const file=work+"/case-"+i+".md";
    await Bun.write(file,src);
    const expected=(await renderMarkdown(src,work+"/docs/readme.md")).html;
    cases.push({group:"legacy",id:"input-"+i,file,expected,
      context:{repo:"fixtures/test",path:"docs/readme.md",commit:"local",localRoot:"file://"+work+"/"}});
  }
  const summary=[];
  for (const {group,id,context,expected,file} of cases) {
    const actual=execFileSync(work+"/page",["html",file],{encoding:"utf8",maxBuffer:16000000});
    const result=await page.evaluate(({context,expected,actual,group})=>{
      // DOMParser only. Neither document is attached to the live page.
      const lhs=window.normalizeHtml(expected,{...context,side:group==="github"?"github":"simplemd"});
      const rhs=window.normalizeHtml(actual,{...context,side:"simplemd"});
      const diffs=window.compare(lhs,rhs);
      const counts:Record<string,number>={};
      for (const d of diffs) counts[d.category]=(counts[d.category]??0)+1;
      const other=diffs.filter(d=>!(/\/h[1-6]\[\d+\]\/@id$/.test(d.path)));
      return {counts,total:diffs.length,other:other.length,first:other[0]?.path??diffs[0]?.path??""};
    },{context,expected,actual,group});
    summary.push({group,id,...result});
  }
  await Bun.write("comparison.json",JSON.stringify(summary,null,2)+"\n");
}
