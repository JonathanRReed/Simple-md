"""Map reviewed Blood evidence to old checks. Never infer coverage from matching words."""
from collections import Counter
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
path = root/'FEATURES.md'
proofs = {}

def map_checks(state, source, ids, note=''):
    assert (root/source).is_file(), source
    for key in ids.split():
        assert key not in proofs, key
        proofs[key] = state, f'`blood/{source}`' + (' '+note if note else '')

for book in ['READER','EDITOR']:
    doc = f'pkg/page/{book}.md'
    for key,state in re.findall(r'^\| ([A-Z0-9]+-\d+) \| (works|partly|missing) \|', (root/doc).read_text(),re.M):
        map_checks(state,doc,key)

def works(source, ids):
    map_checks('works',source,ids)

def partly(source, ids):
    map_checks('partly',source,ids)

works('app/config_tests.blood','CFG-04 CFG-05 CFG-06 CFG-07 CFG-08 CFG-09 CFG-11 CFG-12 CFG-25 CFG-26 CFG-27 CFG-40 CFG-41 CFG-64 CFG-72')
works('app/proof/settings.py','CFG-10 CFG-15 CFG-21 CFG-22 CFG-28 CFG-30 CFG-58 CFG-63')
partly('app/proof/settings.py','CFG-01 CFG-03 CFG-17 CFG-46 CFG-47 CFG-67 CFG-83 CFG-120 CFG-121 CFG-134 CFG-135 CFG-138 CFG-147 CFG-148')
partly('app/proof/typography','CFG-115')
partly('app/proof/themes.py','CFG-108 CFG-111')
works('app/proof/links','LINK-02 LINK-03 LINK-04')
works('app/links_tests.blood','LINK-07')
partly('app/links_tests.blood','LINK-05 LINK-08 LINK-16')
partly('app/proof/links','LINK-14 LINK-15 LINK-19')
works('app/proof/mdx','MDX-09 MDX-10 MDX-14')
works('app/proof/mdx_output.py','MDX-02 MDX-03 MDX-04 MDX-05')
partly('app/proof/mdx_output.py','MDX-24 MDX-29 MDX-51')
partly('app/proof/mdx','MDX-08')
partly('pkg/markdown/mdx_tests.blood','MDX-23 MDX-26 MDX-42')
works('pkg/markdown/mdx_compare','MDX-11')
partly('pkg/markdown/mdx_compare','MDX-34 MDX-40')
works('pkg/page/change_tests.blood','WATCH-02')
works('app/proof/review','LOCK-02')
partly('app/proof/review','LOCK-03 LOCK-04')
partly('app/proof/picker','A11Y-01 A11Y-03 A11Y-15')
partly('app/proof/patterns','FIND-12 FIND-14')
partly('app/proof/hostile.py','READ-71 READ-72')
works('pkg/page/summary_tests.blood','READ-49')
partly('pkg/page/summary_tests.blood','READ-45')
partly('pkg/diagram/diagram_tests.blood','READ-107')
partly('pkg/markdown/extras_tests.blood','GH-18 GH-21 CFG-84 CFG-85')
works('pkg/markdown/extras_tests.blood','GH-02')
partly('pkg/session/commands_tests.blood','FMT-01 SRC-33 SRC-34 SRC-40')
works('pkg/session/commands_tests.blood','SPELL-02 SPELL-04 SPELL-05')
partly('app/proof/editor','SRC-53')
partly('pkg/store/open_tests.blood','SAVE-04')
partly('pkg/store/save_tests.blood','SAVE-01 SAVE-29 SAVE-63 SAVE-95 SAVE-115 SAVE-122 SAVE-191')
works('pkg/store/save_tests.blood','SAVE-114')
works('pkg/store/merge_tests.blood','SAVE-207 SAVE-208 SAVE-209 SAVE-210 SAVE-211 SAVE-212')
partly('pkg/store/merge_tests.blood','SAVE-213')
partly('pkg/store/model_tests.blood','SAVE-21 SAVE-22 SAVE-23 SAVE-24 SAVE-55 SAVE-109 SAVE-188')
partly('pkg/session/session_tests.blood','SAVE-16 SAVE-42 SAVE-60 SAVE-66 SAVE-117')
partly('app/proof/actions','SAVE-76')
partly('app/proof/writer.py','SAVE-119')
works('pkg/page/NUMBERS.md','PERF-04 PERF-07')
partly('pkg/page/NUMBERS.md','PERF-01 PERF-02 PERF-03 PERF-08')

works('app/proof/writing_parity.py','FMT-02 FMT-03 FMT-04 FMT-05 FMT-06 FMT-08 FMT-09 FMT-11 FMT-12 FMT-13 FMT-16 FMT-17 FMT-20 FMT-21 FMT-22 FMT-23 FMT-24 FMT-25 FMT-26 FMT-27 FMT-28 FMT-29 FMT-31 FMT-32 FMT-34 FMT-35 FMT-36 FMT-37 FMT-38 FMT-39 FMT-40 FMT-41 FMT-42 FMT-43 FMT-44 FMT-45 FMT-48 FMT-49 FMT-50 FMT-52 FMT-53 FMT-54 FMT-56 FMT-59 FMT-62 FMT-63 FMT-64 FMT-65 FMT-66 FMT-67 FMT-68 FMT-69 FMT-70 FMT-71 FMT-72 FMT-73 FMT-74 FMT-75 FMT-76 FMT-78 FMT-86 FMT-90 FMT-91 FMT-92 FMT-93 FMT-94 FMT-95 FMT-96 FMT-97 FMT-100 FMT-101 FMT-102 FMT-104 FMT-105 FMT-106 FMT-114 FMT-115 FMT-117 FMT-119 FMT-120')
partly('app/proof/writing_parity.py','FMT-55 FMT-58 FMT-77 FMT-82 FMT-84 FMT-85 FMT-88 FMT-89 FMT-113 FMT-116')

