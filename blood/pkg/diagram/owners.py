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
        elif 'pele-cluster' in classes: key=('extra',el.get('data-id'))
        else:continue
        pele[key]
        for text in el.iter('{http://www.w3.org/2000/svg}text'):
            claimed.add(text)
            pele[key].append(visible(text,join))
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
