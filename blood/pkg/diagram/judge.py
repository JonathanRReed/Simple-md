"""Compare visible text, connections and values, then inspect scene geometry."""
# /// script
# requires-python = ">=3.12"
# dependencies = ["shapely>=2", "pillow", "svg.path"]
# ///
import owners
import geometry
import math, collections, datetime, html, json, re, sys
from xml.etree import ElementTree as ET
from cases import Path,kinds

def norm(s):
    return ' '.join(html.unescape(re.sub(r'<br\s*/?>',' ',s or '')).split())
def oldsvg(p):
    return ET.parse(p+'.old.svg').getroot()
def labels(svg):
    return {norm(''.join(t.itertext())) for t in svg.iter() if t.tag.endswith('}text') and norm(''.join(t.itertext()))}
def connections(m):
    t=m['type']
    if t=='flowchart': return [(e['start'],e['end'],norm(e.get('text'))) for e in m['edges']]
    if t=='sequence': return [(e['from'],e['to'],norm(e.get('message'))) for e in m['messages'] if e.get('from') and e.get('to') and e['type']!=2]
    if t=='class': return [(e['id1'],e['id2'],norm(e.get('title'))) for e in m['relations']]+[(key,note['class'],'') for key,note in m['notes'].items() if note.get('class')]
    if t=='state': return [(e['start'],e['end'],norm(e.get('label'))) for e in m['graph']['edges']]
    if t=='er':
        ids={v['id']:k for k,v in m['entities'].items()}
        return [(ids.get(e['entityA'],e['entityA']),ids.get(e['entityB'],e['entityB']),norm(e.get('roleA'))) for e in m['relationships']]
    if t=='gitGraph': return [(parent,k,'') for k,c in m['commits'].items() for parent in c['parents']]
    if t=='mindmap': return [('n'+str(v['id']),'n'+str(c['id']),'') for v in m['nodes'] for c in v['children']]
    return []
def day(s):
    return (datetime.date.fromisoformat(s)-datetime.date(1970,1,1)).days
def tasks(m):
    def timestamp(s):
        if re.fullmatch(r'\d{1,2}:\d{2}(:\d{2})?',s):
            parts=list(map(int,s.split(':')))+[0]
            return (parts[0]*3600+parts[1]*60+parts[2])/86400
        if m['dateFormat'].strip()=='YYYY':return day(s+'-01-01')
        if m['dateFormat'].strip()=='X':return int(s)/86400
        if m['dateFormat'].strip()=='x':return int(s)/86400000
        return day(s)
    def excluded(day):
        date=datetime.date(1970,1,1)+datetime.timedelta(days=day)
        weekday=date.strftime('%A').lower()
        weekend=date.weekday() in ((4,5) if m.get('weekend')=='friday' else (5,6))
        names={weekday,date.isoformat()}
        return not names.intersection(m['includes']) and (names.intersection(m['excludes']) or weekend and 'weekends' in m['excludes'])
    starts={}
    for task in m['tasks']:
        start=(task['raw'].get('start') or '').strip()
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}',start):starts[task['id']]=day(start)
    ends={}
    prev=0
    for task in m['tasks']:
        raw=task['raw']
        start=(raw.get('start') or '').strip()
        end=raw['end'].strip()
        if start.startswith('after '): start=max(ends[k] for k in start.split()[1:])
        else: start=timestamp(start) if start else prev
        starts[task['id']]=start
        if re.fullmatch(r'[0-9.]+[dhwms]',end):
            prev=start+float(end[:-1])*dict(d=1,h=1/24,w=7,m=1/1440,s=1/86400)[end[-1]]
            cursor=start+1
            if m['excludes']:
                while cursor<=prev:
                    if cursor-start>50000:raise ValueError('range')
                    if excluded(math.floor(cursor)):prev+=1
                    cursor+=1
        elif end.startswith('until '):prev=min(starts[key] for key in end.split()[1:])
        elif end=='0': prev=start
        else: prev=timestamp(end)+int(m['inclusiveEndDates'])
        ends[task['id']]=prev
        yield (norm(task['task']),[start,prev])
