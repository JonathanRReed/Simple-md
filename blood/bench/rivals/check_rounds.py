"""Dry run of both jobs and the final artifact."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from lib import APPS, KINDS
import group
import report
import rounds


def simulate(machine, dialog=None, missing=None, failure=None, unavailable=None, deadline=None, no_keys=None):
    data = dict(commit='abc', machine={'boot': machine}, reader='picture', notes={'small': '123'},
                apps={a: dict(name=a, executable=a, version='1', sha256=a, download_bytes=10, installed_bytes=20) for a in APPS},
                runs=[], left_out={})

    if unavailable:
        data['apps'][unavailable] = dict(name=unavailable, error='download failed')
        rounds.select_apps(data)

    def measure(app, kind, mode, after):
        if app == 'obsidian' and failure:
            raise failure
        if (app, kind) == missing:
            return dict(outcome='no word')
        if app == dialog:
            return dict(outcome='dialog', why='sign-in, licence or question')
        if mode == 'typing':
            if app == no_keys:
                return dict(outcome='posting keys unavailable')
            return dict(outcome='ok', letters=[dict(key_ms=n, step_ms=17) for n in range(1, 61)])
        if mode == 'word':
            return dict(outcome='ok', window_ms=10 + (app != 'ours'), word_ms=20, word_step_ms=4 if app == 'ours' else 7)
        return dict(outcome='ok', memory_mb=25, cpu_ms_in_10s=8, settled=True, load_before=3, memory_readable=True, memory_ms=5100, memory_check_ms=5101)

    rounds.collect(data, APPS, measure, offset=machine, deadline=deadline)
    return data


class Plan(unittest.TestCase):
    def test_positions_and_neighbors(self):
        from collections import Counter
        for size in range(2, len(APPS)+1):
            apps = APPS[:size]
            rows = [rounds.order(apps, i, 1) for i in range(1, 11)]
            for row in rows:
                self.assertCountEqual(row, apps)
            for col in zip(*rows):
                counts = Counter(col)
                values = [counts[a] for a in apps]
                self.assertLessEqual(max(values)-min(values), 1)
            pairs = Counter(pair for row in rows for pair in zip(row, row[1:]))
            values = [pairs[a,b] for a in apps for b in apps if a != b]
            if size == 3:
                # Exhaust the possible multisets. Equal positions force a spread of at least two.
                import itertools
                candidates = itertools.combinations_with_replacement(itertools.permutations(apps), 10)
                spreads = []
                for candidate in candidates:
                    if all(all(3 <= col.count(a) <= 4 for a in apps) for col in zip(*candidate)):
                        freq = Counter(pair for row in candidate for pair in zip(row, row[1:]))
                        counts = [freq[a,b] for a in apps for b in apps if a != b]
                        spreads.append(max(counts)-min(counts))
                self.assertEqual(max(values)-min(values), min(spreads))
            else:
                self.assertLessEqual(max(values)-min(values), 2 if size in (9, 11) else 1)

    def test_only_eligible_views_take_turns(self):
        apps = ['ours', 'macdown', 'ours-source']
        data = dict(runs=[], left_out={a:'away' for a in APPS if a not in apps})
        saved = []
        def measure(*args):
            self.assertTrue(saved)
            return dict(outcome='ok', word_ms=1)
        rounds.collect(data, APPS, measure, 0, checkpoint=lambda: saved.append(data['order']))
        self.assertEqual(saved[0], [[r['round'], r['kind'], r['app']] for r in data['runs'] if r['mode']=='word'])
        self.assertEqual({r[2] for r in saved[0]}, set(apps))

    def test_counted_order_after_warmup(self):
        apps = ['ours','vscode','markedit','macdown','zettlr','obsidian']
        data = dict(runs=[],left_out={})
        saved = []
        def measure(app, kind, mode, after):
            if not data['runs']:
                self.assertEqual({k[0] for k in saved[-1]}, {0})
            if kind == 'small' and app == 'markedit':
                return dict(outcome='no word')
            return dict(outcome='ok', word_ms=10)
        rounds.collect(data, apps, measure, 0, checkpoint=lambda: saved.append(data['order'][:]))
        self.assertEqual(data['positions']['small']['ours'], [2]*5)
        self.assertEqual(len(data['positions']['five']['markedit']), 6)
        self.assertFalse(any(i and k=='small' and a=='markedit' for i,k,a in data['order']))

    def test_order(self):
        data = simulate(1)
        self.assertEqual(len(data['runs']), len(APPS) * 7 * 11)
        for kind in KINDS:
            for mode in ('word', 'memory', 'typing') if kind == 'five' else ('word', 'memory'):
                rows = [r for r in data['runs'] if r['kind'] == kind and r['mode'] == mode]
                order = [[r['app'] for r in rows if r['round'] == i] for i in range(11)]
                for group in order:
                    self.assertCountEqual(group, APPS)
                self.assertEqual(len({g[0] for g in order}), len(APPS))

    def test_typing(self):
        pair = [simulate(1), simulate(2, no_keys='markedit')]
        for r in pair[0]['runs']:
            if r['mode'] == 'typing' and not r['round']:
                r['letters'] = [dict(key_ms=900, step_ms=800)]*60
        result = report.combine(pair)
        stats = pair[0]['summary']['five']['markedit']
        self.assertEqual(stats['key_ms']['value'], 30.5)
        self.assertEqual(stats['key_p95_ms']['value'], 57)
        self.assertEqual(stats['key_step_ms']['value'], 17)
        self.assertNotIn('key_ms', pair[1]['summary']['five']['markedit'])
        self.assertIn('memory_mb', pair[1]['summary']['five']['markedit'])
        self.assertIn('posting keys unavailable', report.table(result))
        self.assertNotIn('key_ms', pair[0]['summary']['small']['ours'])
        self.assertNotIn('key_ms', result['deltas']['five']['markedit'])

    def test_coarse_or_incomplete(self):
        pair = [simulate(1), simulate(2)]
        trials = [r for r in pair[0]['runs'] if r['mode'] == 'typing' and r['app'] == 'ours']
        for row in trials:
            for letter in row['letters'][-4:]:
                letter['step_ms'] = 51
        result = report.combine(pair)
        self.assertNotIn('key_ms', pair[0]['summary']['five']['ours'])
        self.assertIn('pictures too far apart', report.table(result))
        trials[-1]['letters'].pop()
        with self.assertRaises(ValueError):
            report.combine(pair)

    def test_ranges(self):
        a, b = simulate(1), simulate(2)
        def window():
            result = report.combine([a,b])
            rows = [row for row in result['ratios'] if row['metric'] == 'window_ms'
                    and row['kind'] == 'small' and row['app'] == 'release']
            self.assertEqual(len(rows), 1)
            return rows[0]
        self.assertTrue(window()['agree'])
        for r in b['runs']:
            if r['app'] == 'release' and r['mode'] == 'word' and r['round'] == 1:
                r['window_ms'] = 10
        self.assertEqual(window()['ratios'], [1.1, 1.1])
        self.assertFalse(window()['agree'])  # touching ranges
        for r in b['runs']:
            if r['app'] == 'release' and r['mode'] == 'word':
                r['window_ms'] = 9
        self.assertEqual(window()['ratios'], [1.1, 0.9])
        self.assertFalse(window()['agree'])
        for r in a['runs']:
            if r['app'] == 'ours' and r['mode'] == 'word':
                r['window_ms'] = 0
        self.assertEqual(window()['ratios'], [None, 0.9])
        self.assertFalse(window()['agree'])

    def test_dialog(self):
        a, b = simulate(1, 'obsidian'), simulate(2)
        self.assertIn('sign-in', a['left_out']['obsidian'])
        self.assertEqual(len([r for r in a['runs'] if r['app'] == 'obsidian']), 1)
        self.assertNotIn('obsidian', report.combine([a,b])['deltas']['small'])

    def test_download_failed_on_one_mac(self):
        a, b = simulate(1, unavailable='markedit'), simulate(2)
        self.assertFalse(any(r['app'] == 'markedit' for r in a['runs']))
        result = report.combine([a,b])
        self.assertIn('download failed', report.table(result))
        self.assertNotIn('markedit', result['deltas']['small'])
        self.assertIn('vscode', result['deltas']['small'])

    def test_launch_failure(self):
        for error in (subprocess.TimeoutExpired('measure', 130), subprocess.CalledProcessError(-9, 'measure'),
                      json.JSONDecodeError('empty output', '', 0), OSError()):
            a, b = simulate(1, failure=error), simulate(2)
            self.assertIn('obsidian', a['left_out'])
            result = report.combine([a,b])
            self.assertNotIn('obsidian', result['deltas']['small'])
            self.assertIn('vscode', result['deltas']['small'])

    def test_time_limit_keeps_complete_notes(self):
        count = 11 * len(APPS) * 7 - 1
        with patch.object(rounds.time, 'time', side_effect=[1]*count + [2]):
            a = simulate(-12 + 1, deadline=2)  # Our last MDX launch comes last in this rotation.
        self.assertEqual(len(a['runs']), count)
        result = report.combine([a, simulate(2)])
        self.assertEqual(report.table(result).count('time limit'), 1)
        self.assertIn('vscode', result['deltas']['small'])
        self.assertEqual(result['deltas']['mdx'], {})

    def test_heading_count_is_from_the_first_frame(self):
        pair = [simulate(1), simulate(2)]
        for row in pair[0]['runs']:
            if row['mode'] == 'word' and row['app'] == 'macdown':
                row['heading_count'] = 1 if row['round'] else 2
        lines = report.table(report.combine(pair)).splitlines()
        column = lines[0].split('\t').index('Heading copies')
        line = next(line for line in lines if line.startswith('1\tfive\tmacdown\t'))
        self.assertEqual(line.split('\t')[column], '1')

    def test_unsettled(self):
        a, b = simulate(1), simulate(2)
        row = next(r for r in a['runs'] if r['mode']=='memory' and r['round']==1)
        row.update(settled=False, memory_ms=30500, memory_check_ms=30501)
        result = report.combine([a,b])
        stats = a['summary'][row['kind']][row['app']]
        self.assertEqual(stats['memory_mb']['median'],25)
        self.assertEqual(stats['not_settled'],[1])
        self.assertIn('word_ms', a['summary'][row['kind']][row['app']])
        self.assertIn('not settled', report.table(result))
        self.assertTrue(stats['verified_memory'])
        row['memory_check_ms'] = 30499
        report.combine([a,b])
        self.assertFalse(a['summary'][row['kind']][row['app']]['verified_memory'])

    def test_verdict_limits(self):
        def value(x):
            return dict(min=x,max=x,median=x)
        for key, ours, theirs in [('word_ms',200,250), ('memory_mb',80,100), ('installed_bytes',90,100),
                                  ('download_bytes',90,100), ('still_share',.15,.20), ('standstill_ms',250,300),
                                  ('key_ms',40,50), ('key_p95_ms',40,50)]:
            a,b = value(ours), value(theirs)
            self.assertEqual(report.verdict(key,a,b,120),'win')
            self.assertEqual(report.verdict(key,value(ours+.01),b,120),'tie')
            self.assertEqual(report.verdict(key,dict(a,max=theirs),b,120),'tie')
            self.assertEqual(report.verdict(key,b,dict(a,max=theirs),120),'loss')
        for a,b in [(49,98),(300,350)]:
            self.assertEqual(report.verdict('word_ms',value(a),value(b)),'tie')
        self.assertEqual(report.verdict('memory_mb',value(10),value(29)),'tie')
        self.assertEqual(report.verdict('key_ms',value(40),value(50),60),'tie')
        self.assertEqual(report.verdict('word_ms',None,value(50)),'no result')

    def test_bounds_and_views(self):
        pair = [simulate(1),simulate(2)]
        for d in pair: d['kept_profiles'] = True
        def set_time(data, app, kind, early, late):
            for r in data['runs']:
                if r['mode']=='word' and r['app']==app and r['kind']==kind:
                    r.update(earliest_ms=early,latest_ms=late,word_ms=late,first_gap_ms=4,load_before=3)
        for d in pair:
            for kind in ('small','five'):
                for app,early,late in (('ours',100,200),('vscode',300,400),('vscode-source',250,300)):
                    set_time(d,app,kind,early,late)
        def check():
            result = report.combine(pair)
            rows = [r for r in result['verdicts'] if r['app']=='vscode' and r['view']=='ours' and r['metric']=='word_ms']
            row = next(r for r in rows if r['kind']=='small')
            self.assertEqual(row['against'],['vscode-source']*2)
            self.assertEqual(pair[0]['summary']['small']['ours']['first_gap_ms']['max'],4)
            self.assertEqual(pair[0]['summary']['small']['ours']['load_before']['median'],3)
            return row['verdict'], 'vscode' in result['claims']['word_ms']
        self.assertEqual(check(),('win',True))
        set_time(pair[1],'vscode-source','small',249,500)
        self.assertEqual(check(),('tie',False))
        set_time(pair[1],'vscode-source','small',150,500)
        self.assertEqual(check(),('loss',False))
        set_time(pair[1],'vscode-source','small',250,300)
        pair[0]['missing']['five']['vscode-source']='unavailable'
        self.assertEqual(check(),('win',False))

    def test_exact_refresh_limits(self):
        for key,low,high,ms,rate in [('still_share',16,46,1,600),('standstill_ms',4,10,1000,120)]:
            for offset in (-1,0,1):
                with self.subTest(metric=key,offset=offset):
                    a,b = report.spread([low*ms/rate]),report.spread([(high+offset)*ms/rate])
                    self.assertEqual(report.verdict(key,a,b),'tie' if offset<0 else 'win')
                    self.assertEqual(report.verdict(key,b,a),'tie' if offset<0 else 'loss')

    def test_scroll_verdict(self):
        d = dict(summary={'five':{'ours':dict(still_share=report.spread([.02]),empty_share=report.spread([.01]),scroll_distance_lines=report.spread([20])),
                                  'a':dict(still_share=report.spread([.08]),scroll_distance_lines=report.spread([20]))}},scroll=True,calibrated=True)
        def judge():
            return report.judge(d,'ours','a','five','still_share')[0]
        self.assertEqual(judge(),'tie')
        d['summary']['five']['ours']['empty_share'] = report.spread([0])
        for rounds, outcome in ((10,'win'), (7,'win'), (5,'win'), (4,'no result'), (1,'no result')):
            d['rounds'] = rounds
            self.assertEqual(judge(), outcome)
        d['rounds'] = 10
        d['calibrated'] = False
        self.assertEqual(judge(),'no result')

    def test_word_step(self):
        pair = [simulate(1), simulate(2)]
        for r in pair[0]['runs']:
            if r['mode'] == 'word' and r['app'] == 'ours':
                r['word_step_ms'] = 999 if r['round'] == 0 else r['round']
        result = report.combine(pair)
        lines = report.table(result).splitlines()
        column = lines[0].split('\t').index('Word step ms')
        self.assertEqual(lines[1].split('\t')[column], '5.5 [1, 10]')
        self.assertEqual(lines[2].split('\t')[column], '7 [7, 7]')
        self.assertNotIn('word_step_ms', result['deltas']['small']['markedit'])

    def test_reading_method(self):
        pair = [simulate(1), simulate(2)]
        self.assertIn('Vision', report.table(report.combine(pair)))
        for data in pair:
            data['reader'] = 'accessibility'
        self.assertIn('accessibility', report.table(report.combine(pair)))

    def test_missing_note(self):
        a, b = simulate(1, missing=('markedit', 'mdx')), simulate(2)
        data = report.combine([a,b])
        self.assertIn('markedit', data['deltas']['small'])
        self.assertNotIn('markedit', data['deltas']['mdx'])
        self.assertEqual(report.table(data).count('no word'), 1)

    def test_only_matching_directions(self):
        a, b = simulate(1), simulate(2)
        for r in b['runs']:
            if r['mode'] == 'word' and r['app'] == 'markedit':
                r['window_ms'] = 9
        for r in a['runs']:
            if r['mode'] == 'word' and r['round'] == 0:
                r['window_ms'] = 500
        with tempfile.TemporaryDirectory() as folder:
            report.save([a,b], Path(folder))
            data = json.loads(Path(folder, 'results.json').read_text())
            self.assertEqual(data['deltas']['small']['vscode'], {'window_ms': [1,1]})
            self.assertNotIn('markedit', data['deltas']['small'])
            self.assertNotIn('500', Path(folder, 'table.txt').read_text())
            self.assertEqual(len(list(Path(folder).iterdir())), 2)

    def test_no_paired_results(self):
        with tempfile.TemporaryDirectory() as dest:
            self.assertFalse(report.save([simulate(1, 'ours'), simulate(2)], Path(dest)))
            self.assertIn('sign-in', Path(dest, 'table.txt').read_text())
            self.assertTrue(report.save([simulate(1), simulate(2)], Path(dest)))

    def test_incomplete_or_mismatched(self):
        a, b = simulate(1), simulate(2)
        with self.assertRaises(ValueError):
            report.combine([a,a])
        b['reader'] = 'accessibility'
        with self.assertRaises(ValueError):
            report.combine([a,b])
        with tempfile.TemporaryDirectory() as dest:
            self.assertFalse(report.save([a,b], Path(dest)))
            raw = json.loads(Path(dest, 'results.json').read_text())
            self.assertEqual(raw['machines'], [a,b])
            self.assertNotIn('deltas', raw)
        b['reader'] = 'picture'
        b['runs'].pop()
        with self.assertRaises(ValueError):
            report.combine([a,b])


    def test_typing_again(self):
        for bad, typed in ((2, True), (3, False)):
            seen = []
            data = dict(runs=[], left_out={})
            def measure(app, kind, mode, after):
                if mode == 'typing':
                    seen.append(1)
                    if len(seen) <= bad:
                        return dict(outcome='editor lost focus')
                return dict(outcome='ok', word_ms=10)
            rounds.collect(data, ('ours',), measure, 0)
            self.assertEqual(data['no_typing'], {} if typed else {'ours': 'editor lost focus'})
            self.assertEqual(len(data['failed_tries']), 2)
            self.assertEqual(len([r for r in data['runs'] if r['mode'] == 'typing']), 11 if typed else 1)

    def test_groups(self):
        measured = {a for g in group.GROUPS for a in g} | {'ours', 'ours-source'}
        self.assertEqual(set(APPS) - measured, {'zed', 'marktext'})
        for macs in ((1, 2), (3, 4)):
            chosen = [group.choose({a: dict(name=a) for a in APPS}, mac) for mac in macs]
            self.assertEqual(*chosen)
            self.assertNotIn('error', chosen[0]['ours'])
            self.assertEqual('error' in chosen[0]['vscode'], macs == (3, 4))
        kept = group.choose({'vscode': dict(error='download failed')}, 3)
        self.assertEqual(kept['vscode']['error'], 'download failed')


if __name__ == '__main__':
    unittest.main()
