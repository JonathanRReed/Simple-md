"""Compare the held Markdown blocks to the installed Pele parser, without running repository code."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys

assert os.environ.get("MAC_SLOT_HELD")
here = Path(__file__).resolve().parent
out = here.parents[1] / "build"
cases = []
for row in (here/"new.tsv").read_text().splitlines():
    _, kind, _, _, url, index, digest = row.split("\t")
    path = out/f"{digest}.mmd"
    if not path.exists():
        data = subprocess.check_output(["curl","-fsSL","--max-time","20","--max-filesize","1600000",url])
        blocks = re.findall(r"(?im)^[ \t]*```mermaid[ \t]*\r?\n([\s\S]*?)^[ \t]*```",data.decode(errors="replace"))
        path.write_bytes(blocks[int(index)].encode())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    cases.append((kind,str(path)))

paths = [path for _,path in cases]
subprocess.run([sys.argv[1],*paths],check=True)
subprocess.run(["bun",here/"oracle.mjs",*paths],check=True)

def same(kind, model, drawing):
    items = drawing["items"]
    if kind == "packet":
        want = [(b["start"],b["end"],b["label"]) for row in model["rows"] for b in row]
        return want == [(*i["values"],i["text"]) for i in items] and (not model.get("title") or model["title"] in drawing["labels"])
    if kind == "kanban":
        want = [(k,i["id"],i["label"]) for k,c in enumerate(model["sections"]) for i in [c,*c["items"]]]
        return want == [(i["group"],i["id"],i["text"]) for i in items]
    want = [(x["source"]["id"],x["target"]["id"],x["value"]) for x in model["links"]]
    return want == [(i["id"],i["target"],i["values"][0]) for i in items]

scores = defaultdict(Counter)
for kind,path in cases:
    old,new = (json.loads(Path(path+ext).read_text()) for ext in [".old",".new"])
    s = scores[kind]
    if old.get("type",kind)!=kind:
        s["other family"] += 1
        continue
    s["cases"] += 1
    s["old accepted"] += int(not old.get("error"))
    if new["error"]:
        s["source"] += 1
    else:
        s["drawn"] += 1
        s["content matched"] += int(not old.get("error") and same(kind,old,new))
for kind,score in sorted(scores.items()):
    print(kind,dict(score))
