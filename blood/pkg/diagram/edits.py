"""Measure movement of untouched node centers after widening a label or adding a leaf."""
import json, math, random, statistics, subprocess, sys
from pathlib import Path


def draw(probe, add=False):
    rng = random.Random(710)
    files, changed = [], []
    for i in range(200):
        count = rng.randrange(5,17)
        labels = ['Node '+str(k) for k in range(count)]
        edges = [f'N{rng.randrange(k)} --> N{k}' for k in range(1,count)]
        index = rng.randrange(count)
        changed.append(None if add else index)
        for version in range(2):
            path = Path(f'.run/edit-{i}-{version}.mmd')
            nodes = [f'N{k}[{text}]' for k,text in enumerate(labels)]
            direction = ('TD','LR','BT','RL')[i%4]
            path.write_text('\n'.join(['flowchart '+direction,*nodes,*edges]))
            files.append(str(path))
            if add:
                if version==0:
                    labels.append('New node')
                    edges.append(f'N{index} --> N{count}')
            else:
                labels[index]+='x'*rng.randrange(1,6)
    subprocess.run([probe,*files],check=True)
    movements, widths = [], []
    for index,first,last in zip(changed,files[::2],files[1::2]):
        before,after = [json.loads(Path(f+'.new').read_text()) for f in (first,last)]
        assert not before['error'] and not after['error'],first
        if add:
            assert len(after['nodes'])==len(before['nodes'])+1
        else:
            assert after['nodes'][index][2]>before['nodes'][index][2]
        def center(r):
            return r[0]+r[2]/2,r[1]+r[3]/2
        distances = [math.dist(center(a),center(b)) for k,(a,b) in enumerate(zip(before['nodes'],after['nodes'])) if k!=index]
        movements.append(statistics.median(distances))
        widths.append(after['size'][0])
    print(len(movements),'insertions' if add else 'renames','median',statistics.median(movements),'p90',sorted(movements)[179],'max',max(movements),'within 700',sum(w<=700 for w in widths))


if __name__=='__main__':
    draw(sys.argv[1])
    draw(sys.argv[1], add=True)
