"""Compare visible flowchart labels within the owning group, preserving order."""
import re,collections

def visible(t,join):
    if not join:return ''.join(t.itertext())
    s=t.text or ''
    for child in t:
        if child.get('y') is not None or child.get('dy') is not None:s+=' '
        s+=visible(child,True)+(child.tail or '')
    return s

def flow(m,n,svg,norm,join=True):
    nodes=[i['id'] for i in n['items'] if i['role']=='node']
    edges=[(i['id'],i['target']) for i in n['items'] if i['role']=='edge']
    links={e['id']:(e['start'],e['end']) for e in m['edges']}
    if sorted(edges)!=sorted(links.values()):return 'edges'
    blood=collections.defaultdict(list)
    pele=collections.defaultdict(list)
    for key in nodes:blood['node',key]
    for text,box in zip(n['labels'],n['boxes']):
        g=int(box[4])
        key=('node',nodes[g]) if 0<=g<len(nodes) else ('edge',g-len(nodes)) if len(nodes)<=g<len(nodes)+len(edges) else ('extra',g)
        blood[key].append(text)
    claimed=set()
    for el in svg.iter():
        classes=el.get('class','').split()
        if 'pele-node' in classes: key=('node',el.get('data-id'))
        elif 'pele-edge-label' in classes: key=('edge',el.get('data-id'))
        elif 'pele-cluster' in classes or 'pele-cluster-title' in classes: key=('extra',el.get('data-id'))
        else:continue
        pele[key]
        for text in el.iter('{http://www.w3.org/2000/svg}text'):
            claimed.add(text)
            if text.get('fill')!='none':pele[key].append(visible(text,join))
    for i,text in enumerate(svg.iter('{http://www.w3.org/2000/svg}text')):
        if text not in claimed:pele['extra',i].append(visible(text,join))
    def canon(data,edgekeys):
        result=[]
        for k,v in data.items():
            role,ident=k
            if role=='edge':ident=edgekeys[ident]
            if role=='extra':ident=''
            label=norm(' '.join(v)) if join else tuple(map(norm,v))
            if role=='node' or label:result.append((role,ident,label))
        return sorted(result)
    return 'same' if canon(blood,edges)==canon(pele,links) else 'owner or text'

