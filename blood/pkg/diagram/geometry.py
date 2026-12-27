"""Shared point-space checks for the native scene and Pele SVG."""
from collections import Counter, defaultdict
from functools import lru_cache
import math

from PIL import ImageFont
from shapely import LineString, MultiLineString, Point, Polygon, STRtree, box
from shapely.affinity import rotate


def rect(x, y, w, h):
    return box(x, y, x+w, y+h)


@lru_cache(None)
def font(bold):
    return ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 256, index=int(bold))


def text_box(text, x, cy, size, anchor, bold):
    w = font(bold).getlength(text)*size/256
    return rect(x-anchor*w, cy-size/2, w, size)


def pairs(shapes):
    tree = STRtree(shapes)
    for i, a in enumerate(shapes):
        for j in tree.query(a, predicate='intersects'):
            if j > i:
                yield a, shapes[j]


def kink(points):
    # Ignore a straight diagonal and normal rounded right angles.
    if len(points) < 3:
        return False
    a, b = points[0], points[-1]
    if math.dist(a, b) < 12:
        return False
    axis = int(abs(b[0]-a[0]) > abs(b[1]-a[1]))
    across = [p[axis] for p in points]
    span = max(across)-min(across)
    return 0.4 < span <= 8 and not LineString(points).simplify(.25).equals(LineString([a,b]))


class Picture:
    def __init__(self, bounds):
        self.bounds = bounds.buffer(.5)
        self.nodes = {}
        self.labels = []
        self.frames = {}
        self.groups = {}
        self.names = {}
        self.tips = []
        self.edges = defaultdict(list)
        self.faults = Counter()

    def check_bounds(self, shape):
        if not self.bounds.covers(shape):
            self.faults['outside'] += 1

    def edge(self, key, points):
        if len(points) < 2:
            return
        parts = self.edges[key]
        if parts and math.dist(parts[-1][-1], points[0]) < .01:
            parts[-1].extend(points[1:])
        else:
            parts.append(points)

    def check_shafts(self):
        # Native normal heads are 8 pt long. The shaft extends half a
        # point into the base. Join sampled segments before measuring.
        ends = []
        for parts in self.edges.values():
            for part in parts:
                length = LineString(part).length
                ends.extend((point,length) for point in (part[0],part[-1]))
        tree = STRtree([Point(point) for point,_ in ends])
        for tip in self.tips:
            lengths = [ends[i][1] for i in tree.query(tip.buffer(8))
                       if abs(math.dist(tip.coords[0],ends[i][0])-7.5) < .05]
            if not lengths:
                self.faults['missing shaft'] += 1
            elif max(lengths) < 7.99:
                self.faults['short shaft'] += 1

    def membership(self, model):
        # Use the independent parser's declarations, never layout ranks or ports.
        if model.get('type') != 'flowchart':
            return
        members = {g['id']:set(g['nodes']) for g in model['subgraphs']}
        titles = {g['id']:g.get('title','') for g in model['subgraphs']}
        for key,children in members.items():
            frame = self.groups.get(key)
            if frame is None:
                frame = next((r for name,r in self.groups.items() if name.strip('`')==titles[key]),None)
            if frame is None:
                self.faults['missing frame'] += 1
                continue
            expected = children.copy()
            pending = list(children)
            while pending:
                more = members.get(pending.pop(),set()) - expected
                expected.update(more)
                pending.extend(more)
            actual = {self.names[i] for i,node in self.nodes.items()
                      if i in self.names and frame.buffer(.5).covers(node)}
            if actual != expected.intersection(model['nodes'].keys() - members.keys()):
                self.faults['wrong members'] += 1

    def inspect(self):
        nodes = list(self.nodes.values())
        for frame in self.groups.values():
            self.check_bounds(frame)
            for node in nodes:
                if frame.intersects(node) and not frame.buffer(.5).covers(node):
                    self.faults['split member'] += 1
        for a,b in pairs(list(self.groups.values())):
            if a.overlaps(b) and a.intersection(b).area > .5:
                self.faults['crossed frames'] += 1
        for shape in nodes:
            self.check_bounds(shape)
        for a,b in pairs(nodes):
            if a.intersection(b).area > .5:
                self.faults['node overlap'] += 1
        labels = [shape for shape,owner in self.labels]
        for tip in self.tips:
            self.check_bounds(tip)
            if any(label.contains(tip) for label in labels):
                self.faults['covered tip'] += 1
        for a,b in pairs([tip.buffer(1) for tip in self.tips]):
            if a.intersection(b).area > .01:
                self.faults['stacked tips'] += 1
        for a,b in pairs(labels):
            if a.intersection(b).area > 1:
                self.faults['label overlap'] += 1
        node_tree = STRtree(nodes)
        for shape,owner in self.labels:
            for j in node_tree.query(shape, predicate='intersects'):
                if self.nodes.get(owner) is not nodes[j] and shape.intersection(nodes[j]).area > 1:
                    self.faults['foreign label'] += 1
            self.check_bounds(shape)
            frame = self.frames.get(owner,self.nodes.get(owner))
            if frame is not None and not frame.buffer(.5).covers(shape):
                self.faults['overflow'] += 1
        obstacles = [node.buffer(-.5) for node in nodes] + labels
        tree = STRtree(obstacles)
        lines = []
        for key,parts in self.edges.items():
            line = MultiLineString(parts)
            lines.append(line)
            if any(kink(part) for part in parts):
                self.faults['kink'] += 1
            ends = [Point(parts[0][0]),Point(parts[-1][-1])]
            for j in tree.query(line, predicate='intersects'):
                if j < len(nodes):
                    # Git strokes run center to center under their own commit dots.
                    if not any(nodes[j].contains(end) for end in ends):
                        self.faults['edge through node'] += 1
                else:
                    self.faults['edge through text'] += 1
        for a,b in pairs(lines):
            shared = a.intersection(b).length
            if shared <= 4 and a.intersection(b.buffer(.5)).length <= 12:
                continue
            # A common trunk is allowed only at a shared start or end,
            # with the two strokes travelling in the same direction.
            trunk = 0
            for i in (0,-1):
                u,v = a.geoms[i].coords,b.geoms[i].coords
                if u[i] != v[i]:
                    continue
                j = 1 if i==0 else -2
                if sum((u[j][k]-u[i][k])*(v[j][k]-v[i][k]) for k in (0,1))>0:
                    trunk += LineString([u[i],u[j]]).intersection(LineString([v[i],v[j]])).length
            if trunk==0 or shared>trunk+.5:
                self.faults['shared path'] += 1
        return self.faults


