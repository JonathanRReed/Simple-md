"""Dry run of both jobs and the final artifact."""
import json
from pathlib import Path
import tempfile
import unittest

from lib import APPS, KINDS
import report
import rounds


def simulate(machine, dialog=None, missing=None):
    data = dict(commit='abc', machine={'boot': machine}, reader='picture', notes={'small': '123'},
                apps={a: dict(name=a, version='1', sha256=a, download_bytes=10, installed_bytes=20) for a in APPS},
                runs=[], left_out={})

    def measure(app, kind, mode, after):
        if (app, kind) == missing:
            return dict(outcome='no word')
        if app == dialog:
            return dict(outcome='dialog', why='sign-in, licence or question')
        if mode == 'word':
            return dict(outcome='ok', window_ms=10 + (app != 'ours'), word_ms=20)
        return dict(outcome='ok', memory_mb=25, cpu_ms_in_10s=8)

    rounds.collect(data, APPS, measure, offset=machine)
    return data


class Plan(unittest.TestCase):
    def test_order(self):
        data = simulate(1)
        self.assertEqual(len(data['runs']), 4 * 3 * 2 * 11)
        for kind in KINDS:
            for mode in ('word', 'memory'):
                rows = [r for r in data['runs'] if r['kind'] == kind and r['mode'] == mode]
                order = [[r['app'] for r in rows if r['round'] == i] for i in range(11)]
                for group in order:
                    self.assertCountEqual(group, APPS)
                self.assertEqual(len({g[0] for g in order}), 4)

    def test_dialog(self):
        a, b = simulate(1, 'obsidian'), simulate(2)
        self.assertIn('sign-in', a['left_out']['obsidian'])
        self.assertEqual(len([r for r in a['runs'] if r['app'] == 'obsidian']), 1)
        self.assertNotIn('obsidian', report.combine([a,b])['deltas']['small'])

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
        b['reader'] = 'picture'
        b['runs'].pop()
        with self.assertRaises(ValueError):
            report.combine([a,b])


if __name__ == '__main__':
    unittest.main()
