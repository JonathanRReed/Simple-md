"""Map reviewed Blood evidence to old checks. Never infer coverage from matching words."""
from collections import Counter
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
path = root/'FEATURES.md'
proofs = {}

def map_checks(state, source, ids):
    assert (root/source).is_file(), source
    for key in ids.split():
        assert key not in proofs, key
        proofs[key] = state, f'`blood/{source}`'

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
partly('app/proof/settings.py','CFG-01 CFG-03 CFG-17 CFG-46 CFG-47 CFG-135 CFG-138 CFG-147 CFG-148')
partly('app/proof/typography','CFG-115')
partly('app/proof/themes.py','CFG-108')
works('app/proof/links','LINK-02 LINK-03 LINK-04')
works('app/links_tests.blood','LINK-07')
partly('app/links_tests.blood','LINK-05 LINK-08 LINK-16')
partly('app/proof/links','LINK-14 LINK-15 LINK-19')
works('app/proof/mdx','MDX-09 MDX-10 MDX-14')
works('app/proof/mdx_output.py','MDX-02 MDX-03 MDX-04 MDX-05')
partly('app/proof/mdx_output.py','MDX-24 MDX-29 MDX-51')
partly('app/proof/mdx','MDX-08')
partly('pkg/markdown/mdx_tests.blood','MDX-22 MDX-23 MDX-26 MDX-38 MDX-42 MDX-44 MDX-45 MDX-46 MDX-48')
works('pkg/markdown/mdx_compare','MDX-11')
partly('pkg/markdown/mdx_compare','MDX-25 MDX-34 MDX-35 MDX-36 MDX-37 MDX-40 MDX-41')
works('pkg/page/change_tests.blood','WATCH-02')
works('app/proof/review','LOCK-02')
partly('app/proof/review','LOCK-03 LOCK-04')
partly('app/proof/picker','A11Y-01 A11Y-03 A11Y-15')
partly('app/proof/patterns','FIND-12 FIND-14')
partly('app/proof/hostile.py','READ-71 READ-72')
works('pkg/page/summary_tests.blood','READ-49')
partly('pkg/page/summary_tests.blood','READ-45')
partly('pkg/diagram/diagram_tests.blood','READ-107')
partly('pkg/markdown/extras_tests.blood','GH-13 GH-16 GH-17 GH-18 GH-21 CFG-84 CFG-85')
works('pkg/markdown/extras_tests.blood','GH-02')
partly('pkg/markdown/ranges_tests.blood','GH-15 GH-20')
partly('pkg/page/source_tests.blood','LIVE-01 LIVE-13 LIVE-23')
partly('pkg/session/commands_tests.blood','FMT-01 FMT-86 SRC-33 SRC-34 SRC-40')
works('pkg/session/commands_tests.blood','SPELL-02 SPELL-04 SPELL-05')
partly('pkg/session/commands_tests.blood','SPELL-13 SPELL-17 SPELL-18')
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

