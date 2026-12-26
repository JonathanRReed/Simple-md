"""Fetch one pinned Markdown block per listed project. Never execute repository code."""
import hashlib,json,re,subprocess
from pathlib import Path

def fetch(split,cases):
    for row in Path(split+'.tsv' if split in ('fresh','trial','round') else 'repositories.tsv').read_text().splitlines():
        group,kind,repo,license,url,index,digest=row.split('\t')
        if group!=split:continue
        path=f'.run/{split}-{len(cases)}.mmd'
        dest=Path(path)
        if not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest()!=digest:
            raw=subprocess.check_output(['curl','-fsSL','--retry','2','--max-time','20','--max-filesize','2500000',url])
            blocks=re.findall(r'(?im)^[ \t]*```mermaid[ \t]*\r?\n([\s\S]*?)^[ \t]*```',raw.decode(errors='replace'))
            data=blocks[int(index)].encode()
            if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(url)
            dest.write_bytes(data)
        cases[path]=[url,int(index),kind]
