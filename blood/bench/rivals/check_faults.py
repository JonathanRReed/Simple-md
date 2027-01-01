"""Generated rows and temporary folders only."""
from pathlib import Path
import plistlib
import random
import tempfile
import time
import unittest
from unittest.mock import patch

import apart
from check_local import recents
import homes
import lib
import local
import outcomes
import report
import steps


def data(scroll=False):
    apps = ['ours', 'ours-source', 'macdown']
    if scroll:
        apps += ['markedit','vscode','vscode-source','obsidian','zettlr']
    return dict(part='scroll' if scroll else 'open', apps={a:dict(name=a) for a in apps}, runs=[], left_out={},
                missing={'small':{},'five':{}}, skipped={'typing':dict.fromkeys(apps,'not part of this set'),'scroll':{}},
                complete_through=-1, rounds=10, scroll=scroll, calibrated=scroll)


def value(n=100):
    return dict(outcome='ok', window_ms=1, word_ms=n, word_step_ms=1, earliest_ms=n, latest_ms=n,
                memory_mb=n, memory_readable=True, memory_ms=5, memory_check_ms=6, settled=True,
                cpu_ms_in_10s=1, scroll_from_line=1, scroll_to_line=10, scroll_distance_lines=9,
                still_share=n/600,standstill_ms=n,empty_share=0)


