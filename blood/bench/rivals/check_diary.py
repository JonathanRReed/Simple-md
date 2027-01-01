"""No real profiles, apps, windows or registration commands."""
import json
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import diary
import homes
import lib
import local
import report
import rounds


def sample(app, kind, mode, after):
    if mode == 'word':
        return dict(outcome='ok', word_ms=35, window_ms=20, word_step_ms=4)
    assert mode == 'memory' and after == 35 and kind == 'diary'
    return dict(outcome='ok', memory_mb=12, cpu_ms_in_10s=8)


def measurements():
    return dict(part='diary', apps={a: dict(name=a, version='1') for a in ('compare', 'ours')},
                runs=[], left_out={}, missing={'diary': {}}, skipped={'typing': {}, 'scroll': {}},
                scroll=False, seed=123, rounds=10, notes={'diary': 'a'*64}, complete_through=-1)


class Diary(unittest.TestCase):
    def test_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'diary.md'
            path.write_bytes(b'# Today\n')
            with self.assertRaisesRegex(ValueError, '5,000,000'):
                diary.read(path)
            path.write_bytes(b'# Today\n'.ljust(5_000_000, b' '))
            text, digest = diary.read(path)
            self.assertEqual(text.encode(), path.read_bytes())
            path.write_bytes(b'# Today\n'.ljust(5_000_000, b'!'))
            with self.assertRaises(ValueError):
                diary.read(path, digest)

    def test_interrupted(self):
        data = measurements()
        def stop(*args):
            if len(data['runs']) == 17:
                raise local.Pause()
            return sample(*args)
        with self.assertRaises(local.Pause):
            local.collect(data, stop, lambda: None)
        self.assertEqual(data['complete_through'], 3)
        resumed = json.loads(json.dumps(data))
        local.collect(resumed, sample, lambda: None)
        whole = measurements()
        local.collect(whole, sample, lambda: None)
        self.assertEqual(resumed, whole)
        self.assertEqual(len(resumed['runs']), 44)
        self.assertEqual({r['app'] for r in resumed['runs'][::4]}, {'compare', 'ours'})
        for i in range(11):
            self.assertCountEqual([(r['app'], r['mode']) for r in resumed['runs'] if r['round'] == i],
                                  [(a, m) for a in ('compare', 'ours') for m in ('word', 'memory')])
        resumed['summary'] = local.summarize(resumed)
        self.assertEqual(set(resumed['summary']), {'diary'})
        self.assertIn('Plant diary', report.diary_table(resumed))
        self.assertNotIn('Sunflower', report.diary_table(resumed))
        self.assertEqual({k for _, k, _, _ in local.plan(list(whole['apps']), False, 'open')}, {'small', 'five'})
        resumed['runs'].pop(7)
        self.assertEqual(local.summarize(resumed), {})
        self.assertIn('not complete', report.diary_table(resumed))

    def test_one_failed(self):
        data = measurements()
        def missing(*args):
            return dict(outcome='no window') if len(data['runs']) == 9 else sample(*args)
        local.collect(data, missing, lambda: None)
        self.assertLess(data['complete_through'], 10)
        self.assertEqual(local.summarize(data), {})
        self.assertIn('not complete', report.diary_table(data))

    def test_old_copy(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(subprocess, 'run') as run:
            root = Path(tmp).resolve()
            path = root/'compare/SimpleMD Compare.app'
            (path/'Contents/MacOS').mkdir(parents=True)
            (path/'Contents/MacOS/Electron').touch()
            plist = path/'Contents/Info.plist'
            info = dict(CFBundleExecutable='Electron', CFBundleShortVersionString='0.5.0',
                        CFBundleIdentifier='com.jonathanrreed.simplemd-compare')
            for change in (dict(CFBundleIdentifier=homes.IDS['release']), dict(CFBundleExecutable='SimpleMD'),
                           dict(CFBundleDocumentTypes=[{}]), dict(CFBundleURLTypes=[{}])):
                plist.write_bytes(plistlib.dumps(dict(info, **change)))
                with self.assertRaises(ValueError):
                    diary.withdraw(root)
            plist.write_bytes(plistlib.dumps(info))
            path.rename(root/'other.app')
            path.symlink_to(root/'other.app')
            with self.assertRaises(ValueError):
                diary.withdraw(root)
            run.assert_not_called()
            path.unlink()
            (root/'other.app').rename(path)
            diary.withdraw(root)
            self.assertEqual([c.args[0] for c in run.call_args_list], [[homes.REGISTER, '-u', path]])

    def test_metadata(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(homes, 'verify', side_effect=AssertionError):
            home = Path(tmp).resolve()
            for name in ('.config/simplemd', 'Library/Application Support/SimpleMD'):
                path = home/name/'nested/file'
                path.parent.mkdir(parents=True)
                path.touch()
                before = {'private': homes.simplemd_trees(home)}
                path.rename(path.with_name('changed'))
                self.assertTrue(local.unexpected(before, {'private': homes.simplemd_trees(home)}))


if __name__ == '__main__':
    unittest.main()
