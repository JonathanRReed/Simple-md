"""Generated rows and temporary folders only."""
from pathlib import Path
import itertools
import os
import shutil
import statistics
import subprocess
import sys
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

    def test_late_preferences(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(local,'quiet',return_value=901), \
                patch.object(local.time,'sleep'),patch.object(homes,'withdraw'):
            root = Path(tmp).resolve()
            home = root/'home'
            prefs = home/'Library/Preferences/com.zettlr.app.plist'
            prefs.parent.mkdir(parents=True)
            prefs.write_text('original')
            def inventory(h):
                return {'zettlr':homes.snapshot(h,'zettlr')}
            kept = homes.Kept(home,root/'copies/test')
            local.save(root/'before.json',inventory(home))
            local.save(root/'ready.json',{})
            d = data()
            guard = local.QuietGuard()
            guard()
            cutoff = guard.safe_until
            d['pieces'] = [dict(launches={'zettlr':[[cutoff-1000,cutoff+local.LATE]]},containers={},
                                backup='test',backup_hash=homes.verify(kept.folder/'hashes.json'))]
            with self.assertRaises(SystemExit):
                local.defer(root,d,guard)
            prefs.write_text('late')
            saved = (root/'local.json').read_bytes()
            binding = local.load(root/'piece-active')
            with patch.object(homes,'state',side_effect=inventory):
                for _ in range(2):
                    with self.assertRaisesRegex(SystemExit,'com.zettlr.app.plist'):
                        local.resume_cleanup(root,home,local.load(root/'local.json'),root/'copies')
                    self.assertEqual(prefs.read_text(),'late')
                    self.assertEqual((root/'local.json').read_bytes(),saved)
                    self.assertEqual(local.binding(root),binding)
                prefs.write_text('original')
                stamp = local.load(root/'before.json')['zettlr'][str(prefs)][2]
                os.utime(prefs,ns=(stamp,stamp))
                local.resume_cleanup(root,home,local.load(root/'local.json'),root/'copies')
                self.assertFalse((root/'piece-active').exists())
                self.assertFalse((root/'cleanup-review.json').exists())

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

    def test_safety_stop(self):
        for reason in ('dialog','system prompt','opened private file'):
            d = data()
            def measure(a,k,m,after):
                if a=='ours' and k=='five' and m=='memory' and d['complete_through']==9:
                    return dict(outcome=reason)
                return value()
            local.collect(d,measure,lambda:None)
            steps.validate(d,'open-2',10,announce=False)
            stats = local.summarize(d)
            self.assertIn('word_ms',stats['five']['ours'])
            self.assertNotIn('memory_mb',stats['five']['ours'])
            self.assertIn('memory_mb',stats['small']['ours'])

    def test_same_executable(self):
        d = data(True)
        def launch(a,k,m,after):
            if a=='vscode' and m=='scroll':
                return dict(outcome='dialog',why='opened a private file')
            return value()
        local.collect(d,launch,lambda:None)
        stop = next(i for i,r in enumerate(d['runs']) if r['outcome']=='dialog')
        self.assertFalse(any(r['app'].startswith('vscode') for r in d['runs'][stop+1:]))
        steps.validate(d,'scroll',10,announce=False)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            local.save(root/'ready.json',dict(recipe='made up',commit='test'))
            local.save(root/'scroll.json',d)
            steps.mark(root,'scroll',10)
            next_set = data(True)
            local.apply_safety_stops(root,next_set)
            self.assertEqual(set(next_set['left_out']),{'vscode','vscode-source'})

    def test_order_by_measurement(self):
        for scroll in (True,False):
            d = data(scroll)
            failed = 'scroll' if scroll else 'word'
            def measure(a,k,m,after):
                if a=='ours' and k=='five' and m==failed:
                    return dict(outcome='wheel schedule missed' if scroll else 'no word')
                return value()
            local.collect(d,measure,lambda:None)
            order = [key for key in d['order'] if key[0] and key[1]=='five']
            self.assertFalse(any(a=='ours' and m==failed for _,_,a,m in order))
            for mode in set(key[-1] for key in order):
                apps = [a for a in d['apps'] if a!='ours' or mode!=failed]
                for n in range(1,11):
                    self.assertEqual([a for i,_,a,m in order if i==n and m==mode],local.rounds.order(apps,n,1))
            steps.validate(d,'scroll' if scroll else 'open-2',10,announce=False)

    def test_one_vs_view(self):
        for missing in ('vscode','vscode-source'):
            for ours in (100,400):
                with self.subTest(missing=missing,ours=ours):
                    d = data()
                    d['apps'] = data(True)['apps']
                    del d['apps']['macdown']
                    d['skipped']['typing'] = dict.fromkeys(d['apps'],'not part of this set')
                    def measure(a,k,m,after):
                        if a==missing and m=='word':
                            return dict(outcome='no word')
                        return value(ours if a=='ours' else 200)
                    local.collect(d,measure,lambda:None)
                    steps.validate(d,'open-1',10,announce=False)
                    d['summary']=local.summarize(d)
                    row = next(r for r in report.score([d])['verdicts'] if r['view']=='ours' and r['app']=='vscode'
                               and r['metric']=='word_ms' and r['kind']=='small')
                    self.assertEqual(row['verdict'],'loss' if ours==400 else 'no result')

    def test_shared_losses(self):
        for at in (3,4,10):
            for ours in (100,400):
                d = data()
                def measure(a,k,m,after):
                    if a=='macdown' and k=='small' and m=='word' and d['complete_through']==at-1:
                        return dict(outcome='window changed')
                    return value(ours if a=='ours' else 200)
                local.collect(d,measure,lambda:None)
                steps.validate(d,'open-2',10,announce=False)
                d['summary']=local.summarize(d)
                self.assertIn('memory_mb', d['summary']['small']['macdown'])
                verdict = next(r for r in report.score([d])['verdicts'] if r['view']=='ours'
                               and r['metric']=='word_ms' and r['kind']=='small')
                loss = at>=4 and ours==400
                self.assertEqual(verdict['verdict'],'loss' if loss else 'no result')
                self.assertIn('window changed',verdict['reason'])
                self.assertIn(str(ours),verdict['reason'])
                self.assertIn('200',verdict['reason'])
                if loss: self.assertIn(f'loss (from {at-1} rounds)',report.local_table(d))

    def test_randomized(self):
        seed = 172903
        rng = random.Random(seed)
        cells = [('small','word'),('small','memory'),('five','word'),('five','memory'),('five','scroll')]
        targets = ['ours','ours-source','macdown','vscode','vscode-source']
        failures = ['before','during','three','capture timeout','incomplete process list','no word',
                    'heading missing after footprint','editor lost focus','window changed','covered',
                    'dialog','system prompt','opened private file']
        cases = list(itertools.product(cells,targets,range(11),failures))
        rng.shuffle(cases)
        # Fast, deterministic counterexamples for the mutation checks below.
        cases[:0] = [(cells[0],'ours',1,'capture timeout'),(cells[0],'ours',1,'incomplete process list'),
                     (cells[0],'macdown',5,'window changed'),(cells[0],'vscode-source',0,'no word')]
        for case,((kind,mode),target,at,failure) in enumerate(cases):
            scroll = mode=='scroll'
            d = data(scroll)
            name = 'scroll' if scroll else 'open-2'
            if not scroll and target.startswith('vscode'):
                name = 'open-1'
                d['apps'] = data(True)['apps']
                del d['apps']['macdown']
                d['skipped']['typing'] = dict.fromkeys(d['apps'],'not part of this set')
            base = {a:rng.choice([80,180,300,420]) for a in d['apps']}
            jitter = [rng.randint(-10,10) for _ in range(11)]
            repeat = rng.choice([1,590]) if scroll else rng.choice([1,3000])
            if case<4:
                base.update(ours=400,macdown=100,vscode=100)
                jitter = [0]*11
                repeat = 100
            def truth(a,n):
                if case<2 and a=='ours' and n==at:
                    return 1500
                return base[a]+jitter[n]
            stop = rng.randrange(1,65)
            retries = {'before':1,'during':2,'three':3}.get(failure,0)
            safety = failure in ('dialog','system prompt','opened private file')
            terminal = failure not in ('before','during','capture timeout','incomplete process list')
            calls = attempt = 0
            def start(a,k,m,after):
                nonlocal calls,attempt
                calls += 1
                if calls==stop:
                    raise local.Pause('time limit')
                n = d['complete_through']+1
                if (a,k,m,n)!=(target,kind,mode,at):
                    return value(truth(a,n))
                attempt += 1
                if attempt<=retries:
                    return dict(outcome='recorder did not start' if failure=='before' else
                                'wheel schedule missed' if scroll else 'capture timeout')
                if attempt>1:
                    return value(repeat)
                if not terminal:
                    return dict(value(truth(a,n)),outcome=failure)
                if failure=='covered':
                    return dict(outcome='ok',covered=True)
                if failure=='heading missing after footprint':
                    return dict(outcome='no word',why=failure)
                return dict(outcome=failure)

            try:
                for _ in range(2):
                    try:
                        local.collect(d,start,lambda:None)
                        break
                    except local.Pause as error:
                        self.assertEqual(str(error),'time limit')
                        if d['complete_through']<at:
                            attempt = 0
                self.assertEqual(d['complete_through'],10)
                # Reconstruct the expected observations without consulting the collector's
                # exclusions. A new value on an unnecessary repeat must fail even on ties.
                observations = {}
                for row in d['runs']:
                    n,k,a,m = outcomes.key(row)
                    hit = (a,k,m,n)==(target,kind,mode,at)
                    if hit and terminal:
                        self.assertTrue(row['outcome']!='ok' or row.get('covered'))
                        continue
                    expected = repeat if hit and retries else truth(a,n)
                    self.assertEqual(row['word_ms'],expected,'replaced measured value')
                    if n:
                        observations.setdefault((a,k,m),{})[n] = expected
                for a in d['apps']:
                    for k,m in (cells[-1:] if scroll else cells[:-1]):
                        count = len(observations.get((a,k,m),{}))
                        if a==target and (k,m)==(kind,mode) and terminal:
                            self.assertEqual(count,max(0,at-1))
                        elif safety and a.removesuffix('-source')==target.removesuffix('-source'):
                            self.assertIn(count,(max(0,at-1),at))
                        else:
                            self.assertEqual(count,10,'unrelated result disappeared')
                steps.validate(d,name,10,announce=False)
                d['summary'] = local.summarize(d)
                scores = report.score([d])['verdicts']
                self.assertTrue(scores)
                for result in scores:
                    metric = result['metric']
                    if metric in report.SIZES:
                        continue
                    m = {'word_ms':'word','memory_mb':'memory'}.get(metric,'scroll')
                    k,view,rival = result['kind'],result['view'],result['app']
                    left = observations.get((view,k,m),{})
                    def expected_vs(other):
                        right = observations.get((other,k,m),{})
                        shared = left.keys() & right.keys()
                        if len(shared)<3:
                            return 'no result'
                        x,y = [[v[i] for i in shared] for v in (left,right)]
                        a,b = statistics.median(x),statistics.median(y)
                        absolute = {'word_ms':50,'memory_mb':20,'standstill_ms':50,'still_share':30}[metric]
                        ratio = 0 if scroll else .2
                        if a-b>=max(absolute,ratio*a):
                            return 'loss'
                        if len(shared)<10:
                            return 'no result'
                        if b-a>=max(absolute,ratio*b) and max(x)<min(y):
                            return 'win'
                        return 'tie'
                    choices = ('vscode','vscode-source') if rival=='vscode' else (rival,)
                    expected = min(map(expected_vs,choices),key=('loss','no result','tie','win').index)
                    self.assertEqual(result['verdict'],expected,(view,rival,k,metric))
            except Exception as error:
                self.fail(f'seed {seed} case {case} {target} {kind} {mode} round {at} {failure} stop {stop}: {error}')
        print(f'{len(cases)} generated comparisons passed, seed {seed}')

    def test_mutations(self):
        mutations = [
            ('local.py','if failure and (outcomes.measured(row)',f"if failure and failure!='{fault}' and (outcomes.measured(row)",i)
            for i,fault in enumerate(('capture timeout','incomplete process list'))]
        mutations += [
            ('report.py',"if shared['loss']:","if False and shared['loss']:",2),
            ('report.py',"('loss','no result','tie','win')","('no result','loss','tie','win')",3)]
        for module,old,new,case in mutations:
            with self.subTest(fault=case),tempfile.TemporaryDirectory() as tmp:
                for source in Path(lib.HERE).glob('*.py'):
                    shutil.copyfile(source,Path(tmp)/source.name)
                path = Path(tmp)/module
                source = path.read_text()
                self.assertEqual(source.count(old),1)
                path.write_text(source.replace(old,new))
                test = subprocess.run([sys.executable,'-B','-m','unittest','check_faults.Faults.test_randomized'],
                                      cwd=tmp,text=True,capture_output=True,timeout=60)
                self.assertNotEqual(test.returncode,0)
                self.assertIn(f'seed 172903 case {case} ',test.stderr,test.stderr[-700:])
                print('Caught planted fault',case,new)

    def test_decimal(self):
        narrow = report.spread([199.99,200.01000000000002])
        self.assertEqual(report.verdict('word_ms',narrow,report.spread([250])),'tie')
        self.assertEqual(report.verdict('word_ms',report.spread([256.2]*5+[256.4]*5),report.spread([205.04]*10)),'loss')


if __name__ == '__main__':
    unittest.main()
