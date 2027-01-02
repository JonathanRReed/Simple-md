"""No real profiles, apps, windows or registration commands."""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
import plistlib
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

import diary
import homes
import lib
import local
import report
import rounds
import steps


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
        self.assertEqual([len(p) for p in resumed.pop('stopped_rounds')], [1])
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
        self.assertIn('not complete', report.diary_table(dict(resumed, outcome='not complete')))
        resumed['runs'].pop(7)
        self.assertEqual(local.summarize(resumed), {})
        self.assertIn('not complete', report.diary_table(resumed))

    def test_first_check_by_macos(self):
        # The window of macOS may come once, in the warm-up of the old app's new copy. Never again, and for no other app.
        for app, windows, kept in (('compare',1,True), ('compare',2,False), ('ours',1,False)):
            data, shown = measurements(), []
            def measure(*args):
                if args[0] == app and len(shown) < windows:
                    shown.append(args)
                    return dict(outcome='dialog', why='a question from macOS itself')
                return sample(*args)
            with patch.object(local.time, 'sleep'):
                local.collect(data, measure, lambda: None)
            self.assertEqual(any(e['app'] == app for e in data['endings']), not kept)
            self.assertEqual('first_check' in data, app == 'compare')
            self.assertEqual(any('first check' in line for line in report.repeated(data)), app == 'compare')
            self.assertEqual(sum(r['app'] == app and r['mode'] == 'word' and r['outcome'] == 'ok' and r['round'] > 0
                                 for r in data['runs']), 10 if kept else 0)

    def test_question_at_the_second_start(self):
        # After one clean opening a window of macOS is a real stop, also in the warm-up.
        data = measurements()
        def measure(*args):
            if args[0] == 'compare' and args[2] == 'memory':
                return dict(outcome='dialog', why='a question from macOS itself')
            return sample(*args)
        local.collect(data, measure, lambda: None)
        self.assertNotIn('first_check', data)
        self.assertEqual([(e['app'], e['round'], e['safety']) for e in data['endings']], [('compare', 0, True)])

    def test_diary_tool_failure(self):
        data = measurements()
        def fail(app,*args):
            if app=='ours':
                return dict(outcome='recorder did not start')
            return sample(app,*args)
        local.collect(data,fail,lambda:None)
        self.assertEqual(len(data['failed_tries']),6)
        self.assertEqual({r['mode'] for r in data['failed_tries']},{'word','memory'})
        self.assertEqual(sum(r['app']=='compare' for r in data['runs']),22)
        steps.validate(data,'diary',10)
        self.assertIn('no result',report.diary_table(data))
        self.assertEqual(report.diary_table(data).count('recorder did not start'),8)
        data['failed_tries'].clear()
        with self.assertRaises(ValueError):
            steps.validate(data,'diary',10)

    def test_one_failed(self):
        data = measurements()
        def missing(*args):
            return dict(outcome='no window') if len(data['runs']) == 9 else sample(*args)
        local.collect(data, missing, lambda: None)
        self.assertEqual(data['complete_through'], 10)
        steps.validate(data,'diary',10)
        end, = data['endings']
        self.assertEqual((end['mode'],end['reason'],end['round']),('memory','no window',2))
        stats = local.summarize(data)['diary'][end['app']]
        self.assertIn('word_ms',stats)
        self.assertNotIn('memory_mb',stats)
        self.assertIn('no result', report.diary_table(data))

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
            diary.withdraw(root, guard=lambda:None)
            self.assertEqual([c.args[0] for c in run.call_args_list], [[homes.REGISTER, '-u', path]])

    def test_launch_and_checkpoint(self):
        def mock(obj, name, **kw):
            item = patch.object(obj, name, **kw)
            self.addCleanup(item.stop)
            return item.start()
        for obj in (lib, rounds, local.prepare):
            mock(obj, 'RUN')
        mock(rounds, 'machine', return_value=dict(boot='session'))
        running = mock(local, 'running', return_value=[])
        quiet = mock(local, 'quiet',return_value=99999)
        mock(homes,'protected',return_value=[])
        inventory = mock(homes, 'state', return_value=dict(private={}))
        trees = mock(homes, 'simplemd_trees', return_value={})
        kept = mock(homes, 'Kept')
        mock(local.time, 'sleep')
        mock(local.signal, 'signal')
        mock(subprocess, 'check_output', return_value='picture')
        mock(subprocess, 'run', side_effect=AssertionError)
        start = mock(subprocess, 'Popen')
        withdraw = mock(homes, 'withdraw')
        old = mock(diary, 'checked')
        check = mock(local.prepare, 'check_bundle')
        with tempfile.TemporaryDirectory() as tmp, patch.dict(lib.SOURCE), patch.dict(homes.IDS), \
                patch.dict(lib.COPIES), patch.dict(lib.PROGRAM):
            root = Path(tmp).resolve()
            local.configure(root)
            path = root/'compare/SimpleMD Compare.app'
            (path/'Contents/MacOS').mkdir(parents=True)
            (path/'Contents/MacOS/Electron').touch()
            (path/'Contents/Info.plist').write_bytes(plistlib.dumps(dict(
                CFBundleIdentifier=diary.IDENT, CFBundleExecutable='Electron', CFBundleShortVersionString='0.5.0')))
            old.return_value = dict(identifier=diary.IDENT, executable='Electron', version='0.5.0', name='Old')
            blood = Path(lib.bundle('ours'))
            (blood/'Contents/MacOS').mkdir(parents=True)
            (blood/'Contents/MacOS/simplemd-blood').touch()
            check.return_value = dict(identifier=homes.IDS['ours'], executable='simplemd-blood', version='1', name='Blood')
            (root/'diary.md').write_bytes(b'# Today\n'.ljust(5_000_000, b' '))
            digest = diary.read(root/'diary.md')[1]
            local.save(root/'ready.json', dict(commit='abc', recipe=local.recipe(),
                       apps=dict(ours=dict(version='1'), **{'ours-source': {}}),
                       diary=dict(sha256=digest, apps=dict(compare=old.return_value), rehearsal=False), owners=[]))
            local.save(root/'before.json', dict(private={}))
            def backup(home,folder):
                folder.mkdir(parents=True)
                (folder/'hashes.json').write_text('{}')
                return kept.return_value
            kept.side_effect = backup
            kept.return_value.restore.return_value = [], []
            kept.return_value.wrong.return_value = []
            kept.return_value.retry.return_value = []
            proc = start.return_value
            proc.returncode = 0
            def completed(**kwargs):
                now = time.time_ns()
                return json.dumps(dict(outcome='ok',word_ms=35,window_ms=10,word_step_ms=4,memory_mb=5,
                                       cpu_ms_in_10s=8,app_start_ns=now-1000,app_end_ns=now,app_runtime_ns=1000)),None
            proc.communicate.side_effect = completed
            local.run(root, blood, 60, root/'copies', part='diary')
            result = local.load(root/'local.json')
            self.assertTrue(diary.complete(result))
            self.assertEqual(result['notes'], {'diary': digest})
            self.assertEqual(set(result['apps']), {'compare', 'ours'})
            self.assertEqual(start.call_count, 44)
            for index, call in enumerate(start.call_args_list):
                args = call.args[0]
                self.assertEqual(args[args.index('--word')+1], 'Today')
                self.assertNotIn('--after', args)
                self.assertEqual('--memory' in args, index % 2 == 1)
                self.assertFalse({'--scroll', '--typing', '--edit'} & set(args))
                exe = args[args.index('--')+1]
                if 'Electron' in exe:
                    self.assertEqual(exe, str(path/'Contents/MacOS/Electron'))
                    data = str(root/'compare/profile/h/data')
                    self.assertIn('SMD_USER_DATA='+data, args)
                    self.assertIn('--user-data-dir='+data, args)
                    self.assertIn('--use-mock-keychain', args)
                else:
                    self.assertEqual(exe, str(blood/'Contents/MacOS/simplemd-blood'))
                self.assertTrue(args[-1].endswith('/notes/diary/note.md'))
            self.assertEqual({c.args[0] for c in withdraw.call_args_list}, {path, blood})
            self.assertIn('auto-update = false', (root/'compare/kept-diary/h/data/config').read_text())
            self.assertEqual(rounds.WORD, lib.WORD)
            # A change in the installed app's folders is its own while it is open, and ours otherwise.
            running.side_effect = lambda apps=None: apps == ['release']
            trees.side_effect = [{}, {'changed': 1}]
            local.run(root, blood, 60, root/'copies', part='diary')
            self.assertTrue(diary.complete(local.load(root/'local.json')))
            running.side_effect = None
            trees.side_effect = [{}, {'changed': 1}]
            with self.assertRaises(SystemExit):
                local.run(root, blood, 60, root/'copies', part='diary')
            self.assertTrue(local.load(root/'cleanup-review.json')['foreign'])
            self.assertEqual(local.load(root/'piece-active'),local.binding(root))
            with self.assertRaises(ValueError):
                steps.checkpoint(root,'diary',count=10)
            self.assertTrue((root/'piece-active').exists())
            (root/'piece-active').unlink()  # Start the unrelated stand-in fixture.
            trees.side_effect = None

            # The hosted rehearsal has no real app metadata. Stop during
            # round four and let the runner recover its on-disk checkpoint.
            start.reset_mock()
            withdraw.reset_mock()
            (root/'local.json').unlink()
            mock(diary, 'hosted', return_value=True)
            diary.configure()
            check.side_effect = lambda app, *a: dict(identifier=homes.IDS[app], executable='standin',
                                                      version='1', name=app)
            with patch.object(subprocess, 'run'):
                film = diary.prepare_set(root, rehearsal=True)
            local.save(root/'ready.json', dict(commit='abc', recipe=local.recipe(), apps={}, diary=film, owners=[]))
            def interrupt(deadline):
                if deadline != float('inf') and start.call_count == 17 and len(local.load(root/'local.json')['runs']) == 17:
                    raise local.Pause('time limit')
                return 99999
            quiet.side_effect = interrupt
            local.run(root, blood, 60, root/'copies', part='diary')
            partial = local.load(root/'local.json')
            self.assertEqual((partial['outcome'], partial['complete_through']), ('not complete', 3))
            quiet.side_effect = None
            inventory.return_value = {'zettlr':{'between pieces':['file', 1, 2, 3, 'owner']}}
            with patch('builtins.print') as notice:
                local.run(root, blood, 60, root/'copies', part='diary')
            notice.assert_any_call('Between pieces, retained','new','zettlr','between pieces')
            self.assertEqual(local.load(root/'before.json'),inventory.return_value)
            resumed = local.load(root/'local.json')
            self.assertTrue(diary.complete(resumed))
            self.assertEqual(resumed['seed'], partial['seed'])
            self.assertEqual(resumed['runs'][:16], partial['runs'][:16])
            self.assertEqual(resumed['stopped_rounds'][-1],partial['runs'][16:])
            self.assertGreater(resumed['runs'][16]['app_start_ns'],partial['runs'][16]['app_end_ns'])
            def without_clock(row):
                return {k:v for k,v in row.items() if k not in ('app_start_ns','app_end_ns')}
            self.assertEqual(without_clock(resumed['runs'][16]),without_clock(partial['runs'][16]))
            # 16 launches of whole rounds, one that was stopped, 28 after it.
            self.assertEqual(start.call_count, 45)
            self.assertIn('stand-ins only', report.diary_table(resumed))
            for call in start.call_args_list:
                args = call.args[0]
                exe = Path(args[args.index('--')+1])
                self.assertEqual(exe.name, 'standin')
                self.assertIn(exe.relative_to(root).parts[0], diary.STANDINS)

    def test_report_uses_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            local.save(root/'ready.json',dict(recipe='abc',commit='abc'))
            data = measurements()
            local.collect(data,sample,lambda:None)
            path = root/'diary.json'
            local.save(path,data)
            steps.mark(root,'diary')
            def show(p):
                return subprocess.run([sys.executable,'-B',report.__file__,p],text=True,capture_output=True)
            self.assertIn('Plant diary',show(path).stdout)
            other = root/'changed'
            local.save(other,dict(data,started='wrong'))
            for case in ('linked','changed','missing marker'):
                with self.subTest(case=case):
                    path.unlink()
                    if case=='linked':
                        path.symlink_to(other)
                    elif case=='changed':
                        path.write_bytes(other.read_bytes())
                    else:
                        local.save(path,data)
                        (root/'steps/diary').unlink()
                    bad = show(path)
                    self.assertNotEqual(bad.returncode,0)
                    self.assertEqual(bad.stdout,'')

    def test_result_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            local.save(root/'ready.json',dict(recipe='abc',commit='abc'))
            data = measurements()
            local.collect(data,sample,lambda:None)
            result, marker = root/'diary.json', root/'steps/diary'
            local.save(result,data)
            raw = result.read_bytes()
            steps.mark(root,'diary')
            steps.verify(root)
            with self.subTest('sha256'):
                self.assertEqual(local.load(marker).get('sha256'),hashlib.sha256(raw).hexdigest())
            other = root/'owner'
            other.write_bytes(raw)
            for case in ('changed','missing','linked','hardlink','unreadable','bad rows'):
                with self.subTest(case=case):
                    result.unlink()
                    if case=='changed': result.write_bytes(raw+b' ')
                    if case=='linked': result.symlink_to(other)
                    if case=='hardlink': os.link(other,result)
                    if case=='unreadable': result.write_bytes(b'bad')
                    if case=='bad rows':
                        local.save(result,dict(data,runs=data['runs'][:-1]))
                        local.save(marker,dict(local.load(marker),sha256=hashlib.sha256(result.read_bytes()).hexdigest()))
                    with self.assertRaisesRegex(ValueError,'diary'):
                        steps.verify(root)
                result.unlink(missing_ok=True)
                result.write_bytes(raw)
            self.assertEqual(other.read_bytes(),raw)

    def test_linked_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            owner = root/'owner'
            owner.write_text('{}')
            path = root/'local.json'
            path.symlink_to(owner)
            with self.assertRaises(ValueError):
                local.save(path,{'overwrite':True})
            with self.assertRaises(ValueError):
                local.load(path)
            self.assertEqual(owner.read_text(),'{}')

    def test_publish_interrupted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            local.save(root/'ready.json',dict(recipe='abc',commit='abc'))
            data = measurements()
            local.collect(data,sample,lambda:None)
            local.save(root/'local.json',data)
            path = root/'diary.json'
            owner = root/'owner'
            owner.write_text('keep')
            path.symlink_to(owner)
            with self.assertRaises(ValueError):
                steps.checkpoint(root,'diary',count=10)
            self.assertEqual(owner.read_text(),'keep')
            path.unlink()
            steps.checkpoint(root,'diary',count=10)
            self.assertFalse((root/'local.json').exists())
            self.assertFalse((root/'steps/diary').exists())
            steps.checkpoint(root,'diary',resume=True,count=10)
            self.assertEqual(steps.verify(root)['diary'],data)
            with self.assertRaises(ValueError):
                steps.checkpoint(root,'diary',count=10)

    def test_changed_during_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            local.save(root/'ready.json',dict(recipe='abc',commit='abc'))
            data = measurements()
            local.collect(data,sample,lambda:None)
            local.save(root/'local.json',data)
            steps.checkpoint(root,'diary',count=10)
            local.save(root/'diary.json',dict(data,unrelated=True))
            with self.assertRaisesRegex(ValueError,'diary'):
                steps.checkpoint(root,'diary',resume=True,count=10)
            self.assertFalse((root/'steps/diary').exists())

    def test_diary_before_scroll(self):
        commands = [line.split('run ')[1].split(' --')[0] for line in (Path(lib.HERE)/'night.sh').read_text().splitlines()
                    if line.startswith(('run measure','ROUNDS=10 run','run windows'))]
        self.assertEqual(commands,['measure open-1','measure open-2','measure diary','measure scroll','windows'])

    def test_night(self):
        # Run the actual shell gates. No real runner, registration service or
        # app is reachable from this temporary script folder.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            shutil.copy(Path(lib.HERE)/'night.sh', root)
            shutil.copy(Path(lib.HERE)/'steps.py', root)
            local.save(root/'ready.json', dict(recipe='abc',commit='test'))
            (root/'compare-3').mkdir()
            for name, output in [('caffeinate', ''), ('compare-3/quiet', ''), ('pkill', 'exit 1'),
                                 ('sysctl', 'echo "{ 0 0 0 }"'), ('df', 'echo header; echo "x x x $SPACE"')]:
                path = root/name
                path.write_text('#!/bin/bash\n'+output+'\n')
                path.chmod(0o755)
            (root/'local.py').write_text("""
from pathlib import Path
import json, sys
def unexpected(*args): return []
def load(path): return json.loads(path.read_text())
if __name__ == '__main__':
    root = Path(sys.argv[2])
    if sys.argv[1] == 'run':
        part = sys.argv[sys.argv.index('--part')+1]
        assert part in ('diary','scroll')
        assert sys.argv[sys.argv.index('--rounds')+1] == ('10' if part == 'diary' else '1')
        (root/'local.json').write_bytes((root/'fixture').read_bytes())
        (root/'after.json').write_text('{}')
""")
            (root/'steps').mkdir()
            steps.start_windows(root,'test',b'metal window\n')
            (root/'steps/windows.done').write_text('metal window\n')
            steps.mark(root,'windows')
            for step in ('open-1', 'open-2', 'scroll'):
                part = step.split('-')[0]
                apps = ['ours','ours-source']
                if step!='open-2':
                    apps += ['vscode','vscode-source','markedit','obsidian','zettlr']
                if step!='open-1':
                    apps.append('macdown')
                apps = {a:dict(name=a,version='1') for a in apps}
                data = dict(part=part, apps=apps, runs=[], left_out={}, missing={'small':{},'five':{}},
                            skipped={'scroll':{},'typing':dict.fromkeys(apps,'not part of this set')},
                            scroll=part=='scroll', calibrated=True, rounds=1)
                with patch.object(rounds,'ROUNDS',1):
                    local.collect(data,lambda *args:dict(outcome='ok',word_ms=1,window_ms=1,word_step_ms=1,
                                  memory_mb=1,cpu_ms_in_10s=1,still_share=.1,standstill_ms=5,empty_share=0,
                                  scroll_from_line=3,scroll_to_line=13,scroll_distance_lines=10),lambda:None)
                local.save(root/(step+'.json'),data)
                steps.mark(root,step)
            (root/'before.json').write_text('{}')
            unchanged = (root/'open-2.json').read_bytes()
            def night(space):
                env = dict(os.environ, HOME=str(root), PROJECT=str(root), PYTHONPATH=lib.HERE,
                           PATH=str(root)+':'+os.environ['PATH'], ROUNDS='1',
                           MINUTES='5', SPACE=str(space), ROOM='15', LOOK='1')
                return subprocess.run(['/bin/bash', 'night.sh', root, 'unused', 'unused'], cwd=root,
                                      env=env, timeout=10, text=True, capture_output=True)
            data = measurements()
            local.collect(data, sample, lambda: None)
            local.save(root/'fixture', data)
            self.assertIn('only 14 GB', night(14).stdout)
            self.assertFalse((root/'diary.json').exists())
            local.save(root/'fixture', dict(data, part='open'))
            self.assertIn('another set', night(16).stderr)
            self.assertFalse((root/'diary.json').exists())
            (root/'local.json').unlink()  # Discard the deliberately foreign checkpoint.
            local.save(root/'fixture', dict(data, runs=data['runs'][:-1]))
            self.assertIn('not complete', night(16).stderr)
            self.assertFalse((root/'steps/diary').exists())
            local.save(root/'fixture', data)
            finished = night(16)
            self.assertEqual(finished.returncode, 0, finished.stdout + finished.stderr)
            self.assertTrue((root/'steps/diary').exists())
            self.assertEqual(local.load(root/'diary.json'), data)
            self.assertEqual((root/'open-2.json').read_bytes(), unchanged)
            self.assertIn('turns by position',finished.stdout)
            good = subprocess.run([sys.executable,'-B',report.__file__,root],text=True,capture_output=True)
            self.assertEqual(good.returncode,0,good.stderr)
            for name in steps.SETS:
                self.assertIn(name+' ',good.stdout)
            with (root/'open-2.json').open('ab') as out:
                out.write(b' ')
            bad = subprocess.run([sys.executable,'-B',report.__file__,root],text=True,capture_output=True)
            self.assertNotEqual(bad.returncode,0)
            self.assertIn('open-2',bad.stderr)
            self.assertEqual(bad.stdout,'')
            (root/'open-2.json').unlink()
            broken = night(16)
            self.assertIn('STOPPED',broken.stdout)
            self.assertNotIn('NIGHT DONE',broken.stdout)
            self.assertIn('open-2',broken.stderr)
            with self.assertRaisesRegex(ValueError,'open-2'):
                steps.summary(root)
            (root/'open-2.json').write_bytes(unchanged)
            (root/'steps/scroll').unlink()
            (root/'scroll.json').unlink()
            local.save(root/'fixture', dict(part='scroll', rounds=1, complete_through=1, scroll=False, runs=[], calibrations=[dict(outcome='recorder missed at least 2%',call=c,attempt=a)
                                                for c in range(1,4) for a in range(1,4)],
                                            left_out={}, missing={}, skipped={'scroll':dict.fromkeys(lib.APPS,'recorder check failed')}))
            failure = night(16)
            self.assertIn('recorder check failed, nobody was scrolled', failure.stdout)
            self.assertNotIn('our own app is missing', failure.stdout)
            self.assertIn('ours', failure.stdout)
            (root/'steps/scroll').unlink()
            (root/'scroll.json').unlink()
            failed_control = local.load(root/'fixture')
            failed_control['calibrations'][-1]['outcome'] = 'measurement failed'
            steps.validate(failed_control,'scroll',1,announce=False)
            failed_control['calibrations'][-1]['outcome'] = 'input'
            with self.assertRaises(ValueError):
                steps.validate(failed_control,'scroll',1)
            local.save(root/'fixture', dict(part='scroll', rounds=1, complete_through=1, scroll=True,
                                            calibrated=True, runs=[dict(outcome='error')]))
            broken = night(16)
            self.assertIn('STOPPED', broken.stdout)
            self.assertNotIn('NIGHT DONE', broken.stdout)
            (root/'steps/windows').write_text('{}')
            self.assertIn('STOPPED', night(16).stdout)

    def test_metadata(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(homes, 'verify', side_effect=AssertionError):
            home = Path(tmp).resolve()
            for name in ('.config/simplemd', 'Library/Application Support/SimpleMD'):
                path = home/name/'nested/file'
                path.parent.mkdir(parents=True)
                path.touch()
                before = homes.simplemd_trees(home)
                path.rename(path.with_name('changed'))
                self.assertNotEqual(before, homes.simplemd_trees(home))

    def test_compare_in_open_run(self):
        def mock(obj, name, **kw):
            item = patch.object(obj, name, **kw)
            self.addCleanup(item.stop)
            return item.start()
        for obj in (lib, rounds, local.prepare):
            mock(obj, 'RUN')
        mock(rounds, 'machine', return_value=dict(boot='session'))
        mock(local, 'running', return_value=[])
        mock(local, 'quiet', return_value=99999)
        mock(homes, 'protected', return_value=[])
        mock(homes, 'state', return_value=dict(private={}))
        trees = mock(homes, 'simplemd_trees', return_value={})
        kept = mock(homes, 'Kept')
        mock(local.time, 'sleep')
        mock(local.signal, 'signal')
        mock(subprocess, 'check_output', return_value='picture')
        mock(subprocess, 'run', side_effect=AssertionError)
        start = mock(subprocess, 'Popen')
        withdraw = mock(homes, 'withdraw')
        old = mock(diary, 'checked')
        check = mock(local.prepare, 'check_bundle')
        with tempfile.TemporaryDirectory() as tmp, patch.dict(lib.SOURCE), patch.dict(homes.IDS), \
                patch.dict(lib.COPIES), patch.dict(lib.PROGRAM), patch.object(rounds, 'ROUNDS', 1), \
                patch.object(report, 'ROUNDS', 1):
            root = Path(tmp).resolve()
            local.configure(root)
            path = root/'compare/SimpleMD Compare.app'
            (path/'Contents/MacOS').mkdir(parents=True)
            (path/'Contents/MacOS/Electron').touch()
            (path/'Contents/Info.plist').write_bytes(plistlib.dumps(dict(
                CFBundleIdentifier=diary.IDENT, CFBundleExecutable='Electron', CFBundleShortVersionString='0.5.0')))
            old.return_value = dict(identifier=diary.IDENT, executable='Electron', version='0.5.0', name='SimpleMD')
            blood = Path(lib.bundle('ours'))
            (blood/'Contents/MacOS').mkdir(parents=True)
            (blood/'Contents/MacOS/simplemd-blood').touch()
            vscode = Path(lib.bundle('vscode'))
            (vscode/'Contents/MacOS').mkdir(parents=True)
            (vscode/'Contents/MacOS/Code').touch()
            def bundle_info(app, p, version):
                if app == 'ours':
                    return dict(identifier=homes.IDS['ours'], executable='simplemd-blood', version='0.6.0', name='SimpleMD Blood')
                return dict(identifier=homes.IDS[app], executable='Code', version='1.151.1', name='Visual Studio Code')
            check.side_effect = bundle_info
            apps = {a: dict(name=a, error='not in test') for a in lib.APPS}
            apps['ours'] = dict(version='0.6.0', identifier=homes.IDS['ours'], executable='simplemd-blood', name='SimpleMD Blood')
            apps['ours-source'] = dict(apps['ours'], name='SimpleMD Blood (source)')
            apps['vscode'] = dict(version='1.151.1', identifier=homes.IDS['vscode'], executable='Code', name='Visual Studio Code')
            apps['vscode-source'] = dict(apps['vscode'], name='Visual Studio Code (source)')
            local.save(root/'ready.json', dict(
                commit='abc', recipe=local.recipe(), apps=apps,
                diary=dict(sha256='0'*64, apps=dict(compare=old.return_value), rehearsal=False), owners=[],
                both_memory=True))
            local.save(root/'before.json', dict(private={}))
            def backup(home, folder):
                folder.mkdir(parents=True)
                (folder/'hashes.json').write_text('{}')
                return kept.return_value
            kept.side_effect = backup
            kept.return_value.restore.return_value = [], []
            kept.return_value.wrong.return_value = []
            kept.return_value.retry.return_value = []
            proc = start.return_value
            proc.returncode = 0
            def completed(**kwargs):
                now = time.time_ns()
                return json.dumps(dict(
                    outcome='ok', word_ms=35, window_ms=10, word_step_ms=4, earliest_ms=31, latest_ms=35,
                    first_gap_ms=20, memory_mb=80, memory_3s_mb=80, memory_3s_ms=3200, memory_ms=5500,
                    memory_check_ms=5501, memory_readable=True, settled=True, cpu_ms_in_10s=8,
                    app_start_ns=now-1000, app_end_ns=now, app_runtime_ns=1000)), None
            proc.communicate.side_effect = completed
            local.run(root, blood, 60, root/'copies', only=['vscode', 'compare'], part='open')
            result = local.load(root/'local.json')
            self.assertIn('compare', result['apps'])
            compare_calls = [c.args[0] for c in start.call_args_list if 'SimpleMD Compare.app' in c.args[0][c.args[0].index('--')+1]]
            self.assertEqual(len(compare_calls), 4)  # round 0 + round 1, word + memory, five only
            for args in compare_calls:
                self.assertEqual(args[args.index('--word')+1], 'Sunflower')
                data_dir = str(root/'compare/profile/h/data')
                self.assertIn('SMD_USER_DATA='+data_dir, args)
                self.assertIn('--user-data-dir='+data_dir, args)
                self.assertIn('--use-mock-keychain', args)
                self.assertTrue(args[-1].endswith('/notes/five/note.md'))
            self.assertIn('auto-update = false', (root/'compare/kept-five/h/data/config').read_text())
            self.assertIn(path, {c.args[0] for c in withdraw.call_args_list})
            self.assertIn('owner', result['pieces'][-1])
            # Dropping compare from open-1 when ready.json prepared it must fail receipt verification.
            no_compare = dict(result, apps={k: v for k, v in result['apps'].items() if k != 'compare'})
            with self.assertRaisesRegex(ValueError, '0.5.0'):
                steps.receipt(root, 'open-1', 1, raw=json.dumps(no_compare).encode())
            # open-2 (--only vscode without compare) and hosted rehearsal (--diary-standins) omit compare cleanly.
            (root/'local.json').unlink()
            local.run(root, blood, 60, root/'copies', only=['vscode'], part='open')
            self.assertNotIn('compare', local.load(root/'local.json')['apps'])
            (root/'local.json').unlink()
            ready_rehearsal = local.load(root/'ready.json')
            ready_rehearsal['diary'] = dict(sha256='0'*64, apps={}, rehearsal=True)
            local.save(root/'ready.json', ready_rehearsal)
            local.run(root, blood, 60, root/'copies', only=['vscode', 'compare'], part='open')
            self.assertNotIn('compare', local.load(root/'local.json')['apps'])

    def test_night_includes_compare_in_open_1(self):
        lines = (Path(lib.HERE)/'night.sh').read_text().splitlines()
        open1 = [line for line in lines if 'measure open-1 ' in line]
        self.assertEqual(len(open1), 3)
        for line in open1:
            self.assertIn('compare', line)
        for other in [line for line in lines if 'measure open-2 ' in line or 'measure scroll ' in line]:
            self.assertNotIn('compare', other)

    def test_compare_cleanup_scope(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(lib.SOURCE), patch.dict(homes.IDS), \
                patch.object(subprocess, 'check_output', return_value='default'):
            diary.configure()
            for root_name in homes.roots('compare'):
                self.assertTrue(Path(root_name).name.startswith(diary.IDENT), root_name)
                self.assertNotIn('SimpleMD Compare', root_name)
            home = Path(tmp).resolve()/'home'
            # Pre-existing folders in the real user's Library must never be removed.
            pre_named = home/'Library/Application Support/SimpleMD Compare'
            pre_named.mkdir(parents=True)
            (pre_named/'owner.txt').write_text('keep-named')
            pre_id = home/f'Library/Logs/{diary.IDENT}'
            pre_id.mkdir(parents=True)
            (pre_id/'old.log').write_text('keep-id')
            before = homes.state(home)
            start = time.time_ns()
            # Created during the run: a SimpleMD Compare folder, a com.jonathanrreed.simplemd-compare
            # cache folder and plist, and a file inside the pre-existing log folder.
            new_named = home/'Library/Caches/SimpleMD Compare'
            new_named.mkdir(parents=True)
            (new_named/'leaked.bin').write_text('do-not-delete')
            new_id_dir = home/f'Library/Caches/{diary.IDENT}'
            new_id_dir.mkdir(parents=True)
            (new_id_dir/'cache.db').write_text('removable')
            new_id_plist = home/f'Library/Preferences/{diary.IDENT}.plist'
            new_id_plist.parent.mkdir(parents=True, exist_ok=True)
            new_id_plist.write_text('removable-plist')
            (pre_id/'added.log').write_text('do-not-delete-existing-root')
            end = time.time_ns()
            after = homes.state(home)
            launches = {'compare': [(start, end)]}
            homes.clean_piece(home, before, after, launches, guard=lambda: None)
            # Newly created com.jonathanrreed.simplemd-compare roots are cleaned up.
            self.assertFalse(new_id_dir.exists())
            self.assertFalse(new_id_plist.exists())
            # Pre-existing folders and all SimpleMD Compare folders stay untouched.
            self.assertEqual((pre_named/'owner.txt').read_text(), 'keep-named')
            self.assertEqual((pre_id/'old.log').read_text(), 'keep-id')
            self.assertEqual((pre_id/'added.log').read_text(), 'do-not-delete-existing-root')
            self.assertEqual((new_named/'leaked.bin').read_text(), 'do-not-delete')
            # Newly created SimpleMD Compare folder is reported as left over.
            wrong = homes.unexplained(home, before, homes.state(home), launches)
            self.assertIn(('new', 'compare', str(new_named)), wrong)
            self.assertIn(('new', 'compare', str(pre_id/'added.log')), wrong)
            self.assertNotIn(('new', 'compare', str(new_id_dir)), wrong)
            self.assertNotIn(('new', 'compare', str(new_id_plist)), wrong)

    def test_jan1_saved_results_verify_and_match_report(self):
        results = Path(lib.HERE)/'results'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            # Jan 1 ready.json prepared compare for the diary step, without both_memory.
            local.save(root/'ready.json', dict(
                recipe='jan1', commit='3f5bf86a409c1de07ea1984d2c0694733d000e0c', apps={}, owners=[],
                diary=dict(sha256='0'*64, apps=dict(compare=dict(name='SimpleMD', version='0.5.0')), rehearsal=False)))
            for name in ('open-1', 'open-2', 'diary'):
                (root/(name+'.json')).write_bytes((results/(name+'.json')).read_bytes())
                steps.mark(root, name)
            steps.mark(root, 'scroll', omitted='not run, no time left')
            steps.mark(root, 'windows', omitted='checked elsewhere')
            verified = steps.verify(root, final=True)
            self.assertEqual(set(verified), {'open-1', 'open-2', 'diary'})
            rebuilt = ('open-1\n' + report.local_table(verified['open-1']) + '\nopen-2\n'
                       + report.local_table(verified['open-2']) + '\ndiary\n' + report.diary_table(verified['diary']))
            self.assertEqual(rebuilt, (results/'report.txt').read_text())
            # A new run's ready.json (both_memory=True) still rejects open-1 without compare.
            new_ready = local.load(root/'ready.json')
            new_ready['both_memory'] = True
            local.save(root/'ready.json', new_ready)
            with self.assertRaisesRegex(ValueError, '0.5.0'):
                steps.receipt(root, 'open-1', 10)


if __name__ == '__main__':
    unittest.main()
