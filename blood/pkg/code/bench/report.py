import collections, json, pathlib, statistics, sys
from pathlib import Path
top = 'javascript typescript jsx tsx python shellscript json yaml html css sql go rust java c cpp csharp php ruby swift'.split()
scores = {}
for path in Path('samples').iterdir():
    name = path.name
    data = path.read_bytes()
    ref = Path(f'build/{name}.ref').read_text()
    ours = Path(f'build/{name}.ours').read_text()
    assert len(data) == len(ref) == len(ours)
    counts = collections.Counter()
    pos = total = diff = 0
    word = ''
    for c in data.decode() + ' ':
        if not c.isspace():
            total += 1
            if ref[pos] != ours[pos]:
                diff += 1
                word += c
                pair = ref[pos]+ours[pos]
            elif word:
                counts[(word,pair)] += 1
                word = ''
        elif word:
            counts[(word,pair)] += 1
            word = ''
        pos += len(c.encode())
    scores[name] = (100*(total-diff)/total,total,diff,counts)
order = sorted(scores,key=lambda k: scores[k][0])
if '--debug' in sys.argv:
    for k in order:
        rate, _, _, counts = scores[k]
        print(k, round(rate,2),' '.join(f'{w}:{p}x{n}' for (w,p),n in counts.most_common(9)))
    exit()