def outline(r, shape):
    x,y,w,h = r
    if shape == 'Diamond':
        return Polygon([(x+w/2,y),(x+w,y+h/2),(x+w/2,y+h),(x,y+h/2)])
    if shape in ('Circle','DoubleCircle'):
        return Point(x+w/2,y+h/2).buffer(w/2)
    if shape in ('Stadium','Rounded'):
        radius = min(w,h)*.5 if shape == 'Stadium' else min(8,min(w,h)*.4)
        return rect(x+radius,y+radius,w-2*radius,h-2*radius).buffer(radius)
    z = min(h*.25,w*.2)
    if shape == 'Hexagon':
        z = min(h*.28,w*.25)
        return Polygon([(x+z,y),(x+w-z,y),(x+w,y+h/2),(x+w-z,y+h),(x+z,y+h),(x,y+h/2)])
    if shape == 'Asymmetric':
        return Polygon([(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x+min(h*.3,w*.22),y+h/2)])
    if shape.startswith(('Trapezoid','Parallelogram')):
        a = z if shape in ('Trapezoid','Parallelogram') else 0
        b = z if shape in ('Trapezoid','ParallelogramAlt') else 0
        return Polygon([(x+a,y),(x+w-b,y),(x+w-z+b,y+h),(x+z-a,y+h)])
    return rect(*r)


def central_contact(n, actors, x, y):
    """A central arrow ends at a ring tangent to its lifeline or number badge."""
    for g,kind,cx,cy,start,stop,r,_,_ in n['strokes']:
        if not g or kind != 2 or abs(stop-start-math.tau)>.01 or abs(r-4)>.01:
            continue
        if abs(y-cy)>.05 or abs(abs(cx-x)-r)>.05:
            continue
        opposite = 2*cx-x
        if not any(group==g and k==0 and abs(t-y)<.05 and abs(v-y)<.05
                   and min(abs(l-x),abs(u-x))<.05
                   for group,k,l,t,_,_,u,v,_ in n['strokes']):
            continue
        if any(abs(a-opposite)<.5 for a in actors):
            return True
        if any(abs(t+h/2-y)<.05 and min(abs(l-opposite),abs(l+w-opposite))<.05
               and any(abs(l+w/2-a)<.5 for a in actors)
               for l,t,w,h in n['rects']):
            return True
    return False


