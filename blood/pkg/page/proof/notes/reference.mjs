// Linux only. Install the reference packages in /tmp/ref and copy this file there.
import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import katex from 'katex';
import { bundledLanguages, createHighlighter, createCssVariablesTheme } from 'shiki';
const h = await createHighlighter({themes:[createCssVariablesTheme({name:"smd",variablePrefix:"--smd-"})],langs:[]});
const base='/tmp/notes/';
const pool=[];
for (const file of readdirSync(base).sort()) {
  const [name,sha,license,data]=JSON.parse(readFileSync(base+file));
  if (/bitcoin|ethereum|stellar|cosmos|solana|uniswap|openzeppelin|halo2|zcash|dalek|zkcrypto|arkworks|plonky/i.test(name)) continue;
  const rows=[];
  for (const [kind,lang,value,path] of data) {
    let ref="";
    if (kind==="code") {
      if (!Object.hasOwn(bundledLanguages,lang)) continue;
      await h.loadLanguage(lang);
      ref=h.codeToTokensBase(value,{lang,theme:"smd",tokenizeTimeLimit:0,includeExplanation:true}).map(line=>line.map(t=>{
        const color=(t.color||'').replace(/^var\(--smd-(token-)?|\)$/g,'');
        return t.explanation.map(chunk=>{
          const inScope=re=>chunk.scopes.some(s=>re.test(s.scopeName));
          const role=inScope(/^comment\./)?'4':inScope(/^string\.(quoted|template|interpolated)/)?'2':
            inScope(/^(keyword\.control|storage\.type)/)?'1':['foreground','punctuation',''].includes(color)?'0':'3';
          return role.repeat(Buffer.byteLength(chunk.content));
        }).join('');
      }).join("")).join("0");
    } else if (kind!=="diagram") {
      if (/\]\(|https?:|\$\{/.test(value)) continue;
      try {
        ref=katex.renderToString(value,{output:'mathml',displayMode:kind==='display',trust:false,strict:"ignore",maxExpand:500,maxSize:50});
      } catch { continue; }
    }
    rows.push([kind,lang,value,path,ref]);
  }
  const n=rows.filter(r=>r[1]==="math").length;
  if(n) pool.push({name,sha,license,n,rows});
}
pool.sort((a,b)=>b.n-a.n);
if(pool.length<120) throw Error('insufficient projects '+pool.length);
const groups=[[],[]];
for(let i=0;i<120;i++) groups[(i+(i>>1))%2].push(pool[i]);
for (const [i,group] of groups.entries()) writeFileSync('/tmp/'+['open','held'][i]+'.json',JSON.stringify(group));
writeFileSync('/tmp/projects.tsv',groups.flatMap((group,i)=>group.map(p=>[p.name,p.sha,p.license,['open','held'][i]].join('\t'))).join('\n')+'\n');
