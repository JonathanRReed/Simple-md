"""Read geometry from Pele's static SVG. Never load referenced resources."""
import re

from shapely import LineString, Point, Polygon
from shapely.affinity import rotate, scale, translate
from svg.path import parse_path, Move, Line, Close
from geometry import Picture, rect, text_box


def numbers(value):
    return list(map(float,re.findall(r'-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?',value)))


def paths(data):
    points = []
    for segment in parse_path(data):
        if isinstance(segment,Move):
            if points:
                yield points
            points = [(segment.end.real,segment.end.imag)]
        else:
            count = 1 if isinstance(segment,(Line,Close)) else 24
            for i in range(count):
                p = segment.point((i+1)/count)
                points.append((p.real,p.imag))
    if points:
        yield points


def shape(el, tag):
    def value(key):
        return float(el.get(key,0))
    if tag=='rect':
        x,y,w,h = map(value,('x','y','width','height'))
        r = min(w/2,h/2,value('rx'))
        if r:
            return rect(x+r,y+r,w-2*r,h-2*r).buffer(r)
        return rect(x,y,w,h)
    if tag in ('circle','ellipse'):
        return scale(Point(value('cx'),value('cy')).buffer(1),
                     value('rx') or value('r'),value('ry') or value('r'))
    if tag=='polygon':
        coords = numbers(el.get('points'))
        return Polygon(zip(coords[::2],coords[1::2]))


def read(svg):
    pic = Picture(rect(*numbers(svg.get('viewBox'))))
    tips = []
    targets = []
    def visit(el, transforms=(), owner=None, size=16, align='start', bold=False):
        tag = el.tag.split('}')[-1]
        if tag in ('defs','title','desc','style'):
            return
        attrs = el.attrib
        classes = set(el.get('class','').split())
        ident = el.get('data-id',str(id(el)))
        if 'transform' in attrs:
            transforms = transforms+tuple(re.findall(r'(\w+)\(([^)]*)\)',attrs['transform']))
        def place(item):
            for op,value in reversed(transforms):
                args = numbers(value)
                if op=='translate':
                    item = translate(item,*args)
                elif op=='rotate':
                    item = rotate(item,args[0],args[1:] or (0,0))
                else:
                    raise ValueError(op)
            return item
        if classes & {'pele-node','pele-note','pele-commit'}:
            owner = ('node',id(el))
            pic.names[owner] = ident
        if 'pele-task' in classes:
            owner = ('task',id(el))
        if classes & {'pele-cluster','pele-activation'}:
            owner = ('target',id(el),ident if 'pele-cluster' in classes else None)
        if classes & {'pele-commit-label','pele-tag','pele-actor-figure'}:
            owner = ('caption',id(el))
        if classes & {'pele-edge','pele-edge-label'}:
            owner = ('edge',ident)
        if 'font-size' in attrs:
            size = float(attrs['font-size'])
        align = el.get('text-anchor',align)
        bold = el.get('font-weight','bold' if bold else '') in ('bold','600','700','var(--_tw)','var(--_hw)')
        if tag == 'text':
            if el.get('fill')=='none':
                return
            lines = [child for child in el if 'y' in child.attrib] or [el]
            for line in lines:
                text = ''.join(line.itertext())
                if not text.strip():
                    continue
                x = float(line.get('x',el.get('x',0)))
                y = float(line.get('y',el.get('y',0)))
                label = text_box(text,x,y-.35*size,size,{'middle':.5,'end':1}.get(align,0),bold)
                placed = place(label)
                frame = pic.frames.get(owner)
                outside_bar = frame is not None and owner[0]=='task' and not frame.contains(placed.centroid)
                pic.labels.append((placed,None if outside_bar else owner))
            return
        geom = shape(el,tag)
        if tag=='path':
            for pts in paths(el.get('d','')):
                if len(pts)<2:
                    continue
                line = place(LineString(pts))
                pic.check_bounds(line)
                if 'pele-marker' in classes:
                    if owner and owner[0]=='edge' and len(pts)==4 and pts[0]==pts[-1]:
                        tips.append(Point(line.coords[0]))
                elif owner and owner[0]=='edge':
                    pic.edge(owner,list(line.coords))
                elif 'pele-lifeline' in classes:
                    targets.append(line)
                elif len(pts)>3 and pts[0]==pts[-1]:
                    geom = Polygon(pts).buffer(0)
        if geom is not None:
            geom = place(geom)
            pic.check_bounds(geom)
            if owner and owner[0]=='target' and owner[2] and tag=='rect':
                pic.groups.setdefault(owner[2],geom)
            if owner and owner[0] in ('caption','task') and tag=='rect':
                pic.frames.setdefault(owner,geom)
            if owner and owner[0]=='node' and owner not in pic.nodes:
                pic.nodes[owner] = geom
            if owner and owner[0]=='target':
                targets.append(geom.boundary)
        for child in el:
            # Actor icons have a caption below the figure.
            caption = 'pele-actor' in classes and 'pele-actor-participant' not in classes and child.tag.endswith('}text')
            visit(child,transforms,None if caption else owner,size,align,bold)
    visit(svg)
    targets.extend(node.boundary for node in pic.nodes.values())
    pic.tips = tips
    for tip in tips:
        if not any(t.distance(tip)<=.6 for t in targets):
            pic.faults['detached head'] += 1
    return pic
