"""Compare only paired drawings. A dash means the drawing has no measurable sample."""
# /// script
# requires-python = ">=3.12"
# dependencies = ["shapely>=2", "pillow", "svg.path"]
# ///
import json, math, sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from xml.etree import ElementTree as ET

from shapely import LineString, MultiLineString, Point, union_all
from geometry import native_picture, pairs
from svg_geometry import read


def turns(points):
    # Count turns of one sign together, independent of Bézier sampling density.
    points = list(LineString(points).simplify(.2).coords)
    angles = [math.atan2(y-v, x-u) for (u,v),(x,y) in zip(points,points[1:]) if (u,v)!=(x,y)]
    runs = []
    for prev, angle in zip(angles, angles[1:]):
        delta = math.degrees(math.remainder(angle-prev, math.tau))
        if abs(delta)<.01:
            continue
        if runs and delta*runs[-1]>0:
            runs[-1]+=delta
        else:
            runs.append(delta)
    return sum(abs(a)>2 for a in runs), sum(map(abs,runs))


def symmetry(pic, lines):
    # Compare pairs of equally sized targets on the same rank.
    nodes = list(pic.nodes.values())
    if not nodes or not lines:
        return []
    centers = [n.centroid.coords[0] for n in nodes]
    fan = defaultdict(set)
    for line in lines.values():
        ends = [Point(line.geoms[i].coords[i]) for i in (0,-1)]
        a,b = [min(range(len(nodes)),key=lambda j: nodes[j].distance(pt)) for pt in ends]
        if a!=b and nodes[a].distance(ends[0])<22 and nodes[b].distance(ends[1])<22:
            fan[a].add(b)
    errors = []
    for parent,children in fan.items():
        if len(children)!=2:
            continue
        a,b = children
        if abs(nodes[a].area-nodes[b].area)>.05*nodes[a].area:
            continue
        for axis in (0,1):
            if abs(centers[a][1-axis]-centers[b][1-axis])<1:
                errors.append(abs((centers[a][axis]+centers[b][axis])/2-centers[parent][axis]))
    return errors


def metrics(pic):
    x,y,r,b = pic.bounds.bounds
    w,h = r-x-1,b-y-1
    lines = {k:MultiLineString(parts) for k,parts in pic.edges.items()}
    bends,angles,stretch = [],[],[]
    for line in lines.values():
        parts = list(line.geoms)
        samples = [turns(p.coords) for p in parts]
        bends.append(sum(t[0] for t in samples))
        angles.append(sum(t[1] for t in samples))
        chord = math.dist(parts[0].coords[0],parts[-1].coords[-1])
        gaps = sum(math.dist(a.coords[-1],b.coords[0]) for a,b in zip(parts,parts[1:]))
        if chord>.5:
            stretch.append((line.length+gaps)/chord)
    ink = union_all([*pic.nodes.values(),*(label for label,key in pic.labels)])
    gaps = [label.distance(lines[key]) for label,key in pic.labels if key in lines and key not in pic.nodes]
    avg = lambda data: mean(data) if data else None
    return (avg(bends),avg(angles),avg(stretch),avg([int(n==0) for n in bends]),
            sum(a.crosses(b) for a,b in pairs(list(lines.values()))) if lines else None,
            w*h/1000,w/h,1-ink.area/(w*h),avg(gaps),avg(symmetry(pic,lines)))


def compare(split):
    results = defaultdict(list)
    for path,(_,_,kind) in json.loads(Path('.run/'+split+'.json').read_text()).items():
        native = json.loads(Path(path+'.new').read_text())
        pele = json.loads(Path(path+'.old').read_text())
        if native['error'] or 'error' in pele:
            continue
        pair = [metrics(native_picture(native)),metrics(read(ET.parse(path+'.old.svg').getroot()))]
        results[kind].append(pair)
    print('Type | Pairs | Bends | Degrees | Stretch | Straight | Crossings | Area kpt² | W/H | Empty | Gap | Offset')
    print('---|'*11+'---')
    for kind,rows in sorted(results.items()):
        cells = []
        for col in range(10):
            values = [[side[col] for side in row] for row in rows if all(side[col]!=None for side in row)]
            cells.append('/'.join(f'{median(v):.2f}' for v in zip(*values)) or '-')
        print(kind,len(rows),*cells,sep=' | ')


if __name__=='__main__':
    compare(sys.argv[1])
