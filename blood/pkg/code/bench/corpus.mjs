// The held-out path emits language totals only. It never writes token colors.
import { reference } from "./judge.mjs";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { homedir } from "node:os";
const root = homedir() + "/.t3/projects/simple-md-blood/oracle/code";
const split = process.argv[2];
if (!["work","held"].includes(split)) throw Error("choose work or held");
const manifest = readFileSync("sources.tsv","utf8").trim().split("\n").slice(1)
  .map(line => line.split("\t"));
const projects = new Map();
const hashes = new Set();
for (const [part,id,lang,project,digest] of manifest) {
  if (projects.has(project) && projects.get(project)!==part) throw Error("project overlap");
  if (hashes.has(digest)) throw Error("duplicate source");
  if (id.includes("/") || !id.endsWith("."+lang)) throw Error("invalid file ID");
  projects.set(project,part);
  hashes.add(digest);
}
const rows = manifest.filter(row => row[0] === split);
const stats = {};
for(let i=0;i<rows.length;i+=50) {
  const group = rows.slice(i,i+50);
  const paths = group.map(row => root + "/" + split + "/" + row[1]);
  const outputs = execFileSync("./build/bench",["--corpus",...paths],
    {maxBuffer: 4*1024*1024, encoding:"utf8"}).trimEnd().split("\n");
  for (const [j,[,id,lang,,digest]] of group.entries()) {
    const src = readFileSync(paths[j],"utf8");
    if (createHash("sha256").update(src).digest("hex") !== digest) throw Error("source changed: "+id);
    const ours = outputs[j];
    const cache = "build/"+digest+"."+lang+".ref";
    const ref = split==="work" && existsSync(cache) ? readFileSync(cache,"utf8") : reference(lang,src);
    if (ref.length !== ours.length) throw Error("length mismatch: "+id);
    if (split==="work") {
      writeFileSync(cache,ref);
      writeFileSync("build/"+id+".ours",ours);
    }
    const s = stats[lang] ??= {files:0, total:0, same:0};
    s.files++;
    let pos=0;
    for(const c of src) {
      if (!/\s/u.test(c)) {
        s.total++;
        if (ours[pos]===ref[pos]) s.same++;
      }
      pos+=Buffer.byteLength(c);
    }
  }
}
writeFileSync("build/"+split+".json",JSON.stringify(stats));