def values(m,items):
    t=m['type']
    def get(role):return [(norm(i['text']),i['values']) for i in items if i['role']==role]
    if t=='journey':
        return [(i['id'],i['text'],i['values'],i['target']) for i in items if i['role']=='step']==[
            (task['section'],task['task'],[task['score']],', '.join(task['people'])) for task in m['tasks']]
    if t=='pie':return sorted(get('slice'))==sorted((norm(k),[v]) for k,v in m['sections'].items())
    if t=='xychart':return [(i['role'],i['text'],i['values']) for i in items if i['role'] in ('bar','line')]==[(s['type'],s['title'],[v[1] for v in s['data']]) for s in m['plots']]
    if t=='quadrantChart':return get('point')==[(norm(p['text']['text']),[p['x'],p['y']]) for p in m['points']]
    if t=='gantt':return get('task')==list(tasks(m))
    if t=='timeline':return [(i['role'],norm(i['text'])) for i in items if i['role'] in ('period','event')]==[pair for r in m['periods'] for pair in [('period',norm(r['text']))]+[('event',norm(e)) for e in r['events']]]
    return True
def mapped(k):
    return {'__st_start_0_0':'root_start','__st_end_0_0':'root_end'}.get(k,k)
def compare(m,n,p,join=True):
    if 'error' in m or n['error']: return 'same' if 'error' in m and n['error'] else 'accept'
    if m['type'] in ('class','er','state'):return owners.graph(m,n,oldsvg(p),norm,connections,join)
    if m['type']=='sequence': return owners.sequence(m,n,oldsvg(p),norm,join)
    if m['type']=='flowchart':
        return owners.flow(m,n,oldsvg(p),norm,join)
    edges=[(mapped(i['id']),mapped(i['target']),norm(i['text'])) for i in n['items'] if i['role']=='edge']
    if sorted(edges)!=sorted(connections(m)): return 'edges'
    if not values(m,n['items']):return 'values'
    if m['type']=='journey':
        expected={str(i) for i in range(1,6)} | set(m['sections']) | {m.get('title','')}
        for task in m['tasks']:expected.update([task['task'],', '.join(task['people'])])
        return 'same' if expected-{''}==set(n['labels']) else 'text'
    svg=oldsvg(p)
    if m['type'] in ('gitGraph','mindmap'):
        if not owners.branches(m,n,svg,norm,join):return 'owner or text'
        if m['type']=='mindmap':return 'same'
    if m['type']=='gitGraph' and join:
        groups=collections.Counter(norm(t) for t,b in zip(n['labels'],n['boxes']) if int(b[4])>=1800)
        old=collections.Counter(norm(owners.visible(t,True)) for el in svg.iter() if 'pele-branch' in el.get('class','').split() for t in el.iter('{http://www.w3.org/2000/svg}text'))
        return 'same' if groups==old else 'branch'
    if m['type']=='gantt':
        tasks_in_order=[norm(i['text']) for i in n['items'] if i['role']=='task' and 'vert,' not in i['target']]
        verts=[]
        for entry,original in zip((i for i in n['items'] if i['role']=='task'),m['tasks']):
            if 'vert,' in entry['target']:verts.append((entry['id'] or original['id'],norm(entry['text'])))
        if sorted(verts)!=sorted((el.get('data-id'),norm(owners.visible(el,join))) for el in svg.iter() if el.get('class')=='pele-vert-label'):return 'marker'
        drawn=[norm(' '.join(owners.visible(t,join) for t in el.iter('{http://www.w3.org/2000/svg}text'))) for el in svg.iter() if 'pele-task' in el.get('class','').split()]
        if tasks_in_order!=drawn:return 'task'
    old={norm(owners.visible(t,join)) for t in svg.iter('{http://www.w3.org/2000/svg}text') if norm(owners.visible(t,join))}
    if old!={norm(x) for x in n['labels'] if norm(x)}: return 'text'
    return 'same'