works('app/config_tests.blood','OUT-14 CFG-86')
works('app/proof/export_details.py','OUT-02 OUT-05 OUT-24 OUT-27 OUT-28')
partly('app/proof/export_details.py','OUT-35')
for key in 'OUT-35'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Counts aliases once. Repeated occurrences still encode separately.'
works('app/proof/cli_export.py','OUT-25')
works('app/proof/finished_file.py','READ-64 OUT-52 OUT-19 OUT-21')
partly('app/proof/finished_file.py','OUT-15 OUT-16 OUT-17 OUT-20 OUT-22 OUT-53')
for key in 'OUT-15 OUT-16 OUT-17 OUT-20 OUT-22 OUT-53'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Each modal export prepares a fresh file. The private pasteboard test stops before a Finder drop.'
partly('app/proof/finished_file.py','OUT-48')
for key in 'OUT-48'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Checks both error buttons. The test cancels without a live retry.'
partly('app/proof/finished_file.py','OUT-57')
for key in 'OUT-57'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Checks the suggested name and source folder. Finder and the live save panel remain untested.'
works('app/proof/picture_choices.py','READ-09 READ-10 READ-121 OUT-50')
works('pkg/page/pictures_tests.blood','SEC-64')
partly('app/proof/picture_choices.py','OUT-03 OUT-34')
for key in 'OUT-03 OUT-34'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Embeds the chosen local raster. The exported page has no live source list.'
partly('app/proof/picture_choices.py','SEC-15 SEC-16 SEC-42')
for key in 'SEC-15 SEC-16 SEC-42'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Checks picture containment in the document folder. Project roots and link navigation need separate checks.'
works('app/config_tests.blood','CFG-94 CFG-136 CFG-149 CFG-150')
works('app/proof/watch_profile.py','CFG-14 CFG-68 CFG-83')
works('app/proof/settings.py','CFG-67')
partly('app/proof/profile_files.py','CFG-107')
for key in 'CFG-107'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Rejects a config of one million bytes. No legacy migration.'
partly('app/proof/watch_profile.py','CFG-69')
for key in 'CFG-69'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Tests a live atomic replacement. No forced edit during watch setup.'
partly('app/proof/themes.py','CFG-20')
for key in 'CFG-20'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Checks both extremes of the system selection tint. The reader focus color still comes from the theme.'
partly('app/proof/themes.py','CFG-111')
for key in 'CFG-111'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' All eight palettes pass on page, code, table, button, selection, alert and search fills. Native control states remain unchecked.'
works('app/proof/image_budget.py','OUT-06')
works('app/proof/launch_limits.py','CLI-144 SEC-54')
partly('app/proof/launch_limits.py','CLI-36')
for key in 'CLI-36'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Rejects the pair. Neither option runs alone.'
partly('app/proof/launch_limits.py','CLI-79')
for key in 'CLI-79'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Checks the 4096-byte CLI limit. There is no scheme handler.'
partly('app/proof/launch_limits.py','CLI-145')
for key in 'CLI-145'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Tries all inputs and returns the first error. No waiters yet.'
works('app/proof/welcome.py','APP-29 APP-75')
works('pkg/page/table_tests.blood','A11Y-09 A11Y-14')
works('app/proof/table_keys.py','A11Y-10')
works('app/proof/settings_keys.py','CFG-23 CFG-120 CFG-121 CFG-151')
partly('app/proof/settings_keys.py','CFG-132')
for key in 'CFG-132'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Arrow keys, Home and End cycle the sections. A long error can scroll away.'
partly('app/proof/settings_keys.py','CFG-133')
for key in 'CFG-133'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Checks size, width and line height steps. Width and size round to integers. Depth has no stepper.'
partly('app/proof/settings_keys.py','CFG-137')
for key in 'CFG-137'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Invokes both config actions on a private board. No external launch or registration.'
partly('app/proof/settings_keys.py','CFG-119')
for key in 'CFG-119'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Escape returns from the native Settings window. No outside click test.'
works('app/proof/profile_read.py','APP-14')
works('app/proof/window_state.py','SEC-40')
partly('app/proof/window_state.py','APP-66')
for key in 'APP-66'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Restores valid dimensions. Starts at 900 by 820. Off-screen placement needs a native check.'
partly('app/proof/window_state.py','CFG-134')
for key in 'CFG-134'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Checks saved zoom, geometry and section isolation. No default-app dismissal.'
partly('app/proof/clear_history.py','APP-16')
for key in 'APP-16'.split():
    proofs[key] = proofs[key][0], proofs[key][1] + ' Clears visible and persisted recent files. Open Quickly needs a separate check.'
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
    plan = plan.split('<br>Blood: ')[0]
    if description.startswith('later: other platform'):
        state,why = 'does not apply','Other platform'
    elif key in proofs:
        state,why = proofs[key]
    elif key.startswith('VIM-'):
        state,why = 'missing','No Vim command interpreter'
    else:
        state,why = 'missing','No mapped proof'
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
