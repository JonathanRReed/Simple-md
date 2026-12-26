"""Account for source words without treating grammar, IDs or metadata as labels."""
from collections import Counter, defaultdict
import html, json, re, sys
from pathlib import Path
from xml.etree import ElementTree as ET


def words(text):
    return Counter(re.findall(r'\w+', html.unescape(text).casefold()))


def check(split):
    totals = defaultdict(Counter)
    for path,(_,_,family) in json.loads(Path('.run/'+split+'.json').read_text()).items():
        total = totals[family]
        total['cases'] += 1
        native = json.loads(Path(path+'.new').read_text())
        if native['error']:
            continue
        original = words(Path(path).read_text())
        drawn = words(' '.join(native['labels']))
        absent = original-drawn
        total['drawn']+=1
        total['literal']+=not absent
        total['source']+=sum(original.values())
        total['absent']+=sum(absent.values())
        if 'error' in json.loads(Path(path+'.old').read_text()):
            continue
        svg = ET.parse(path+'.old.svg').getroot()
        visible = words(' '.join(''.join(t.itertext()) for t in svg.iter()
                                 if t.tag.endswith('}text') and t.get('fill')!='none'))
        # Restrict the second check to source words the reference actually shows.
        missing = absent & (visible-drawn)
        total['paired']+=1
        total['missing']+=sum(missing.values())
        total['covered']+=not missing
        total['flagged']+=bool(missing)
        if missing and split not in ('round','third','sample'):
            print(path,dict(missing))
    for kind,stats in sorted(totals.items()):
        print(split,kind,dict(stats))


if __name__=='__main__':
    for split in sys.argv[1:]:
        check(split)
