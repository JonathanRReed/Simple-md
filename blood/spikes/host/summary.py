"""Summarize the line protocol from measure.py. Units are milliseconds and MiB."""
from collections import defaultdict
from math import ceil
from statistics import median
import sys

def report(path):
    rows = defaultdict(list)
    for line in open(path):
        kind, *values = line.split()
        if kind == 'run':
            app, *flags = values
            cold = not flags
            flags = [x for x in flags if x not in ('MEM','KEYS','INSPECT')]
        elif kind in ('load','queue','cost','inspect'):
            print(line.strip())
        elif kind == 'mem' and values[0] == 'ready':
            rows[(app,*flags,kind)].append([float(x)/2**20 for x in values[1:]])
        elif kind in ('key','ticks','display','idle','resources','start'):
            if kind == 'start' and not cold:
                continue
            data = list(map(float,values))
            if kind == 'start':
                data.append(data[0]-sum(data[1:]))
            if kind == 'resources':
                data = [x/2**20 for x in data]
            rows[(app,*flags,kind)].append(data)
    for label, data in rows.items():
        if label[-1] == 'key':
            xs = sorted(d for _,d,_ in data)
            assert min(xs)>0
            print(*label,len(xs),sum(d<=1000/120 for d in xs),*(round(x,3) for x in
                (median(xs),xs[ceil(len(xs)*.95)-1],max(xs))))
        else:
            print(*label,len(data),*(round(median(col),3) for col in zip(*data)))
            if label[-1] == 'start':
                xs = sorted(row[0] for row in data)
                print('range p95 <120',min(xs),max(xs),xs[ceil(len(xs)*.95)-1],sum(x<120 for x in xs))

for path in sys.argv[1:]:
    report(path)