def sequence(m,n,svg,norm,join=True):
    def lines(el):
        return norm(' '.join(visible(t,join) for t in el.iter('{http://www.w3.org/2000/svg}text')))
    actor_ids=[i['id'] for i in n['items'] if i['role']=='node']
    messages=[(i['id'],i['target'],i['role']) for i in n['items'] if i['role'] in ('edge','note')]
    expected=[]
    text={}
    actors={}
    extras=[]
    claimed=set()
    for el in svg.iter():
        classes=el.get('class','').split()
        ident=el.get('data-id')
        if 'pele-actor' in classes:
            if ident in actors and actors[ident]!=lines(el):return 'actor'
            actors[ident]=lines(el)
        elif 'pele-edge-label' in classes or 'pele-note' in classes:
            text[ident]=lines(el)
        elif 'pele-frame-kind' in classes or 'pele-frame-label' in classes or 'pele-cluster-label' in classes or 'pele-sequence-number' in classes:
            extras.append(lines(el))
        else:continue
        claimed.update(el.iter('{http://www.w3.org/2000/svg}text'))
    for t in svg.iter('{http://www.w3.org/2000/svg}text'):
        if t not in claimed:extras.append(lines(t))
    for i,e in enumerate(m['messages']):
        if not e.get('from') or not e.get('to'):continue
        expected.append((e['from'],e['to'],'note' if e['type']==2 else 'edge',text.get('i'+str(i),'')))
    if messages!=[v[:3] for v in expected]:return 'edges'
    if actor_ids!=list(m['actors']):return 'actors'
    actual=collections.defaultdict(list)
    for s,b in zip(n['labels'],n['boxes']):actual[int(b[4])].append(s)
    for i,key in enumerate(actor_ids):
        vals=actual.pop(i,[])
        if len(vals)%2==0 and vals[:len(vals)//2]==vals[len(vals)//2:]:vals=vals[:len(vals)//2]
        if norm(' '.join(vals))!=actors.get(key):return 'actor'
    events=[e for e in n['items'] if e['role'] in ('edge','note')]
    for e,v in zip(events,expected):
        vals=actual.pop(e['group'],[])
        if norm(' '.join(vals))!=v[3]:return 'owner or text'
    if collections.Counter(norm(s) for group in actual.values() for s in group)!=collections.Counter(extras):return 'frame or number'
    return 'same'

def graph(m,n,svg,norm,connections,join=True):
    """Use rendered data-id for each visible label. Keep parallel edges distinct."""
    native=[i for i in n['items'] if i['role']=='node']
    edges=[(i['id'],i['target']) for i in n['items'] if i['role']=='edge']
    target=[(x,y) for x,y,_ in connections(m)]
    if edges!=target and sorted(edges)!=sorted(target):return 'edges'
    keys={}
    if m['type']=='state':
        keys={e['id']:(e['start'],e['end']) for e in m['graph']['edges']}
    elif m['type']=='class':
        keys={f'id_{a}_{b}_{i+1}':(a,b) for i,(a,b) in enumerate(target[:len(m['relations'])])}
    else:
        keys={f"id_{e['entityA']}_{e['entityB']}_{i}":target[i] for i,e in enumerate(m['relationships'])}
    ours=collections.defaultdict(list)
    old=collections.defaultdict(list)
    for node in native:ours['node',node['id']]
    for s,b in zip(n['labels'],n['boxes']):
        i=int(b[4])
        if 0<=i<len(native):owner=('node',native[i]['id'])
        elif len(native)<=i<len(native)+len(edges):owner=('edge',edges[i-len(native)])
        elif 10000<=i<10000+len(edges):owner=('end',edges[i-10000])
        elif i<0 and 'clusters' in n:owner=('cluster',n['clusters'][i])
        else:owner=('extra','')
        ours[owner].append(s)
    claimed=set()
    for el in svg.iter():
        classes=el.get('class','').split()
        ident=el.get('data-id')
        if 'pele-node' in classes or 'pele-note' in classes:owner=('node',ident)
        elif 'pele-edge-label' in classes:owner=('edge',keys[ident])
        elif 'pele-cluster' in classes and 'clusters' in n:owner=('cluster',ident)
        else:continue
        old[owner]
        for t in el.iter('{http://www.w3.org/2000/svg}text'):
            claimed.add(t)
            old[owner].append(visible(t,join))
    if m['type']=='class':
        for edge,rel in zip(target,m['relations']):
            for k in ('relationTitle1','relationTitle2'):
                if rel.get(k) not in (None,'none',''):old['end',edge].append(rel[k])
    for t in svg.iter('{http://www.w3.org/2000/svg}text'):
        if t not in claimed and t.get('class')!='pele-cardinality':old['extra',''].append(visible(t,join))
    def canon(d):
        return {k:(norm(' '.join(v)) if join else tuple(map(norm,v))) for k,v in d.items() if k[0]!='cluster' or v}
    return 'same' if canon(ours)==canon(old) else 'owner or text'

def branches(m,n,svg,norm,join=True):
    git=m['type']=='gitGraph'
    expected={}
    for el in svg.iter():
        if ('pele-commit' if git else 'pele-node') in el.get('class','').split():
            expected[el.get('data-id')]=[visible(t,join) for t in el.iter('{http://www.w3.org/2000/svg}text')]
    groups=collections.defaultdict(list)
    for label,b in zip(n['labels'],n['boxes']):groups[int(b[4])].append(label)
    nodes=[item for item in n['items'] if item['role']=='node']
    for i,node in enumerate(nodes):
        ident=node['id'] if git else m['nodes'][i]['nodeId']
        if ident not in expected:return False
        ours=groups[i+1000 if git else i]
        theirs=expected[ident]
        if join:
            if norm(' '.join(ours))!=norm(' '.join(theirs)):return False
        elif ours!=theirs:return False
    return len(expected)==len(nodes)