def sequence(pic, n):
    ids = [i['id'] for i in n['items'] if i['role']=='node']
    actors = {ids[int(g)]: x+w/2 for x,y,w,h,g in n['boxes'] if 0<=g<len(ids)}
    bars = defaultdict(list)
    for x,y,w,h in n['rects']:
        if w==10 and actors:
            actor = min(actors.values(), key=lambda a:abs(x+5-a))
            bars[actor].append((x,y,x+w,y+h))
    badges = {g-2000:(x+w/2,y+h/2) for x,y,w,h,g in n['boxes'] if g>=3000}
    messages = defaultdict(list)
    rules = []
    for g,k,x,y,c,d,u,v,w in n['strokes']:
        if g and not k and y==v:
            messages[g].append((x,y,u))
        if not g and not k and x==u:
            rules.append(LineString([(x,y),(u,v)]))
    events = {i['group']:i for i in n['items'] if i['role'] in ('edge','note')}
    # A frame heading has no message or note. Check its actual backing and
    # vertical rules, which are absent from the edge groups.
    for x,y,w,h,g in n['boxes']:
        if 1000<=g<3000 and g not in events and y>10:
            label = rect(x+1,y+1,max(0,w-2),h-2)
            if any(label.intersects(line) for line in rules) or not any(
                    r.covers(label) for r in pic.nodes.values()):
                pic.faults['unprotected heading'] += 1
    for g,event in events.items():
        a,b = actors.get(event['id']),actors.get(event['target'])
        if a is None or b is None:
            continue
        if event['role']=='note':
            if a!=b and not any(x<min(a,b) and x+w>max(a,b) and y<cy<y+h
                    for _,top,_,height,key in n['boxes'] if key==g
                    for cy in [top+height/2] for x,y,w,h in n['rects'] if y!=4):
                pic.faults['short note'] += 1
            continue
        if not messages[g]:
            continue
        start,y,_ = messages[g][0]
        _,v,end = messages[g][-1]
        right = a<=b
        for is_start,actor,at,pos,positive in [(True,a,y,start,right),(False,b,v,end,a>=b)]:
            # Nested bars offset to the right. Include the opening and closing row.
            active = [(l,r) for l,t,r,bottom in bars[actor] if t-.1<=at<=bottom+.1]
            if not active:
                continue
            expected = max(r for l,r in active) if positive else min(l for l,r in active)
            if is_start and g in badges:
                pos = badges[g][0]
            if abs(pos-expected)>.5:
                pic.faults['activation endpoint'] += 1


def fitted_type(n, column=720, height=480):
    """Fit the whole drawing into a 3:2 panel. The reader can also scroll."""
    w,h = n['size']
    scale = min(1, column / max(1, w), height / max(1, h))
    return min((font[0] * scale for font in n['fonts']), default=math.inf)


def right_angle(kind, x, y, c, d, u, v):
    if kind == 0:
        return min(abs(u-x),abs(v-y)) < .01
    # A rounded corner is a short quadratic with axis-aligned tangents.
    return (kind == 1 and max(abs(x-u),abs(y-v)) <= 12.01 and
            (abs(x-c)+abs(d-v)<.01 or abs(y-d)+abs(c-u)<.01))


def service_contacts(pic, items):
    owners = {v:k for k,v in pic.names.items()}
    connections = [e for e in items if e['role']=='edge']
    for index,edge in enumerate(connections):
        ends = {owners.get(edge['id']),owners.get(edge['target'])}
        line = MultiLineString(pic.edges.get(index+len(pic.nodes),[]))
        for k,node in pic.nodes.items():
            if k not in ends and line.distance(node) <= .5:
                pic.faults['foreign box contact'] += 1


