"""Compare visible text, connections and values, then inspect scene geometry."""
import owners
import collections, datetime, html, itertools, json, math, re, sys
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
def overlap(a,b):
    return all(min(a[i]+a[i+2],b[i]+b[i+2])-max(a[i],b[i])>0.1 for i in range(2))
def inside(a,b):
    return all(a[i]>=b[i]-0.1 and a[i]+a[i+2]<=b[i]+b[i+2]+0.1 for i in range(2))
def geometry(n,g):
    nodes=n['nodes']
    boxes=n['boxes']
    g['drawings']+=int(bool(nodes or boxes))
    g['node overlaps']+=sum(overlap(a,b) for a,b in itertools.combinations(nodes,2))
    g['label overlaps']+=sum(overlap(a,b) for a,b in itertools.combinations(boxes,2))
    g['outside']+=n['outside']+sum(not inside(b,[0,0]+n['size']) for b in nodes+boxes)
    for b in boxes:
        for i,r in enumerate(nodes):
            if b[4]==i: g['text outside node']+=not inside(b,r)
            else: g['label on node']+=overlap(r,b)
    for x,y,i in n['ends']:
        left,top,w,h=nodes[int(i)]
        dx=abs(x-left-w/2)
        dy=abs(y-top-h/2)
        if not w*h: continue
        shape=n['shapes'][int(i)].split('.')[-1]
        if shape=='Diamond': dist=abs(dx*2/w+dy*2/h-1)*min(w,h)/2
        elif shape in ('Circle','DoubleCircle'): dist=abs(math.hypot(dx,dy)-w/2)
        elif shape in ('Rect','Subroutine'): dist=abs(max(dx-w/2,dy-h/2))
        elif shape in ('Rounded','Stadium'):
            radius=min(w,h)/2 if shape=='Stadium' else min(8,min(w,h)*.4)
            u,v=dx-w/2+radius,dy-h/2+radius
            dist=abs(math.hypot(max(0,u),max(0,v))+min(0,max(u,v))-radius)
        elif shape=='Cylinder':
            r=min(8,h*.2)
            dist=abs(dx-w/2) if dy<h/2-r else abs(math.hypot(2*dx/w,(dy-h/2+r)/r)-1)*r
        elif shape in ('Hexagon','Asymmetric','Trapezoid','TrapezoidAlt','Parallelogram','ParallelogramAlt'):
            a,b=x-left,y-top
            z=min(h*.25,w*.2)
            if shape=='Hexagon': z=min(h*.28,w*.25)
            if shape=='Asymmetric':z=min(h*.30,w*.22)
            poly={'Hexagon':[(z,0),(w-z,0),(w,h/2),(w-z,h),(z,h),(0,h/2)],
                  'Asymmetric':[(0,0),(w,0),(w,h),(0,h),(z,h/2)],
                  'Trapezoid':[(z,0),(w-z,0),(w,h),(0,h)],
                  'TrapezoidAlt':[(0,0),(w,0),(w-z,h),(z,h)],
                  'Parallelogram':[(z,0),(w,0),(w-z,h),(0,h)],
                  'ParallelogramAlt':[(0,0),(w-z,0),(w,h),(z,h)]}[shape]
            dist=math.inf
            for (sx,sy),(ex,ey) in zip(poly,poly[1:]+poly[:1]):
                u,v=ex-sx,ey-sy
                t=min(1,max(0,((a-sx)*u+(b-sy)*v)/(u*u+v*v)))
                dist=min(dist,math.hypot(a-sx-t*u,b-sy-t*v))
        else:
            g['unsupported ends']+=1
            continue
        g['checked ends']+=1
        g['off border']+=dist>0.5
def pele_geometry(svg,g):
    rects=[]
    parents={child:parent for parent in svg.iter() for child in parent}
    for el in svg.iter():
        if 'pele-node' not in el.get('class','').split(): continue
        rect=el.find('{*}rect')
        m=re.fullmatch(r'translate\(([-.\d]+)[ ,]+([-.\d]+)\)',el.get('transform',''))
        if rect is None or not m: continue
        x,y,w,h=[float(rect.get(k,'0')) for k in ('x','y','width','height')]
        x+=float(m[1])
        y+=float(m[2])
        parent=parents.get(el)
        while parent is not None:
            transform=parent.get('transform')
            if transform:
                shift=re.fullmatch(r'translate\(([-.\d]+)[ ,]+([-.\d]+)\)',transform)
                if not shift: break
                x+=float(shift[1])
                y+=float(shift[2])
            parent=parents.get(parent)
        else: rects.append([x,y,w,h])
    g['Pele rectangles']+=len(rects)
    g['Pele overlaps']+=sum(overlap(a,b) for a,b in itertools.combinations(rects,2))
    if rects:
        g['Pele drawings checked']+=1
        if svg.get('viewBox'):
            bounds=list(map(float,svg.get('viewBox').split()))
            g['Pele outside']+=sum(not inside(r,bounds) for r in rects)
def run(split):
    cases=json.loads(Path('.run/'+split+'.json').read_text())
    result=collections.defaultdict(collections.Counter)
    geo=collections.Counter()
    before=collections.Counter()
    with open(split+'.tsv','w') as out:
        for p,(source,j,k) in cases.items():
            n=json.loads(Path(p+'.new').read_text())
            m=json.loads(Path(p+'.old').read_text())
            kind=m.get('type',n['kind'])
            kind=k or {'graph':'flowchart','gitGraph':'git','quadrantChart':'quadrant','xychart':'xy','sequenceDiagram':'sequence','classDiagram':'class','erDiagram':'er','stateDiagram-v2':'state'}.get(kind,kind)
            geometry(n,geo)
            try:
                if 'error' not in m: pele_geometry(oldsvg(p),geo)
                reason=compare(m,n,p)
                if split=='work' and compare(m,n,p,False)=='same':before[kind]+=1
            except (ValueError,KeyError,TypeError,ET.ParseError,IndexError,OverflowError): reason='unverified'
            result[kind][reason]+=1
            print(source,j,kind,reason,sep='\t',file=out)
    for k in kinds+sorted(set(result)-set(kinds)):
        c=result[k]
        print(split,k,c['same'],'/',sum(c.values()),dict(c))
    print(split,dict(geo))
    if before:print("without line joining",dict(before))
if __name__=='__main__':
    for split in sys.argv[1:]:run(split)
