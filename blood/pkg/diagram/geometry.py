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

    def inspect(self):
        nodes = list(self.nodes.values())
        for shape in nodes:
            self.check_bounds(shape)
        for a,b in pairs(nodes):
            if a.intersection(b).area > .5:
                self.faults['node overlap'] += 1
        labels = [shape for shape,owner in self.labels]
        for a,b in pairs(labels):
            if a.intersection(b).area > 1:
                self.faults['label overlap'] += 1
        for shape,owner in self.labels:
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
                elif key != self.labels[j-len(nodes)][1]:
                    self.faults['edge through text'] += 1
        for a,b in pairs(lines):
            if a.intersection(b).length > 4:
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


def native(n):
    pic = Picture(rect(0,0,*n['size']))
    for i,(r,shape) in enumerate(zip(n['nodes'],n['shapes'])):
        pic.nodes[i] = outline(r,shape.split('.')[-1])
    targets = list(pic.nodes.values()) + [rect(*r) for r in n['groups']]
    for x,y,i in n['heads']:
        if [x,y] not in n['tips'] or targets[int(i)].boundary.distance(Point(x,y)) > .5:
            pic.faults['detached head'] += 1
    if n['kind'] in ('sequenceDiagram','timeline'):
        for i,r in enumerate(n['rects']):
            if r[2]>10 and r[3]>12 and not (r[1]==4 and n['kind']=='sequenceDiagram'):
                pic.nodes[('box',i)] = rect(*r)
    if n['kind']=='sequenceDiagram':
        actors = [x+w/2 for x,y,w,h,key in n['boxes'] if key < 1000]
        for x,y in n['tips']:
            if not any(abs(x-a)<.5 for a in actors) and not any(
                    r.boundary.distance(Point(x,y))<=.5 for r in pic.nodes.values()):
                pic.faults['detached head'] += 1
    for text,(x,y,w,h,key),(size,weight,align,turn) in zip(n['labels'],n['boxes'],n['fonts']):
        label = text_box(text,x+w*align,y+h/2,size,align,weight>=600)
        if turn:
            label = rotate(label,-90)
        owner = int(key)
        if 10000<=key<11500:
            owner = len(n['nodes'])+int(key)-10000
        if n['kind']=='gantt':
            for r in n['rects']:
                if r[3]==28 and rect(*r).contains(label.centroid) and not rect(*r).buffer(.5).covers(label):
                    pic.faults['overflow'] += 1
                    break
        if n['kind'] in ('sequenceDiagram','timeline'):
            owner = next((i for i,node in pic.nodes.items() if node.contains(label.centroid)),owner)
        pic.labels.append((label,owner))
    for r in n['rects']:
        pic.check_bounds(rect(*r))
    for group,kind,x,y,c,d,u,v,width in n['strokes']:
        if kind == 2:
            points = [(x+u*math.cos(t),y+u*math.sin(t)) for t in (c+(d-c)*i/64 for i in range(65))]
        elif kind == 1:
            points = [((1-t)**2*x+2*t*(1-t)*c+t*t*u,(1-t)**2*y+2*t*(1-t)*d+t*t*v)
                      for t in (i/16 for i in range(17))]
        else:
            points = [(x,y),(u,v)]
        pic.check_bounds(LineString(points).buffer(width/2))
        if group:
            pic.edge(int(group)-len(n['clusters']),points)
    if n['outside'] and not pic.faults['outside']:
        pic.faults['outside'] += n['outside']
    return pic.inspect()


def pele(svg):
    from svg_geometry import read
    return read(svg).inspect()