def native_picture(n, model=None):
    pic = Picture(rect(0,0,*n['size']))
    if fitted_type(n) < 9 - 1e-5:
        pic.faults['type below 9 pt'] += 1
    for i,(r,shape) in enumerate(zip(n['nodes'],n['shapes'])):
        pic.nodes[i] = outline(r,shape.split('.')[-1])
    targets = list(pic.nodes.values()) + [rect(*r) for r in n['groups']]
    pic.groups = dict(zip(n['clusters'], (rect(*r) for r in n['groups'])))
    pic.names = dict(enumerate(i['id'] for i in n['items'] if i['role']=='node'))
    pic.membership(model or {})
    pic.tips = [Point(x,y) for x,y,i in n['heads']]
    for x,y,i in n['heads']:
        if [x,y] not in n['tips'] or targets[int(i)].boundary.distance(Point(x,y)) > .5:
            pic.faults['detached head'] += 1
    if n['kind'] in ('sequenceDiagram','timeline'):
        for i,r in enumerate(n['rects']):
            if i not in n.get('backdrops',[]) and r[2]>10 and r[3]>12 and not (r[1]==4 and n['kind']=='sequenceDiagram'):
                pic.nodes[('box',i)] = rect(*r)
    if n['kind']=='sequenceDiagram':
        sequence(pic,n)
        actors = [x+w/2 for x,y,w,h,key in n['boxes'] if key < 1000]
        for x,y in n['tips']:
            if not any(abs(x-a)<.5 for a in actors) and not any(
                    not g and not k and y==t==v and x in (l,u) and abs(u-l)==22
                    for g,k,l,t,_,_,u,v,_ in n['strokes']) and not any(
                    w==10 and y>=t-.5 and y<=t+h+.5 and min(abs(x-l),abs(x-l-w))<.5
                    for l,t,w,h in n['rects']) and not any(
                    r.boundary.distance(Point(x,y))<=.5 for r in pic.nodes.values()) and not central_contact(n, actors, x, y):
                pic.faults['detached head'] += 1
    for text,(x,y,w,h,key),(size,weight,align,turn) in zip(n['labels'],n['boxes'],n['fonts']):
        label = text_box(text,x+w*align,y+h/2,size,align,weight>=600)
        if turn:
            label = rotate(label,-90)
        owner = int(key)
        if 10000<=key<11500:
            owner = ('multiplicity',int(key))
        if n['kind']=='gantt':
            for r in n['rects']:
                if r[3]==28 and rect(*r).contains(label.centroid) and not rect(*r).buffer(.5).covers(label):
                    pic.faults['overflow'] += 1
                    break
        if n['kind'] in ('sequenceDiagram','timeline'):
            owner = next((i for i,node in pic.nodes.items() if node.contains(label.centroid)),owner)
        if n['kind']=='classDiagram' and key>=10000:
            label = label.union(rect(x,y,w,h)).buffer(1.5)
        pic.labels.append((label,owner))
    for r in n['rects']:
        pic.check_bounds(rect(*r))
    # A small S bend can be one part of a much longer route.
    small = set()
    previous = None
    for group,kind,x,y,c,d,u,v,width in n['strokes']:
        if kind == 2:
            points = [(x+u*math.cos(t),y+u*math.sin(t)) for t in (c+(d-c)*i/64 for i in range(65))]
        elif kind == 1:
            points = [((1-t)**2*x+2*t*(1-t)*c+t*t*u,(1-t)**2*y+2*t*(1-t)*d+t*t*v)
                      for t in (i/16 for i in range(17))]
        else:
            points = [(x,y),(u,v)]
        if kind==1 and group and previous and previous[0]==group and previous[1][-1]==points[0]:
            if kink(previous[1]+points[1:]):
                small.add(int(group)-len(n['clusters']))
            previous = None
        else:
            previous = (group,points) if kind==1 else None
        pic.check_bounds(LineString(points).buffer(width/2))
        if group:
            if n['kind']=='architecture-beta' and not right_angle(kind,x,y,c,d,u,v):
                pic.faults['slanted segment'] += 1
            pic.edge(int(group)-len(n['clusters']),points)
    if n['kind']=='architecture-beta':
        service_contacts(pic,n['items'])
    if pic.tips:
        pic.check_shafts()
    if n['kind'].startswith('C4'):
        for frame in pic.groups.values():
            for parts in pic.edges.values():
                if MultiLineString(parts).intersection(frame.boundary).length > 4:
                    pic.faults['edge along boundary'] += 1
    if n['outside'] and not pic.faults['outside']:
        pic.faults['outside'] += n['outside']
    for group in small:
        if not any(kink(part) for part in pic.edges[group]):
            pic.faults['kink'] += 1
    return pic

def native(n, model=None):
    return native_picture(n, model).inspect()


def pele(svg, model=None):
    from svg_geometry import read
    pic = read(svg)
    pic.membership(model or {})
    return pic.inspect()