class Faults(unittest.TestCase):
    def test_measured(self):
        for mode in ('word','memory','scroll'):
            with self.subTest(mode=mode):
                d = data(mode=='scroll')
                once = [1]
                def measure(app,k,m,after):
                    if m==mode and app=='ours' and d['complete_through']==0 and once:
                        once.pop()
                        return dict(value(1500),outcome='incomplete process list')
                    return value()
                local.collect(d,measure,lambda:None)
                self.assertFalse(d.get('failed_tries'))
                row = next(r for r in d['runs'] if r['app']=='ours' and r['mode']==mode and r['round']==1)
                self.assertEqual((row['outcome'],row['word_ms'],row['close_fault']),('ok',1500,'incomplete process list'))

    def test_one_measurement(self):
        for mode in ('word','memory'):
            with self.subTest(mode=mode):
                d = data()
                def measure(app,k,m,after):
                    if m==mode and k=='five' and app=='ours' and d['complete_through']==3:
                        return dict(outcome='incomplete process list')
                    return value()
                local.collect(d,measure,lambda:None)
                steps.validate(d,'open-2',10)
                stats = local.summarize(d)
                self.assertIn('memory_mb',stats['small']['ours'])
                self.assertIn('word_ms',stats['small']['ours'])
                self.assertEqual('memory_mb' in stats['five']['ours'],mode!='memory')
                self.assertEqual('word_ms' in stats['five']['ours'],mode!='word')
                self.assertIn('incomplete process list',report.local_table(d))

    def test_bare_and_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            bundle = root/'Code.app'
            file = bundle/'Contents/Frameworks/Brief Helper.app/Contents/MacOS/Brief Helper'
            file.parent.mkdir(parents=True)
            file.touch(mode=0o755)
            (bundle/'link').symlink_to(root)
            self.assertEqual(apart.executables(bundle),{'Brief Helper'})
            owner = 'Library/Application Support/Code'
            for path,bad in ((owner,False),(owner+'/mine',True),('Library/other',False)):
                self.assertEqual(local.unsafe_proof(root,dict(unproven=[path]),set()),bad)

    def test_shared(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            home = root/'home'
            path = home/homes.RECENT_ALL
            path.parent.mkdir(parents=True)
            path.write_bytes(recents())
            kept = homes.Kept(home,root/'copies')
            start = time.time_ns()
            path.write_bytes(b'cannot parse')
            kept.restore(0,app='ours',interval=(start,time.time_ns()),guard=lambda:None)
            self.assertEqual(path.read_bytes(),b'cannot parse')

    def test_mix(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(lib,'RUN',str(Path(tmp).resolve()/'run')):
            base = Path(tmp).resolve()
            home = base/'home'
            path = home/homes.RECENT_ALL
            path.parent.mkdir(parents=True)
            owner = str(base/'owner.md')
            mine = str(base/'run'/'note.md')
            baseline = recents(owner)
            for i,items in enumerate(([mine,owner],[mine,owner,owner+'2'],[mine],[mine+'2',owner+'2'])):
                path.write_bytes(baseline)
                kept = homes.Kept(home,base/str(i))
                start = time.time_ns()
                raw = recents(*items)
                path.write_bytes(raw)
                kept.restore(0,app='ours',interval=(start,time.time_ns()),guard=lambda:None)
                self.assertEqual(path.read_bytes(),baseline if i in (0,2) else raw)
                path.write_bytes(raw)
                kept.retry({'ours':[(start,time.time_ns())]},lambda:None)
                self.assertEqual(path.read_bytes(),baseline if i in (0,2) else raw)

    def test_touch(self):
        for unrelated in (False,True):
            with self.subTest(unrelated=unrelated),tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                home = root/'home'
                home.mkdir()
                path = home/'Library/Caches/com.zettlr.app'
                recent = home/homes.RECENT_ALL
                recent.parent.mkdir(parents=True)
                recent.write_bytes(b'not decoded')
                def inventory(h):
                    return {'zettlr':homes.snapshot(h,'zettlr'),'shared':{homes.RECENT_ALL:['name',homes.verify(recent)]}}
                kept = homes.Kept(home,root/'copies/test')
                d = data()
                local.save(root/'before.json',inventory(home))
                local.save(root/'ready.json',{})
                guard = local.QuietGuard()
                start = time.time_ns()
                path.mkdir(parents=True)
                launches = {'zettlr':[[start,time.time_ns()+local.LATE]]}
                d['pieces'] = [dict(launches=launches,containers={},backup='test',
                                     backup_hash=homes.verify(kept.folder/'hashes.json'))]
                (root/'piece-active').touch()
                with patch.object(homes,'withdraw') as withdraw,patch.object(homes,'state',side_effect=inventory), \
                        patch.object(local,'quiet',return_value=901) as quiet,patch.object(local.time,'sleep'):
                    guard()
                    quiet.side_effect = local.Pause('Mac in use, locked or asleep')
                    with self.assertRaises(local.UnsafeCleanup):
                        local.reconcile(root,home,d,guard,kept)
                    with self.assertRaises(SystemExit) as stopped:
                        local.defer(root,d,guard)
                    self.assertEqual(stopped.exception.code,75)
                    self.assertTrue(path.exists())
                    quiet.side_effect = None
                    quiet.return_value = 899
                    with self.assertRaises(SystemExit) as stopped:
                        local.resume_cleanup(root,home,d,root/'copies')
                    self.assertEqual(stopped.exception.code,75)
                    withdraw.assert_not_called()
                    recent.write_bytes(b'changed by owner')
                    quiet.return_value = 901
                    if unrelated:
                        (path/'mine').touch()
                        with self.assertRaisesRegex(SystemExit,'mine'):
                            local.resume_cleanup(root,home,d,root/'copies')
                        self.assertTrue((path/'mine').exists())
                        self.assertTrue((root/'piece-active').exists())
                        self.assertEqual(local.binding(root),local.load(root/'piece-active'))
                        (path/'mine').unlink()
                        path.rmdir()
                        local.resume_cleanup(root,home,local.load(root/'local.json'),root/'copies')
                        self.assertFalse((root/'piece-active').exists())
                    else:
                        local.resume_cleanup(root,home,d,root/'copies')
                        self.assertFalse(path.exists())
                        self.assertFalse((root/'piece-active').exists())
                    self.assertEqual(recent.read_bytes(),b'changed by owner')
                    self.assertIn(homes.RECENT_ALL,d['not_put_back'])
                    self.assertEqual(withdraw.call_count,2 if unrelated else 1)

    def test_focus_controls(self):
        d = data(True)
        d['calibrations'] = []
        with patch.object(local.time,'sleep'):
            for i in range(3):
                local.collect(d,lambda *a:dict(outcome='editor lost focus'),lambda:None)
                self.assertEqual(d['scroll'],i<2)
        steps.validate(d,'scroll',10,announce=False)
        d['calibrations'][0]['outcome'] = 'input'
        with self.assertRaises(ValueError):
            steps.validate(d,'scroll',10)

    def test_three_calls(self):
        d = data(True)
        d['calibrations'] = []
        with patch.object(local.time,'sleep'):
            for i in range(3):
                local.collect(d,lambda *a:dict(outcome='capture failed'),lambda:None)
                self.assertEqual(d['scroll'],i<2)
                self.assertEqual(len(d['calibrations']),3*(i+1))
        steps.validate(d,'scroll',10)
        d['calibrations'].pop()
        with self.assertRaises(ValueError): steps.validate(d,'scroll',10)

    def test_missing_warmup(self):
        d = data(True)
        local.collect(d,lambda a,k,m,t:dict(outcome='no word') if a=='macdown' else value(),lambda:None)
        self.assertEqual(local.summarize(d)['five']['macdown'],{})
        steps.validate(d,'scroll',10)
        self.assertIn('no word',report.local_table(d))

    def test_finished_night(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(local.time,'sleep'),patch('builtins.print'):
            root = Path(tmp).resolve()
            local.save(root/'ready.json',dict(recipe='made up',commit='made up'))
            for name in steps.SETS:
                d = data(name=='scroll')
                if name=='open-1':
                    d['apps'] = data(True)['apps']
                    del d['apps']['macdown']
                    d['skipped']['typing'] = dict.fromkeys(d['apps'],'not part of this set')
                if name=='diary':
                    d.update(part='diary',seed=172903,apps={'ours':{},'compare':{}},missing={'diary':{}})
                if name=='scroll':
                    d['calibrations'] = []
                def measure(app,k,m,after):
                    if m=='calibrate':
                        return dict(outcome='capture failed')
                    if m=='word' and app=='ours' and d['complete_through']==3:
                        return dict(outcome='recorder did not start')
                    return value()
                for _ in range(3):
                    local.collect(d,measure,lambda:None)
                    if d['complete_through']==10:
                        break
                d['summary'] = local.summarize(d)
                local.save(root/'local.json',d)
                steps.checkpoint(root,name,count=10)
                steps.mark(root,name,10)
            steps.mark(root,'windows',omitted='synthetic test')
            steps.summary(root)
            self.assertEqual(set(steps.verify(root,final=True)),set(steps.SETS))

    def test_randomized(self):
        seed = 172903
        rng = random.Random(seed)
        for case in range(2400):
            scroll = case%4==0
            apps = list(data(scroll)['apps'])
            kind = 'five' if scroll else rng.choice(['five','small'])
            mode = 'scroll' if scroll else rng.choice(['word','memory'])
            target = rng.choice(apps)
            at = rng.randrange(11)
            failure = rng.choice(['after','once','twice','three','app'])
            if failure=='app' and not scroll:
                target = 'macdown'
            stop = rng.randrange(1,80)
            base = {a:rng.randint(50,400) for a in apps}
            jitter = [rng.randint(-30,30) for _ in range(11)]
            def simulate(inject):
                d = data(scroll)
                calls = 0
                retries = {'once':1,'twice':2,'three':3}.get(failure,0)
                def start(a,k,m,after):
                    nonlocal calls,retries
                    calls += 1
                    if inject and calls==stop:
                        raise local.Pause('time limit')
                    n = d['complete_through']+1
                    row = value(base[a]+jitter[n])
                    if inject and (a,k,m,n)==(target,kind,mode,at):
                        if failure=='after':
                            row.update(outcome='incomplete process list')
                        elif failure=='app':
                            return dict(outcome='not scrolled',why='same line') if scroll else dict(outcome='no word')
                        elif retries:
                            retries -= 1
                            return dict(outcome='capture timeout')
                    return row
                for _ in range(3):
                    try:
                        local.collect(d,start,lambda:None)
                    except local.Pause as error:
                        retries = {"once":1,"twice":2,"three":3}.get(failure,0)
                        self.assertEqual(str(error),'time limit')
                        continue
                    break
                self.assertEqual(d['complete_through'],10)
                steps.validate(d,'scroll' if scroll else 'open-2',10,announce=False)
                d['summary'] = local.summarize(d)
                verdicts = report.score([d])['verdicts']
                return {(r['view'],r['app'],r['kind'],r['metric']):r['verdict'] for r in verdicts}
            try:
                clean, actual = simulate(False),simulate(True)
                self.assertEqual(clean.keys(),actual.keys())
                for key,verdict in actual.items():
                    view,rival,note,metric = key
                    affected = (note==kind and target in (view,rival) and
                                (failure=='app' or (failure=='three' and
                                 (scroll or metric=={'word':'word_ms','memory':'memory_mb'}[mode]))))
                    # A lost measurement has no score. Every surviving verdict must be identical.
                    self.assertEqual(verdict,'no result' if affected else clean[key],key)
            except Exception as error:
                self.fail(f'seed {seed} case {case} {target} {kind} {mode} round {at} {failure} stop {stop}: {error}')
        print(f'2400 generated comparisons passed, seed {seed}')

    def test_decimal(self):
        narrow = report.spread([199.99,200.01000000000002])
        self.assertEqual(report.verdict('word_ms',narrow,report.spread([250])),'tie')
        self.assertEqual(report.verdict('word_ms',report.spread([256.2]*5+[256.4]*5),report.spread([205.04]*10)),'loss')


if __name__ == '__main__':
    unittest.main()
