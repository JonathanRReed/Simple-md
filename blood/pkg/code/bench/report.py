import collections, json, statistics, sys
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

host = Path('build/host').read_text().splitlines()
shiki = json.loads(Path('build/shiki.json').read_text())
times = {}
stress = {}
for line in Path('build/times').read_text().splitlines():
    fields = line.split()
    if fields[0] == 'hostile':
        _, name, char, size, ns = fields
        stress[name, int(char), int(size)] = int(ns)
    else:
        name, *numbers = fields
        times[name] = list(map(int, numbers))
assert set(times) == set(shiki) == set(scores) and len(times) == 73
assert len(stress) == 73 * 12 and len(host) == 4
for name, (size, elapsed, other, p95, worst, tokens) in times.items():
    src = Path('samples', name).read_bytes()
    assert 40 <= len(src.splitlines()) <= 150 and size == len(src)
    assert elapsed and worst and tokens
shared = [k for k, v in times.items() if v[2]]
assert len(shared) == 20

def speed(keys, column):
    size = sum(times[k][0] for k in keys)
    if column == 3:
        return size / sum(times[k][0] / shiki[k] for k in keys)
    return size * 200_000 / sum(times[k][column] for k in keys)

def agreement(keys):
    return 100 * (1 - sum(scores[k][2] for k in keys) / sum(scores[k][1] for k in keys))

med = statistics.median
def fmt(x):
    return f'{x:.2f}'

rates = [speed([k],1) for k in times]
latencies = [v[3] for v in times.values()]
rows = [
    '# Code color measurements',
    '',
    f'{host[0]}. Load averages before the build, after Shiki and after Blood were ' + ', '.join(host[1:]) + '.',
    '',
    'All 1,000,100 inputs passed the range, line and edit checks. The program also checked '
    'the 16-byte state limit and zero allocations on a warmed scan of each sample. '
    'See [the reproduction instructions](README.md#reproduce) for the command and run counts.',
    '',
    f'The priority twenty agreed on {agreement(top):.2f}% of nonwhite characters. '
    f'The lowest of those twenty was {min(scores[k][0] for k in top):.2f}%. '
    f'The median across all 73 was {med(v[0] for v in scores.values()):.2f}%.',
    '',
    f'Median throughput was {med(rates):.1f} MB/s. The median edit p95 was {med(latencies)/1000:.3f} µs '
    f'and the largest p95 was {max(latencies)/1000:.3f} µs. The targets were 150 MB/s and 20 µs.',
    '',
    'Each aggregate divides total bytes by the sum of the per-file median times. '
    'The shared set contains the 20 languages with a specialized Blood syntax lexer. '
    'The first 20 individual rows are the priority set.',
    '',
    '| Sample | Match | Different / counted | Code MB/s | syntax MB/s | Shiki MB/s | Edit p95 µs |',
    '|:--|--:|--:|--:|--:|--:|--:|',
]
for name, keys in [('All', list(times)), ('Shared', shared)]:
    other = fmt(speed(keys,2)) if name == 'Shared' else ''
    rows.append(f'| {name} | {agreement(keys):.2f}% | {sum(scores[k][2] for k in keys)} / {sum(scores[k][1] for k in keys)} | {speed(keys,1):.2f} | {other} | {speed(keys,3):.2f} | |')
for k in top + sorted(set(times)-set(top)):
    rate, total, diff, _ = scores[k]
    other = fmt(speed([k],2)) if k in shared else ''
    rows.append(f'| {k} | {rate:.2f}% | {diff} / {total} | {speed([k],1):.2f} | {other} | {shiki[k]:.2f} | {times[k][3]/1000:.3f} |')

rows += [
    '', '## Repeated opening characters', '',
    'Each cell is the median across languages of three-run per-language medians. '
    'The last column gives the slowest language at one million bytes. '
    'The program checked the token ranges at each length.',
    '',
    '| Byte | 250 kB ms | 500 kB ms | 1 MB ms | Slowest at 1 MB |',
    '|:--|--:|--:|--:|--:|',
]
for b, label in [(34,'Double quote'),(91,'Left bracket'),(47,'Slash'),(96,'Backtick')]:
    vals = [med(stress[k,b,n] for k in times)/1e6 for n in [250000,500000,1000000]]
    largest, slowest = max((stress[k,b,1000000],k) for k in times)
    rows.append(f'| {label} | ' + ' | '.join(f'{v:.3f}' for v in vals) + f' | {slowest}, {largest/1e6:.3f} ms |')
ratios = [stress[k,b,1000000] / stress[k,b,500000] for k in times for b in (34,91,47,96)]
rows += ['', f'Across all {len(ratios)} language and character pairs, doubling the input from '
         f'500 kB to 1 MB took {med(ratios):.2f} times as long at the median and '
         f'{max(ratios):.2f} times as long at most.']
Path('RESULT.md').write_text('\n'.join(rows)+'\n')
print('\n'.join(rows[:14]+rows[-6:]))
