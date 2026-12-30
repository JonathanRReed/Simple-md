"""Read Markdown as data from GitHub tar streams. Never unpack repository paths."""
import concurrent.futures, hashlib, json, re, sys, tarfile, urllib.request
from pathlib import Path

root = Path('/tmp/notes')
root.mkdir(exist_ok=True)
licenses = {
    'MIT': 'permission is hereby granted, free of charge',
    'Apache-2.0': 'apache license version 2.0',
    'BSD-3-Clause': 'neither the name of',
    'BSD-2-Clause': 'redistributions in binary form must reproduce',
    'CC-BY-SA-4.0': 'attribution-sharealike 4.0 international',
    'CC-BY-4.0': 'attribution 4.0 international',
    'CC0': 'cc0 1.0 universal',
    'GPL-3.0': 'gnu general public license version 3',
    'MPL-2.0': 'mozilla public license version 2',
}
fence = re.compile(r'^ {0,3}(`{3,}|~{3,})[ \t]*([^\n]*)\n(.*?)^ {0,3}\1[ \t]*$', re.M | re.S)
math = re.compile(r'(?<!\\)\$\$(.+?)(?<!\\)\$\$|(?<![\\$])\$(?![ $\n])([^\n$]+?)(?<![ \\])\$(?![\d$])|\\\[(.+?)\\\]|\\\(([^\n]+?)\\\)', re.S)

def items(s):
    for m in fence.finditer(s):
        lang = (m[2].split() or [''])[0].lower().strip('{}.')
        if lang and re.fullmatch('[a-z0-9+#._-]+',lang):
            yield ('display' if lang=='math' else 'diagram' if lang=='mermaid' else 'code',lang,m[3])
    prose = re.sub(r'`[^`\n]*`',' ',fence.sub('\n',s))
    for m in math.finditer(prose):
        formula = next(x for x in m.groups() if x)
        if '\n\n' not in formula and not re.fullmatch(r'[0-9., ]+',formula):
            yield ('display' if m[1] or m[3] else 'inline','math',formula.strip())

def get(line):
    name,*args = line.split()
    rev = args[0] if args else 'HEAD'
    target = root / name.replace('/','_')
    if target.exists(): return
    try:
        docs,license = {},None
        with urllib.request.urlopen(f'https://codeload.github.com/{name}/tar.gz/{rev}',timeout=35) as response, tarfile.open(fileobj=response,mode='r|gz') as archive:
            sha = archive.pax_headers['comment']
            assert re.fullmatch('[0-9a-f]{40}',sha) and rev in ('HEAD',sha)
            for member in archive:
                if member.offset > 250_000_000: break
                if not member.isfile() or member.size>512000: continue
                path = member.name.split('/',1)[-1]
                if re.fullmatch(r'(?i)(license|licence|copying)(\.md|\.txt)?',path):
                    notice = ' '.join(archive.extractfile(member).read().decode(errors='replace').lower().split())
                    license = next((k for k,v in licenses.items() if v in notice),None)
                elif path.lower().endswith(('.md','.mdx')) and len(docs)<3000:
                    docs[path] = archive.extractfile(member).read().decode(errors='replace').replace('\r\n','\n')
        if not license: return
        pool = {}
        for path,s in docs.items():
            for kind,lang,value in items(s):
                if value.strip() and len(value.encode())<=4096 and '\0' not in value:
                    pool.setdefault((kind,lang,value),path)
        data=[]
        for group,cap in [(('inline','display'),150),(('code',),150),(('diagram',),50)]:
            choices = sorted((k for k in pool if k[0] in group),key=lambda k:hashlib.sha256(repr(k).encode()).digest())
            for k in choices[:cap]: data.append([*k,pool[k]])
        if data: target.write_text(json.dumps([name,sha,license,data]))
    except Exception as e: print(name,type(e).__name__,flush=True)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(6) as workers:
        list(workers.map(get,sys.stdin))