works('app/proof/clipboard_parity.py','CLIP-02 CLIP-06 CLIP-07 CLIP-08 CLIP-11 CLIP-21 CLIP-24 CLIP-42 CLIP-46')
works('app/copying_tests.blood','CLIP-04 CLIP-05 CLIP-26 CLIP-28 CLIP-31 CLIP-32 CLIP-33 CLIP-34 CLIP-35 CLIP-36')
map_checks('partly','app/copying_tests.blood','CLIP-27','Plain cells pass. Inline code needs a rendering check.')
map_checks('partly','app/proof/clipboard_parity.py','CLIP-44 CLIP-45','Parentheses and unmatched brackets pass. Entity spellings remain open.')

works('app/spelling_tests.blood','SPELL-03 SPELL-06 SPELL-08 SPELL-09 SPELL-15 SPELL-18')
map_checks('partly','app/spelling_tests.blood','SPELL-07','A moved caret rejects the reply. A delayed AppKit reply still needs a window check.')
partly('app/spelling_tests.blood','SPELL-13 SPELL-17')

works('app/proof/github_writing.py','GH-14 GH-15 GH-16 GH-17 GH-19 GH-22 GH-24 GH-25 GH-27 GH-28 GH-29')
map_checks('partly','app/proof/github_writing.py','GH-13','External addresses pass. Export drops local hrefs.')
map_checks('partly','app/proof/github_writing.py','GH-20','Footnote order and repeated backlinks pass. Local links need a separate check.')
map_checks('partly','app/proof/github_writing.py','GH-23','Paired emphasis stays in TeX. Crossing emphasis still fails.')
works('pkg/page/chart_tests.blood','GH-31')
map_checks('works','pkg/page/select_tests.blood','GH-30','Native pages keep document-specific note offsets separate from heading fragments.')

works('app/mdx_ranges_tests.blood','MDX-22 MDX-25 MDX-31 MDX-35 MDX-36 MDX-37 MDX-38 MDX-39 MDX-41 MDX-43 MDX-44 MDX-45 MDX-46 MDX-48')
works('app/proof/mdx_writing.py','MDX-18 MDX-19 MDX-28 MDX-30 MDX-32 MDX-52 MDX-53')
map_checks('partly','app/proof/mdx_writing.py','MDX-33','The formula and expression survive. The following component position needs a rendering check.')
works('pkg/page/live_tests.blood','MDX-20')
works('app/spelling_tests.blood','MDX-50')
map_checks('partly','app/mdx_ranges_tests.blood','MDX-54','Invalid MDX blocks Live checkbox clicks. Earlier valid tasks still accept the source command.')

works('pkg/page/source_tests.blood','LIVE-01')
works('pkg/page/grid_tests.blood','LIVE-10 LIVE-19')
works('pkg/page/live_tests.blood','LIVE-24 LIVE-29 LIVE-30 LIVE-31 LIVE-33 LIVE-36')
works('app/live_tests.blood','LIVE-13 LIVE-15 LIVE-23')
map_checks('partly','app/live_tests.blood','LIVE-14','Fresh layout matches after letter edits. Rescan cost is unmeasured.')
map_checks('works','app/live_tests.blood','LIVE-02 LIVE-11','Live keeps rendering visible blocks above the old cutoff. The first and last rows reveal source through 500,000 UTF-16 units.')

counts = Counter()
missing = Counter()
unmapped = []
seen = set()
lines = path.read_text().splitlines()
for i,line in enumerate(lines):
    if not re.match(r'^\| [A-Z0-9]+-\d+ \|',line):
        continue
    key,description,old,plan,state = (s.strip() for s in line.strip('|').split('|'))
    if state=='not applicable: old internals':
        continue
    seen.add(key)
    plan,_,prior = plan.partition('<br>Blood: ')
    if description.startswith('later: other platform'):
        state,why = 'does not apply','Other platform'
    elif key in proofs:
        state,why = proofs[key]
    elif key.startswith('VIM-'):
        state,why = 'missing','No Vim command interpreter'
    else:
        # Retain explicit reasons for open rows without promoting them to evidence.
        reason = prior if state=='missing' and prior and '`' not in prior else 'No mapped proof'
        state,why = 'missing',reason
        unmapped.append(key)
        missing[key.split('-')[0]] += 1
    counts[state] += 1
    lines[i] = f'| {key} | {description} | {old} | {plan}<br>Blood: {why} | {state} |'
assert not proofs.keys()-seen, proofs.keys()-seen
assert len(seen)==1813
result = '\n'.join(lines)+'\n'
if '--baseline-ids' in sys.argv:
    print(*unmapped, sep='\n')
    sys.exit(0)
if '--write' in sys.argv:
    path.write_text(result)
elif result!=path.read_text():
    sys.exit('Coverage changed. Review and run tools/coverage.py --write.')
print(dict(counts), 'unmapped',sum(missing.values()))