def run(split):
    cases=json.loads(Path('.run/'+split+'.json').read_text())
    result=collections.defaultdict(collections.Counter)
    totals=collections.defaultdict(collections.Counter)
    faults=collections.defaultdict(collections.Counter)
    details=[]
    def score(p,k,name,drawing):
        if drawing is None:return
        totals[k][name]+=1
        try:
            found=drawing()
        except (ValueError,KeyError,TypeError,ET.ParseError,IndexError,OverflowError) as err:
            found={'unverified':1}
            if split not in ('fresh','trial','round','third','sample'):print(p,name,err)
        faults[name].update(found)
        totals[k][name+' clean']+=not found
        if split not in ('fresh','trial','round','third','sample'):details.append([p,k,name,found])
    before=collections.Counter()
    with open('.run/'+split+'.tsv','w') as out:
        for p,(source,j,k) in cases.items():
            n=json.loads(Path(p+'.new').read_text())
            m=json.loads(Path(p+'.old').read_text())
            kind=m.get('type',n['kind'])
            kind=k or {'graph':'flowchart','gitGraph':'git','quadrantChart':'quadrant','xychart':'xy','sequenceDiagram':'sequence','classDiagram':'class','erDiagram':'er','stateDiagram-v2':'state'}.get(kind,kind)
            totals[kind]['cases']+=1
            score(p,kind,'Blood',None if n['error'] else lambda:geometry.native(n,m))
            score(p,kind,'Pele',None if 'error' in m else lambda:geometry.pele(oldsvg(p),m))
            if split in ('trial','round','third','sample'):continue
            try:
                reason=compare(m,n,p)
                if split=='work' and compare(m,n,p,False)=='same':before[kind]+=1
            except (ValueError,KeyError,TypeError,ET.ParseError,IndexError,OverflowError): reason='unverified'
            result[kind][reason]+=1
            print(source,j,kind,reason,sep='\t',file=out)
    if split not in ('trial','round','third','sample'):
        for k in kinds+sorted(set(result)-set(kinds)):
            c=result[k]
            print(split,k,c['same'],'/',sum(c.values()),dict(c))
    for k,c in sorted(totals.items()):print(split,k,dict(c))
    print(split,'total',dict(sum(totals.values(),collections.Counter())))
    for name,c in faults.items():print(split,name,dict(c))
    if details:Path('.run/'+split+'.faults').write_text(json.dumps(details,indent=1))
    if before:print("without line joining",dict(before))
def examples():
    failed = False
    for source in sorted(Path('examples').glob('*.mmd')):
        p = '.run/sheet-'+source.name
        assert Path(p).read_bytes()==source.read_bytes()
        n = json.loads(Path(p+'.new').read_text())
        assert not n['error'], n['error']
        faults = geometry.native(n)
        if source.stem=='queue':
            nodes = dict(zip((i['id'] for i in n['items'] if i['role']=='node'),n['nodes']))
            # An exit on the outer face must travel out of the group before turning back.
            edges = [i for i in n['items'] if i['role']=='edge']
            group = len(nodes)+len(n['clusters'])+next(i for i,e in enumerate(edges) if e['id']=='Queue')
            stroke = next(s for s in n['strokes'] if s[0]==group)
            if abs(stroke[2]-sum(nodes['Queue'][::2]))>.5 or stroke[6]<=stroke[2]:
                faults['wrong face'] += 1
            if nodes['Mail'][0] < nodes['Queue'][0]+nodes['Queue'][2]:
                faults['backwards exit'] += 1
        print(source.name,dict(faults))
        failed |= bool(faults)
    if failed:
        raise SystemExit(1)


if __name__=='__main__':
    if sys.argv[1:]==['examples']:
        examples()
        raise SystemExit
    for split in sys.argv[1:]:run(split)
