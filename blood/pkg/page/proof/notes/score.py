"""Run on the rental. Only open errors leave the aggregate counters."""
import collections, html, json, re, subprocess, sys, tempfile, unicodedata
from pathlib import Path

def structure(s):
    main = s.split('<annotation')[0]
    text = html.unescape(re.sub('<[^>]*>', '', main))
    text = unicodedata.normalize('NFKD',text).translate(str.maketrans('−∣∥∗','-|‖*','\u2061\u2062\u2063\u200b\ufe0f'))
    text=text.replace('⃗','→').replace('̅','̄').replace('ˉ','̄')
    counts = [len(re.findall('<'+tag+r'\b',main)) for tag in ('mfrac','msqrt','mroot','mtable','mtr','m(sub|under)','m(sup|over)','m(subsup|underover)')]
    return ''.join(text.split()), counts

def color(value,ref,got):
    data = value.encode()
    assert len(data)==len(ref)==len(got)
    if not re.search('[1-9]',got) and re.search('[1-9]',ref): return 'plain'
    for m in re.finditer('2{3,}|4{3,}',ref):
        if '11' in got[m.start():m.end()]: return 'keyword in '+m[0][0]
    for m in re.finditer('1{2,}',ref):
        a,b=m.span()
        if got[a:b] in ('2'*(b-a),'4'*(b-a)): return 'overrun '+got[a]
    return 'ok'

def score(split):
    totals=collections.Counter()
    langs=collections.defaultdict(collections.Counter)
    projects=collections.defaultdict(set)
    misses=[]
    with tempfile.TemporaryDirectory() as directory:
        rows=[]; diagrams=[]
        for project in json.loads(Path('/tmp/'+split+'.json').read_text()):
            for kind,lang,value,path,ref in project['rows']:
                folder=Path(directory)/str(len(rows)+len(diagrams))
                folder.mkdir()
                file=folder/('input.'+(kind if lang=='math' else lang))
                file.write_text(value)
                (diagrams if kind=='diagram' else rows).append((str(file),project['name'],path,lang,value,ref))
        for i in range(0,len(rows),150):
            batch=rows[i:i+150]
            result=subprocess.check_output(['/tmp/probe',*[r[0] for r in batch]],timeout=40).decode().rstrip('\n').split('\n')
            for (_,name,path,lang,value,ref),got in zip(batch,result,strict=True):
                if lang=='math':
                    if got.startswith('source'):
                        status='source'
                        at=int(got.split()[1])
                        tail=value.encode()[at:].decode(errors='replace')
                        reason=re.match(r'\\[A-Za-z]+|.',tail,re.S)
                        reason=reason[0] if reason else 'end'
                    else:
                        ours=structure(json.loads(got[3:]))
                        expected=structure(ref)
                        status='full' if ours==expected else 'partial'
                        reason='structure' if ours[0]==expected[0] else 'symbols'
                    totals['math '+status]+=1
                else:
                    reason=color(value,ref,got)
                    status='full' if reason=='ok' else 'plain' if reason=='plain' else 'wrong'
                    totals['code '+status]+=1
                    langs[lang][status]+=1
                if split=='open' and status!='full':
                    projects[lang,reason].add(name)
                    misses.append([lang,reason,name,path,value,got,ref])
        if diagrams:
            subprocess.run(['/tmp/draw',*[r[0] for r in diagrams]],timeout=60,check=True)
        for file,name,path,lang,value,_ in diagrams:
            error=json.loads(Path(file+'.new').read_text())['error']
            totals['diagram '+('source' if error else 'drawn')]+=1
            if split=='open' and error:
                projects[lang,error].add(name)
                misses.append([lang,error,name,path,value])
    print(split,dict(totals))
    if split=='open':
        Path('/tmp/misses').write_text(json.dumps(misses))
        for key in sorted(projects,key=lambda k:-len(projects[k])):
            if len(projects[key])>=2: print(key,len(projects[key]))
        print(dict(langs))
if __name__=='__main__': score(sys.argv[1])
