"""Synthetic profiles and process doubles only. No screen, real home or downloads."""
import json
import os
from pathlib import Path
import plistlib
import struct
import subprocess
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

import diary
import homes
import lib
import local
import prepare
import rounds
import report
import steps


def recents(*paths):
    """A list of recent documents the way macOS archives it, with a bare bookmark per path."""
    U = plistlib.UID
    objects = ['$null']
    def add(value):
        objects.append(value)
        return U(len(objects)-1)
    def table(**fields):
        return add({'NS.keys':[add(k) for k in fields], 'NS.objects':list(fields.values())})
    items = [table(uuid=add('id '+p), Bookmark=add(b'book'+b''.join(struct.pack('<II',len(x),0x101)+x.encode() for x in Path(p).parts[1:])),
                   visibility=add(0)) for p in paths]
    root = table(items=add({'NS.objects':items}), properties=add({'NS.keys':[],'NS.objects':[]}))
    return plistlib.dumps({'$version':100000,'$archiver':'NSKeyedArchiver','$top':{'root':root},'$objects':objects},
                          fmt=plistlib.FMT_BINARY)


class Local(unittest.TestCase):
    def test_planned_order(self):
        apps = ['ours', 'macdown', 'ours-source']
        data = dict(apps=lib.APPS, runs=[], left_out={a:'away' for a in lib.APPS if a not in apps},
                    missing={'small': {}, 'five': {}}, skipped={'typing': {}, 'scroll': {}}, scroll=False, part='open')
        saved = []
        def measure(*args):
            self.assertTrue(saved)
            return dict(outcome='ok', word_ms=1)
        local.collect(data, measure, lambda: saved.append(data['order']))
        self.assertEqual(saved[0], [list(key) for key in local.plan(apps, False, 'open')])
        self.assertEqual(saved[0], [[r[k] for k in ('round','kind','app','mode')] for r in data['runs']])

    def test_whole_set_after_dropouts(self):
        for part in ('open','scroll'):
            with self.subTest(part=part), tempfile.TemporaryDirectory() as tmp:
                apps = ['ours','ours-source','vscode','vscode-source','markedit','zettlr','obsidian']
                if part == 'scroll':
                    apps.append('macdown')
                d = dict(part=part, apps=apps, runs=[], left_out={}, missing={'small':{},'five':{}},
                         skipped={'scroll':{},'typing':{}}, scroll=part=='scroll', calibrated=True, rounds=10)
                path = Path(tmp)/'local.json'
                def save():
                    local.save(path,d)
                def measure(app,kind,mode,after):
                    if not d['runs']:
                        self.assertEqual({x[0] for x in local.load(path)['order']},{0})
                    launch = 'scroll' if part=='scroll' else 'word'
                    number = sum(r['app']==app and r['kind']==kind and r['mode']==launch for r in d['runs'])
                    if mode==launch and kind=='five':
                        if app=='markedit' or (app=='zettlr' and number==4):
                            if part=='scroll':
                                return dict(outcome='not scrolled',why='no movement')
                            return dict(outcome='no word')
                    if mode==launch and number==1 and not any(r['round'] for r in d['runs']):
                        self.assertEqual(local.load(path)['order'],d['order'])
                        self.assertEqual(d['order'][-1][0],10)
                    return dict(outcome='ok',word_ms=20,scroll_from_line=3,scroll_to_line=8,scroll_distance_lines=5)
                def stop(*args):
                    if sum(r['round']==6 for r in d['runs']) == 3:
                        raise local.Pause()
                    return measure(*args)
                with self.assertRaises(local.Pause):
                    local.collect(d,stop,save)
                d = local.load(path)
                self.assertEqual(d['complete_through'],5)
                saved = list(d['order'])
                with patch.object(rounds,'order',side_effect=AssertionError('planned twice')):
                    local.collect(d,measure,save)
                self.assertEqual(d['order'],saved)
                self.assertEqual([len(batch) for batch in d['stopped_rounds']],[3])
                active = [a for a in apps if a!='markedit']
                for i in range(1,11):
                    planned = [a for n,k,a,m in saved if n==i and k=='five' and m in ('word','scroll')]
                    self.assertEqual(planned,rounds.order(active,i,1))
                    seen = [r['app'] for r in d['runs'] if r['round']==i and r['kind']=='five' and r['mode'] in ('word','scroll')]
                    self.assertEqual(seen,[a for a in planned if a!='zettlr' or i<=4])
                steps.validate(d, 'scroll' if part=='scroll' else 'open-1', 10)
                self.assertEqual(sum(d['positions']['five']['zettlr']),4)
                self.assertEqual(sum(d['positions']['five']['ours']),10)
                if part=='open':
                    self.assertEqual(sum(d['positions']['small']['markedit']),10)
                else:
                    self.assertNotIn('small',d['positions'])

    def test_scroll_pieces(self):
        apps = ['ours','ours-source','vscode','vscode-source','markedit','zettlr','obsidian','macdown']
        d = dict(part='scroll',apps={a:{'name':a} for a in apps},runs=[],left_out={},missing={'small':{},'five':{}},
                 skipped={'scroll':{},'typing':{}},scroll=True,calibrations=[],rounds=10)
        pieces = [dict(outcome='ok',screen_hz=120,hz=120,refreshes=600,still_share=0,draw_misses=0,capture_misses=0)]
        pieces += [dict(outcome='recorder missed at least 2%')]*3 + pieces
        failures = ['capture failed']
        def measure(app,kind,mode,after):
            if mode=='calibrate':
                return pieces.pop(0)
            if len(d['calibrations'])==1 and d.get('complete_through')==2:
                raise local.Pause()
            if app=='ours' and d.get('complete_through')==1 and failures:
                return dict(outcome='not scrolled',why=failures.pop())
            if app=='ours-source' and d.get('complete_through')==3:
                return dict(outcome='not scrolled',why='no verified downward movement')
            return dict(outcome='ok',word_ms=1,scroll_from_line=3,scroll_to_line=13,scroll_distance_lines=10,
                        still_share=.02,standstill_ms=12,empty_share=0)
        with tempfile.TemporaryDirectory() as tmp, patch.object(local.time,'sleep'):
            path = Path(tmp)/'local.json'
            def save():
                local.save(path,d)
            with self.assertRaises(local.Pause):
                local.collect(d,measure,save)
            d = local.load(path)
            prior = list(d['runs'])
            self.assertEqual(len(prior),32)
            local.collect(d,measure,save)
            d = local.load(path)
            self.assertEqual((d['complete_through'],d['runs'],d['scroll'],d['calibrated']),(2,prior,True,False))
            local.collect(d,measure,save)
            self.assertEqual(d['runs'][:32],prior)
            self.assertEqual([r['round'] for r in d['failed_tries']],[2])
            self.assertEqual(d['skipped']['scroll'],{'ours-source':'no verified downward movement'})
            steps.validate(d,'scroll',10)
            self.assertEqual(len(d['calibrations']),5)
            d['summary'] = local.summarize(d)
            scores = report.score([d])['verdicts']
            self.assertEqual({r['verdict'] for r in scores if r['view']=='ours-source'},{'no result'})
            self.assertEqual({r['verdict'] for r in scores if r['view']=='ours'},{'tie'})

    def test_calibration_after_warmup(self):
        d = dict(part='scroll',apps=lib.APPS,runs=[],left_out={},missing={'small':{},'five':{}},
                 skipped={'scroll':{},'typing':{}},scroll=True,calibrations=[],rounds=10)
        def measure(app,kind,mode,after):
            if mode=='calibrate':
                if d['calibrations']:
                    return dict(outcome='recorder missed at least 2%')
                return dict(outcome='ok',screen_hz=120,hz=120,refreshes=600,still_share=0,draw_misses=0,capture_misses=0)
            if d.get('complete_through')==0:
                raise local.Pause()
            return dict(outcome='ok',word_ms=1,scroll_from_line=3,scroll_to_line=13,scroll_distance_lines=10)
        with self.assertRaises(local.Pause):
            local.collect(d,measure,lambda:None)
        with patch.object(local.time,'sleep'):
            for i in range(3):
                local.collect(d,measure,lambda:None)
                self.assertEqual(d['scroll'],i<2)
        self.assertFalse(d['scroll'])
        self.assertEqual(d['complete_through'],10)
        self.assertTrue(all(r['round']==0 for r in d['runs']))
        steps.validate(d,'scroll',10,announce=False)

    def test_clock(self):
        """A clock fixed beforehand ends a set after a whole round, the same one for every app."""
        for whole in (4,5,8):
            with self.subTest(whole=whole), patch.object(rounds,'ROUNDS',10), patch.object(report,'ROUNDS',10):
                apps = ['ours','ours-source','macdown']
                d = dict(part='open',apps=apps,rounds=10,runs=[],left_out={},
                         missing={'small':{},'five':{}},skipped={'typing':dict.fromkeys(apps,'not part of this set'),'scroll':{}},scroll=False)
                starts = []
                def measure(app,kind,mode,after):
                    starts.append(app)
                    if len(starts) > 12*(whole+1)+5:
                        raise local.Pause('time limit')
                    return dict(outcome='ok',word_ms=20,window_ms=10,word_step_ms=1,latest_ms=20,earliest_ms=19,
                                memory_mb=9,cpu_ms_in_10s=1,settled=True,memory_readable=True,memory_ms=5,memory_check_ms=6)
                with self.assertRaises(local.Pause):
                    local.collect(d,measure,lambda:None)
                self.assertEqual(d['complete_through'],whole)
                if whole < 5:
                    with self.assertRaises(SystemExit):
                        local.close(d)
                    continue
                local.close(d)
                self.assertEqual((d['rounds'],d['planned_rounds'],d['complete_through']),(whole,10,whole))
                counts = {(a,k,m):sum(r['app']==a and r['kind']==k and r['mode']==m and r['round']>0 for r in d['runs'])
                          for a in apps for k in ('small','five') for m in ('word','memory')}
                self.assertEqual(set(counts.values()),{whole})
                self.assertEqual(len(d['stopped_rounds'][0]),5)
                steps.validate(d,'open-2',whole)
                with self.assertRaises(ValueError):
                    steps.validate(d,'open-2',10)
                self.assertEqual(d['summary']['small']['macdown']['memory_mb']['median'],9)

    def test_tool_faults(self):
        for app in ('ours','ours-source','macdown'):
            for attempts in (1,2,3):
                with self.subTest(app=app,attempts=attempts):
                    d = dict(part='open',apps=['ours','ours-source','macdown'],rounds=10,runs=[],left_out={},
                             missing={'small':{},'five':{}},skipped={'typing':{},'scroll':{}},scroll=False)
                    errors = ['incomplete process list']*attempts
                    def measure(a,kind,mode,after):
                        if a==app and mode=='memory' and errors:
                            return dict(outcome=errors.pop())
                        return dict(outcome='ok',word_ms=1)
                    local.collect(d,measure,lambda:None)
                    self.assertEqual(len(d.get('failed_tries',[])),attempts)
                    self.assertNotIn(app,d['left_out'])
                    failures = d.get('tool_failures',{}).get('small',{}).get('memory',{})
                    self.assertEqual(app in failures,attempts==3)
                    steps.validate(d,'open-2',10)
                    d['apps'] = {a:dict(name=a) for a in d['apps']}
                    self.assertEqual(report.repeated(d),
                                     [f'Failed attempt {i+1}\t{app}\tround 0\tsmall\tmemory\tincomplete process list' for i in range(attempts)])
                    d['stopped_tries'] = [[dict(d['failed_tries'][0],round=2)]]
                    self.assertIn('round 2',report.repeated(d)[-1])
                    if attempts==3:
                        self.assertIn('tool',failures[app])
                        self.assertIn('incomplete process list',failures[app])
                        before = list(d['runs'])
                        d['runs'].remove(next(r for r in before if r['app']==app))
                        with self.assertRaises(ValueError):
                            steps.validate(d,'open-2',10)
                        d['runs'] = before
                        d['failed_tries'].pop()
                        with self.assertRaises(ValueError):
                            steps.validate(d,'open-2',10)

    def test_scroll_proof(self):
        apps = ['ours','ours-source','vscode','vscode-source','markedit','zettlr','obsidian','macdown']
        def collect(fail):
            def measure(app,kind,mode,after):
                if app==fail and mode=='scroll':
                    return dict(outcome='not scrolled',why='same line')
                return dict(outcome='ok',word_ms=1,scroll_from_line=3,scroll_to_line=13,scroll_distance_lines=10,
                            still_share=.1,standstill_ms=1,empty_share=0)
            d = dict(part='scroll', apps=apps, runs=[], left_out={}, missing={'small':{},'five':{}},
                     skipped={'scroll':{},'typing':{}}, scroll=True, calibrated=True, rounds=10)
            local.collect(d,measure,lambda:None)
            return d
        with self.subTest('rival'):
            d = collect('vscode')
            with patch('builtins.print') as notice:
                steps.validate(d,'scroll',10)
                notice.assert_any_call('left out','vscode','five','same line')
            self.assertEqual(local.summarize(d)['five']['vscode'],{})
            self.assertEqual([r['round'] for r in d['runs'] if r['app']=='vscode'],[0,0])
            d['skipped']['scroll'].clear()
            with self.assertRaises(ValueError):
                steps.validate(d,'scroll',10)
        for app in ('ours','ours-source'):
            with self.subTest(app=app):
                d = collect(app)
                steps.validate(d,'scroll',10)
                self.assertEqual(local.summarize(d)['five'][app],{})
                self.assertEqual(d['skipped']['scroll'][app],'same line')
                d['skipped']['scroll'].clear()
                with self.assertRaises(ValueError):
                    steps.validate(d,'scroll',10)
        failed = dict(runs=[dict(app='ours',mode='scroll',kind='five',round=1,
                                 outcome='not scrolled',why='same line')],
                      complete_through=0,skipped={'scroll':{'ours':'same line'}},missing={'five':{}})
        local.drop_partial(failed)
        self.assertEqual(failed['skipped']['scroll'],{})
        self.assertEqual(failed['stopped_rounds'][0][0]['why'],'same line')
        for field,value in [('scroll_from_line',0),('scroll_to_line',14),('scroll_from_line',None)]:
            with self.subTest(field=field):
                d = collect(None)
                row = next(r for r in d['runs'] if r['mode']=='scroll')
                row[field] = value
                with self.assertRaises(ValueError):
                    steps.validate(d,'scroll',10)
        for distance in (None,0,-2):
            with self.subTest(distance=distance):
                d = collect(None)
                row = next(r for r in d['runs'] if r['mode']=='scroll')
                row['scroll_distance_lines'] = distance
                with self.assertRaises(ValueError):
                    steps.validate(d,'scroll',10)

    def test_draws_and_capture(self):
        draws = [(i, 1000+(i+.25)*1000/120) for i in range(600) if i != 45]
        row = dict(start_ms=1000, refreshes=600, hz=120, still_share=0, outcome='ok',
                   frame_ids=[i for i,_ in draws if i not in (54, 67)])
        rounds.check_control(row, draws)
        self.assertEqual((row['draw_misses'], row['capture_misses']), (1, 2))
        self.assertEqual(row['outcome'], 'ok')
        row['frame_ids'] = row['frame_ids'][9:]
        rounds.check_control(row, draws)
        self.assertNotEqual(row['outcome'], 'ok')

    def test_draws_at_the_edge(self):
        # Draws that tremble around the edge between two refreshes are all there, wherever the start fell.
        for part in range(8):
            draws = [(i, 1000+(i+part/8+(i%3-1)*.07)*1000/120) for i in range(-2, 603)]
            row = dict(start_ms=1000, outcome='ok', frame_ids=[i for i, _ in draws])
            rounds.check_control(row, draws)
            self.assertEqual((row['draw_misses'], row['capture_misses'], row['outcome']), (0, 0, 'ok'))

    def test_catchup_and_resume(self):
        draws = [(i,1000+(i+1.1 if i%20 == 0 else i+.5)*1000/120) for i in range(600)]
        row = dict(start_ms=1000, outcome='ok', frame_ids=list(range(600)))
        rounds.check_control(row, draws)
        self.assertEqual((row['draw_misses'],row['capture_misses']), (30,0))
        self.assertNotEqual(row['outcome'],'ok')
        d = dict(part='scroll', apps=['ours'], missing={'small':{},'five':{}}, left_out={},
                 skipped={'scroll':{}}, scroll=True, runs=[], calibrations=[])
        good = dict(outcome='ok', screen_hz=120,hz=120,refreshes=600,still_share=0,draw_misses=0,capture_misses=0)
        def measure(app, kind, mode, after):
            if mode == 'calibrate': return good
            if mode == 'scroll' and len(d['calibrations']) == 1: raise local.Pause()
            return dict(outcome='ok',word_ms=1)
        with self.assertRaises(local.Pause):
            local.collect(d,measure,lambda:None)
        local.collect(d,measure,lambda:None)
        self.assertEqual(len(d['calibrations']),2)

    def test_recorder_retry(self):
        good = dict(outcome='ok', hz=120, screen_hz=120, refreshes=600, still_share=11/600, draw_misses=0, capture_misses=11)
        bad = dict(good, still_share=.02)
        for attempts, ok in (([bad, good], True), ([bad]*3, False), ([dict(good, screen_hz=60)]*3, False)):
            data = dict(calibrations=[], apps=['ours'], skipped={'scroll':{}}, scroll=True)
            measure = Mock(side_effect=attempts)
            saved = []
            with patch.object(local.time, 'sleep') as sleep:
                local.calibrate(data, measure, lambda: saved.append(len(data['calibrations'])))
            self.assertEqual(data['scroll'], ok)
            self.assertEqual(len(data['calibrations']), len(attempts))
            self.assertEqual([c.args[0] for c in sleep.call_args_list], [20]*(len(attempts)-1))
            self.assertTrue(set(range(1,len(attempts)+1)).issubset(saved))
            self.assertEqual('ours' in data['skipped']['scroll'], not ok)

    def test_resume(self):
        apps = ['ours', 'markedit', 'zed']
        data = dict(apps=apps, runs=[], left_out={}, missing={'small': {}, 'five': {}},
                    skipped={'typing': {}, 'scroll': {}}, scroll=True)
        def measure(app, kind, mode, after):
            if mode != 'word':
                self.assertEqual(after, 100)
            return dict(outcome='ok', word_ms=100)
        def stop(*args):
            if len(data['runs']) == 5:
                raise local.Pause()
            return measure(*args)
        with self.assertRaises(local.Pause):
            local.collect(data, stop, lambda: None)
        self.assertEqual(data['complete_through'], -1)
        # A stopped round is measured again from its start, for every app, and its rows are kept apart.
        data['runs'][-1]['outcome'] = 'no window'
        data['missing']['small']['zed'] = 'no window'
        again = []
        local.collect(data, lambda *a: again.append(a) or measure(*a), lambda: None)
        self.assertEqual(data['complete_through'], 10)
        self.assertEqual(([len(p) for p in data['stopped_rounds']], len(again)), ([5], 11*6*len(apps)))
        self.assertEqual(data['missing']['small'], {})
        keys = [(r['round'], r['kind'], r['app'], r['mode']) for r in data['runs']]
        self.assertEqual(keys, list(local.plan(apps, True)))
        self.assertEqual(len(set(keys)), 11*6*len(apps))
        self.assertEqual([row[2] for row in keys[::18]][:3], apps)
        self.assertFalse(any(k[-1] == 'scroll' for k in local.plan(apps, False)))

    def test_stop_between_rounds(self):
        data = dict(apps=['ours'], runs=[], left_out={}, missing={'small': {}, 'five': {}},
                    skipped={'typing': {}, 'scroll': {}}, scroll=False, part='open')
        def stop(*args):
            if len(data['runs']) == 8:
                raise local.Pause()
            return dict(outcome='ok', word_ms=100)
        with self.assertRaises(local.Pause):
            local.collect(data, stop, lambda: None)
        self.assertEqual(data['complete_through'], 1)
        local.drop_partial(data)
        self.assertEqual((len(data['runs']), 'stopped_rounds' in data), (8, False))

    def test_windows_checked_elsewhere(self):
        """Only this step and scrolling can be left out, only with a reason, and the last summary names it."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            local.save(root/'ready.json',dict(recipe='same',commit='same'))
            with self.assertRaises((ValueError,OSError)):
                steps.mark(root,'windows')
            for name in ('open-1','open-2','diary'):
                with self.assertRaises((ValueError,OSError)):
                    steps.mark(root,name,omitted='checked elsewhere')
            with self.assertRaises((ValueError,OSError)):
                steps.mark(root,'scroll')
            steps.mark(root,'scroll',omitted='not run, no time left')
            steps.mark(root,'windows',omitted='checked elsewhere')
            steps.verify(root)
            self.assertEqual(local.load(root/'steps/windows')['omitted'],'checked elsewhere')
            with self.assertRaises(ValueError):
                steps.verify(root,final=True)  # the measured sets are still missing
            marker = local.load(root/'steps/windows')
            local.save(root/'steps/windows',dict(marker,commit='other'))
            with self.assertRaises(ValueError):
                steps.verify(root)

    def test_step_receipts_and_complete_sets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('a','b'):
                d = root/name
                (d/'steps').mkdir(parents=True)
                local.save(d/'ready.json',dict(recipe='same',commit='same'))
                (d/'steps/version').touch()
                (d/'steps/before').touch()
                steps.start_windows(d,'test',b'metal window\n')
                (d/'steps/windows.done').write_text('metal window\n')
            steps.mark(root/'a','windows')
            marker = root/'a/steps/windows'
            (root/'b/steps/windows').write_bytes(marker.read_bytes())
            with self.assertRaises(ValueError):
                steps.verify(root/'b')
            local.save(root/'a/ready.json',dict(recipe='new',commit='same'))
            with self.assertRaises(ValueError):
                steps.verify(root/'a')
        apps = ['ours','ours-source','macdown']
        rows = [dict(round=i,kind=k,app=a,mode=m,outcome='ok') for i,k,a,m in local.plan(apps,False,'open')]
        d = dict(part='open',runs=rows,rounds=10,complete_through=10,left_out={},missing={'small':{},'five':{}})
        steps.validate(d,'open-2',10)
        rows.remove(next(r for r in rows if r['app']=='macdown' and r['mode']=='memory' and r['kind']=='five'))
        with self.assertRaises(ValueError):
            steps.validate(d,'open-2',10)
        d['missing']['five']['macdown'] = 'no word'
        with self.assertRaises(ValueError):  # A reason alone cannot excuse a missing row.
            steps.validate(d,'open-2',10)
        d['missing']['five'].clear()
        rows[:] = [r for r in rows if (r['app'],r['kind'],r['mode'])!=('macdown','five','memory')]
        rows.append(dict(app='macdown',kind='five',mode='memory',round=0,outcome='no word'))
        d['endings'] = [local.outcomes.ending(rows[-1])]
        steps.validate(d,'open-2',10)
        rows.append(rows[0])
        with self.assertRaises(ValueError):
            steps.validate(d,'open-2',10)

    def test_parts(self):
        apps = ['ours', 'markedit']
        for part, count, modes in (('open', 11*4*2, {'word', 'memory'}), ('scroll', 12*2, {'word', 'scroll'})):
            data = dict(apps=apps, runs=[], left_out={}, missing={'small': {}, 'five': {}}, part=part, scroll=part == 'scroll',
                        skipped={m: {} if part == m else dict.fromkeys(apps, 'x') for m in ('typing', 'scroll')})
            local.collect(data, lambda *a: dict(outcome='ok', window_ms=1, word_ms=10, word_step_ms=1, first_picture_ms=1, memory_mb=1, cpu_ms_in_10s=1,
                                                still_share=.1, standstill_ms=5, empty_share=0), lambda: None)
            self.assertEqual((len(data['runs']), {r['mode'] for r in data['runs']}), (count, modes))
            result = local.summarize(data)
            for app in apps:
                self.assertEqual('memory_mb' in result['five'][app], part == 'open')
                self.assertEqual('still_share' in result['five'][app], part == 'scroll')
            data['left_out']['markedit'] = 'dialog'
            self.assertEqual(local.summarize(data)['five']['markedit'], {})

    def test_typing_again(self):
        def data():
            return dict(apps=['ours'], runs=[], left_out={}, missing={'small': {}, 'five': {}},
                        skipped={'typing': {}, 'scroll': {}}, scroll=False)
        def measure(app, kind, mode, after):
            if mode == 'typing':
                tries.append(1)
                if len(tries) in bad:
                    return dict(outcome='editor lost focus')
            return dict(outcome='ok', word_ms=10)
        for bad, failed, skipped in (((2, 3), 2, {}), ((1, 2, 3), 3, {'ours': 'editor lost focus'})):
            tries, d = [], data()
            local.collect(d, measure, lambda: None)
            self.assertEqual(d['skipped']['typing'], skipped)
            # The last failure of a skipped app is an ordinary row.
            self.assertEqual(len(d['failed_tries']), min(failed, 2))

    def test_summary(self):
        data = dict(apps=['ours'], runs=[], left_out={}, missing={'small': {}, 'five': {}},
                    skipped={'typing': {}, 'scroll': {}}, scroll=True)
        def measure(app, kind, mode, after):
            return dict(outcome='ok', word_ms=10, word_step_ms=5, window_ms=4, memory_mb=7, cpu_ms_in_10s=0,
                        letters=[dict(key_ms=10, step_ms=8)]*60, still_share=.1, empty_share=0, standstill_ms=40)
        local.collect(data, measure, lambda: None)
        self.assertEqual(local.summarize(data)['five']['ours']['still_share']['median'], .1)
        data['scroll'] = False
        self.assertNotIn('still_share', local.summarize(data)['five']['ours'])
        data['complete_through'] = 9
        self.assertEqual(local.summarize(data), {})

    def test_guard(self):
        with patch.object(subprocess, 'run', return_value=Mock(returncode=1)) as call:
            with self.assertRaises(local.Pause):
                local.quiet(float('inf'))
            self.assertEqual(call.call_args.args[0], [local.QUIET])
        with tempfile.TemporaryDirectory() as d, patch.object(lib, 'RUN', d), patch.object(rounds, 'RUN', d), \
                patch.object(subprocess, 'Popen') as start, patch.object(rounds.os, 'killpg'):
            guard = Mock(side_effect=local.Pause)
            with self.assertRaises(local.Pause):
                rounds.launch('ours', 'five', 'scroll', 80, 'picture', 'test', guard)
            start.assert_not_called()
            guard.side_effect = [None, local.Pause()]
            proc = start.return_value
            proc.communicate.side_effect = subprocess.TimeoutExpired('test', .55)
            proc.poll.return_value = None
            with self.assertRaises(local.Pause):
                rounds.launch('ours', 'five', 'scroll', 80, 'picture', 'test', guard)
            proc.terminate.assert_called_once()
            self.assertLessEqual(proc.communicate.call_args.kwargs['timeout'], .7)
            self.assertIn('--scroll', start.call_args.args[0])
            guard.side_effect = [None, local.Pause()]
            received = []
            proc.communicate.side_effect = [subprocess.TimeoutExpired('test', .55),
                                            ('{"app_start_ns":100,"app_end_ns":300}',None)]
            with self.assertRaises(local.Pause):
                rounds.launch('ours', 'five', 'scroll', 80, 'picture', 'test', guard, on_exit=received.append)
            self.assertEqual(received,[{'app_start_ns':100,'app_end_ns':300}])
            self.assertFalse(Path(lib.home('ours')).exists())

    def test_private(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d).resolve()
            for name in homes.PRIVATE:
                path = home/name
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_text('stand-in')
            with patch.object(homes, 'verify', side_effect=AssertionError):
                for app in homes.IDS:
                    homes.snapshot(home, app)

    def test_owner_trees(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(subprocess, 'check_output', return_value='default'):
            home = Path(tmp).resolve()
            code = 'Library/Application Support/Code'
            folders = {home/n for app in homes.IDS for n in homes.roots(app)
                       if not n.endswith(('.plist', '.sfl4', '.binarycookies'))}
            for folder in folders:
                folder.mkdir(parents=True, exist_ok=True)
                (folder/'mine').write_text('owner')
            with patch.object(homes, 'verify', side_effect=AssertionError('opened a private file')):
                before = homes.state(home)
                start = time.time_ns()
                for folder in folders:
                    (folder/'new').write_text('still mine')
                after = homes.state(home)
                spans = {a:[(start,time.time_ns())] for a in homes.IDS}
                homes.clean_piece(home,before,after,spans,guard=self.fail)
            self.assertIn(code, homes.PRIVATE)
            self.assertNotEqual(before['private'][code], after['private'][code])
            self.assertTrue(all((folder/'new').exists() for folder in folders))

    def test_private_proof(self):
        code = 'Library/Application Support/Code/User/settings.json'
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            self.assertEqual(homes.private_files([str(home/code)],home,home/'run'),[str(home/code)])
            (home/'Library/Caches/Code').mkdir(parents=True)
            for name in (code,'Library/Caches/Code/new'):
                self.assertTrue(local.unsafe_proof(home, dict(changed=[name]), set()))
            # A folder our own runs left behind doesn't count as the owner's. One beside it does.
            left = 'Library/Containers/app.cyan.markedit'
            for name in (left, 'Library/Containers/com.zettlr.app'):
                (home/name/'Data').mkdir(parents=True)
                self.assertEqual(local.unsafe_proof(home, dict(changed=[name+'/Data']), set()), name != left)
            owners = homes.owner_roots(home, set())
            self.assertIn('Library/Containers/com.zettlr.app', owners)
            self.assertEqual(homes.private_files([str(home/'Library/Caches/Code')],home,home/'run',owners),[])
            self.assertNotIn(left, owners)
            self.assertEqual(homes.private_files([str(home/left/'Data/x')],home,home/'run',owners),[])
            self.assertEqual(len(homes.private_files([str(home/'Library/Caches/Code/x')],home,home/'run',owners)),1)

    def test_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d).resolve()
            folder = home/'Library/Caches/dev.zed.Zed'
            folder.mkdir(parents=True)
            old, new = folder/'old', folder/'new'
            old.write_text('old')
            before = {'zed': homes.snapshot(home, 'zed')}
            start = time.time_ns()
            new.write_text('new')
            intervals = [(start,time.time_ns())]
            after = {'zed': homes.snapshot(home, 'zed')}
            homes.remove_new(home, 'zed', {}, after,guard=lambda:None)
            self.assertTrue(new.exists())
            homes.remove_new(home, 'zed', before, after,guard=lambda:None)
            self.assertTrue(new.exists())
            homes.remove_new(home, 'zed', before, after, intervals,guard=lambda:None)
            self.assertTrue(old.exists())
            self.assertEqual(new.read_text(), 'new')
            # A new root and its contents can still be removed together.
            folder = home/'Library/Caches/Zed'
            start = time.time_ns()
            folder.mkdir()
            new = folder/'new'
            new.write_text('new')
            intervals = [(start,time.time_ns())]
            after = {'zed': homes.snapshot(home, 'zed')}
            homes.remove_new(home, 'zed', before, after, intervals,guard=lambda:None)
            self.assertFalse(new.exists())
            self.assertFalse(folder.exists())
            start = time.time_ns()
            folder.mkdir()
            new.write_text('new')
            intervals = [(start,time.time_ns())]
            after = {'zed': homes.snapshot(home, 'zed')}
            old.write_text('later')
            late = folder/'later'
            late.write_text('late')
            homes.remove_new(home, 'zed', {'zed': {}}, after, intervals,guard=lambda:None)
            self.assertTrue(old.exists() and late.exists())
            self.assertFalse(new.exists())
            self.assertTrue(folder.exists())

    def test_cleanup_requires_quiet(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            home = root/'home'
            path = home/homes.RECENT_ALL
            path.parent.mkdir(parents=True)
            path.write_text('baseline')
            kept = homes.Kept(home, root/'back')
            guard = local.QuietGuard()
            start = time.time_ns()
            path.write_text('owner')
            interval = (start,time.time_ns()+local.LATE)
            with patch.object(local,'quiet',side_effect=local.Pause('input')):
                with self.assertRaises(local.UnsafeCleanup):
                    kept.restore(0,app='zettlr',interval=interval,guard=guard)
            self.assertEqual(path.read_text(),'owner')
            bundle = root/'A.app'
            bundle.mkdir()
            new = home/'Library/Caches/com.zettlr.app'
            new.mkdir(parents=True)
            state = {'zettlr':homes.snapshot(home,'zettlr')}
            with patch.object(local,'quiet',return_value=99999), patch.object(subprocess,'run') as run:
                with self.assertRaises(local.UnsafeCleanup):
                    homes.withdraw(bundle,root=root,guard=guard)
                with self.assertRaises(local.UnsafeCleanup):
                    homes.clean_piece(home,{'zettlr':{}},state,{'zettlr':[interval]},guard=guard)
                run.assert_not_called()
                self.assertTrue(new.exists())
                guard = local.QuietGuard()
                with patch.object(time,'time_ns',return_value=time.time_ns()+3_000_000_000):
                    with self.assertRaises(local.UnsafeCleanup): guard()
                guard = local.QuietGuard()
                with self.assertRaises(local.UnsafeCleanup):
                    guard.interval(dict(app_start_ns=guard.wall,app_end_ns=guard.wall+5_000_000_000,app_runtime_ns=100))
                guard = local.QuietGuard()
                with patch.object(local,'quiet',return_value=901), patch.object(time,'time_ns',return_value=guard.wall+920_000_000_000), patch.object(time,'monotonic_ns',return_value=guard.mono+920_000_000_000):
                    with self.assertRaises(local.UnsafeCleanup): guard()

    def test_receipt_is_bounded(self):
        with patch.object(local, 'quiet',return_value=5000):
            guard = local.QuietGuard()
            end = guard.wall + 6_000_000_000
            with patch.object(time,'time_ns',return_value=end),patch.object(time,'monotonic_ns',return_value=guard.mono+6_000_000_000):
                row = dict(app_start_ns=guard.wall,app_end_ns=end,app_runtime_ns=6_000_000_000)
                self.assertEqual(guard.interval(row),[guard.wall,end+8_000_000_000])
                with self.assertRaises(local.UnsafeCleanup):
                    guard.interval(dict(row,app_runtime_ns=3_000_000_000))

    def test_service_retry_does_not_extend_delete_interval(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(lib,'RUN',str(Path(tmp).resolve()/'run')):
            home = Path(tmp).resolve()/'home'
            recent = home/homes.RECENT_ALL
            other = home/'Library/Preferences/md.obsidian.plist'
            for file in (recent,other):
                file.parent.mkdir(parents=True,exist_ok=True)
                file.write_text('baseline')
            baseline = recents()
            recent.write_bytes(baseline)
            kept = homes.Kept(home,home.parent/'back')
            end = time.time_ns()-20_000_000_000
            interval = [end-1_000_000_000,end+local.LATE]
            for file in (recent,other): file.write_text('late')
            recent.write_bytes(recents(lib.RUN+'/test.md'))
            # A retry can occur much later, but the write must be inside the interval.
            for file in (recent,other): os.utime(file, ns=(end+3_000_000_000,)*2)
            guard = Mock()
            launches = {'zettlr':[interval]}
            with patch.object(time,'sleep'), patch('builtins.print') as notice:
                kept.retry(launches,guard)
                self.assertTrue(notice.called)
            self.assertEqual(recent.read_bytes(),baseline)
            self.assertEqual(other.read_text(),'late')
            self.assertEqual(guard.call_count,2)  # Recheck after reading entries.
            self.assertEqual(launches['zettlr'][0][1],end+8_000_000_000)
            new = home/'Library/Caches/com.zettlr.app'
            new.mkdir(parents=True)
            homes.clean_piece(home,{'zettlr':{}},{'zettlr':homes.snapshot(home,'zettlr')},launches,guard=guard)
            self.assertTrue(new.exists())

    def test_settings_files_come_and_go(self):
        # Every app rewrites its settings as a new file. Put back, or taken away where there was none, nothing differs.
        for app in ('obsidian','vscode','zettlr','markedit','macdown'):
            for had in (True,False):
                with self.subTest(app=app,had=had), tempfile.TemporaryDirectory() as tmp:
                    home = Path(tmp).resolve()/'home'
                    file = home/f'Library/Preferences/{homes.IDS[app]}.plist'
                    file.parent.mkdir(parents=True)
                    if had:
                        file.write_text('owner')
                        os.utime(file, ns=(10**18,)*2)
                    before = {app:homes.snapshot(home,app)}
                    kept = homes.Kept(home,home.parent/'back')
                    start = time.time_ns()
                    other = file.with_name('new')
                    other.write_text('changed by the app')
                    other.replace(file)
                    spans = {app:[[start,time.time_ns()+local.LATE]]}
                    with patch.object(time,'sleep'), patch('builtins.print'):
                        kept.retry(spans,lambda:None)
                    homes.clean_piece(home,before,{app:homes.snapshot(home,app)},spans,guard=lambda:None)
                    after = {app:homes.snapshot(home,app)}
                    self.assertEqual(homes.unexplained(home,before,after,spans),[])
                    self.assertEqual(file.exists(),had)
                    if had:
                        self.assertEqual(file.read_text(),'owner')

    def test_owner_write_after_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()/'home'
            path = home/homes.RECENT_ALL
            path.parent.mkdir(parents=True)
            path.write_text('before')
            kept = homes.Kept(home, home.parent/'copy')
            path.write_text('owner')
            end = path.stat().st_mtime_ns-39_000_000_000
            left = kept.retry({'zettlr':[(end-1_000_000_000,end+local.LATE)]},lambda:None)
            self.assertEqual(path.read_text(),'owner')
            self.assertEqual(left,[homes.RECENT_ALL])

    def test_recent_lists(self):
        run = '/Users/somebody/night run'
        old = ['/Users/somebody/a.md','/Users/somebody/b.md','/Users/somebody/c.md']
        ours = [run+'/notes/small.md',run+'/notes/five.md']
        for now, back in (
                (ours+old, True), (ours[:1]+old, True), (ours+old[:1], True),     # ours push others out
                (ours[:1]+old[:1], False),                                        # two are gone, we only added one
                (old, False), ([], False), (old[:2], False),                      # nothing of ours
                (ours+['/Users/somebody/new.md']+old, False),                     # somebody else's document
                (ours+[old[1],old[0],old[2]], False),                             # somebody opened one again
                (['/Users/somebody/night/run/x.md']+old, False),
                (['/Users/somebody/night run-archive/x.md']+old, False),
                (ours[:1]+[old[0],old[2]], False),                                # one in the middle is gone
                (['/Users/night run/somebody/x.md']+old, False)):
            with self.subTest(now=now):
                self.assertEqual(homes.recent_only_ours(recents(*old),recents(*now),run), back)
        for broken in (b'', b'text', plistlib.dumps(dict(items=[run+'/x.md']))):
            self.assertFalse(homes.recent_only_ours(recents(*old),broken,run))

    def test_every_launch_is_put_back(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(lib,'RUN',str(Path(tmp).resolve()/'run')):
            home = Path(tmp).resolve()/'home'
            path = home/homes.RECENT_ALL
            path.parent.mkdir(parents=True)
            path.write_bytes(recents('/a.md'))
            kept = homes.Kept(home, home.parent/'copy')
            for turn in range(5):
                start = time.time_ns()
                path.write_bytes(recents(f'{lib.RUN}/{turn}.md','/a.md'))
                kept.restore(0, guard=lambda:None, app='ours', interval=[start, time.time_ns()])
                self.assertEqual(path.read_bytes(), recents('/a.md'))

    def test_late_writes_are_put_back(self):
        # macOS writes the recent lists shortly after the app is gone. Later writes are the owner's.
        for late, back in ((3, True), (20, False)):
            for name in (homes.RECENT_ALL, homes.RECENT+'com.zettlr.app.sfl4'):
                with tempfile.TemporaryDirectory() as tmp, patch.object(lib,'RUN',str(Path(tmp).resolve()/'run')):
                    home = Path(tmp).resolve()/'home'
                    path = home/name
                    path.parent.mkdir(parents=True)
                    baseline = recents()
                    path.write_bytes(baseline)
                    kept = homes.Kept(home, home.parent/'copy')
                    end = time.time_ns()-int(30e9)
                    path.write_bytes(recents(lib.RUN+'/test.md'))
                    os.utime(path, ns=(end+late*10**9,)*2)
                    _, left = kept.restore(0, guard=lambda:None, app='zettlr', interval=[end-10**9, end+local.LATE])
                    self.assertEqual((path.read_bytes() == baseline, left), (back, [] if back else [name]))

    def test_piece_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            cache = home/'Library/Caches/com.zettlr.app'
            cache.mkdir(parents=True)
            other = home/'Library/Caches/md.obsidian'
            other.mkdir(parents=True)
            def state():
                return {a:homes.snapshot(home,a) for a in ('zettlr','obsidian')}
            previous = state()
            owner = cache/'between'
            owner.write_text('mine')
            before = state()
            self.assertNotEqual(previous, before)
            early = cache/'before launch'
            early.write_text('mine')
            start = time.time_ns()
            fresh = home/'Library/Caches/Zettlr'
            fresh.mkdir()
            created = fresh/'during'
            created.write_text('runner')
            foreign = other/'untouched'
            foreign.write_text('mine')
            changed = fresh/'rewritten'
            changed.write_text('runner')
            protected = home/'Library/Containers/com.zettlr.app'
            protected.mkdir(parents=True)
            end = time.time_ns()
            time.sleep(.01)
            changed.write_text('mine')
            late = fresh/'after'
            late.write_text('mine')
            windows = {'zettlr': [(start,end)]}
            homes.clean_piece(home,before,state(),windows,guard=lambda:None)
            self.assertFalse(created.exists())
            for path in (owner,early,foreign,changed,late):
                self.assertEqual(path.read_text(),'mine')
            self.assertTrue(protected.exists())
            wrong = homes.unexplained(home,before,state(),windows)
            self.assertIn(('new','obsidian',str(foreign)), wrong)
            self.assertNotIn(('new','zettlr',str(protected)), wrong)

    def test_discard_dialog_and_covered(self):
        for outcome in ('dialog','ok'):
            d = dict(complete_through=0, runs=[dict(round=1, app='markedit', kind='small',
                     mode='word', outcome=outcome, covered=True)], left_out={'markedit':'covered','other':'absent'},
                     skipped={}, missing={'small':{}})
            local.drop_partial(d)
            self.assertEqual(d['left_out'], {'other':'absent'})

    def test_unexpected(self):
        before = {'obsidian': {'a': ['file', 1]}, 'release': {'b': ['file', 1]}}
        after = {'obsidian': {'a': ['file', 1], 'new': ['file', 1]}, 'release': {}}
        self.assertCountEqual(local.unexpected(before, after),
                              [('new','obsidian','new'),('missing','release','b')])
        for key, value in (('plugin +', ['plugin']), ('a', ['file', 2])):
            changed = dict(after, obsidian=dict(after['obsidian'], **{key: value}))
            extra = set(local.unexpected(before, changed))-set(local.unexpected(before,after))
            self.assertEqual(extra,{('changed' if key=='a' else 'new','obsidian',key)})

    def test_settings(self):
        with tempfile.TemporaryDirectory() as d, patch.object(subprocess, 'run') as run:
            home = Path(d).resolve()
            path = home/'Library/Preferences/com.zettlr.app.plist'
            path.parent.mkdir(parents=True)
            start = time.time_ns()
            path.write_bytes(plistlib.dumps({}))
            after = {'zettlr':homes.snapshot(home,'zettlr')}
            launches = {'zettlr':[(start,time.time_ns())]}
            homes.clean_piece(home,after,after,launches,guard=lambda:None)
            self.assertTrue(path.exists())
            run.assert_not_called()
            homes.clean_piece(home,{'zettlr':{}},after,launches,guard=lambda:None)
            self.assertFalse(path.exists())
            run.assert_not_called()  # Never delete an entire preferences domain.

    def test_indirect_paths(self):
        for component in ('.','vscode','vscode/kept-small','vscode/kept-small/h',
                          'vscode/kept-small/h/notes','vscode/kept-small/h/notes/small',
                          'vscode/kept-small/h/notes/small/note.md'):
            with self.subTest(path=component), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp).resolve()
                root = base/'run'
                path = root/component
                path.parent.mkdir(parents=True,exist_ok=True)
                foreign = base/'foreign'
                foreign.mkdir()
                note = foreign/'note.md'
                note.write_text('owner')
                path.symlink_to(note if path.name=='note.md' else foreign)
                with patch.object(lib,'RUN',str(root)), patch.object(lib,'KEEP',True), self.assertRaises(ValueError):
                    with lib.profile('vscode','small','overwrite'):
                        self.fail('linked path accepted')
                self.assertEqual(note.read_text(),'owner')
                self.assertEqual(list(foreign.iterdir()),[note])
                self.assertTrue(path.is_symlink())

    def test_withdraw_link(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(subprocess,'run') as run:
            root = Path(tmp).resolve()/'run'
            root.mkdir()
            outside = root.parent/'elsewhere'
            (outside/'A.app/Contents/PlugIns/P.appex').mkdir(parents=True)
            (root/'app').symlink_to(outside)
            with patch.object(lib,'RUN',str(root)), self.assertRaises(ValueError):
                homes.withdraw(root/'app/A.app')
            run.assert_not_called()

    def test_withdraw(self):
        with tempfile.TemporaryDirectory() as d, patch.object(subprocess, 'run') as run:
            app = Path(d, 'A.app')
            part = app/'Contents/PlugIns/P.appex'
            part.mkdir(parents=True)
            helper = app/'Contents/Frameworks/Code Helper.app'
            plugin = helper.with_name('Code Helper (Plugin).app')
            for bundle in (helper,plugin): bundle.mkdir(parents=True)
            (app/'Contents/Frameworks/Other.app').symlink_to(Path(d))
            guard = Mock()
            homes.withdraw(app, root=d, guard=guard)
            self.assertEqual(guard.call_count,4)
            self.assertEqual([c.args[0] for c in run.call_args_list],
                             [['pluginkit', '-r', part], [homes.REGISTER, '-u', plugin],
                              [homes.REGISTER,'-u',helper], [homes.REGISTER, '-u', app]])

    def test_owner_container(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            path = home/'Library/Containers/com.zettlr.app'
            path.mkdir(parents=True)
            before = {'zettlr':homes.snapshot(home,'zettlr')}
            start = time.time_ns()
            (path/'file').touch()
            after = {'zettlr':homes.snapshot(home,'zettlr')}
            for baseline in (before, {'zettlr':{}}):
                changes = homes.unexplained(home,baseline,after,{'zettlr':[(start,time.time_ns())]},
                                             {'zettlr':[str(path)]})
                self.assertIn(str(path),[n for _,_,n in changes])

    def test_declared_containers(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            app = home/'MarkEdit.app'
            ident = homes.IDS['markedit']
            ext = ident+'.quicklook-extension'
            group = 'group.'+ident
            for path,key in ((app,ident),(app/'Contents/PlugIns/Q.appex',ext)):
                (path/'Contents').mkdir(parents=True)
                (path/'Contents/Info.plist').write_bytes(plistlib.dumps(dict(CFBundleIdentifier=key)))
            with patch.object(subprocess,'check_output',return_value=plistlib.dumps(
                    {'com.apple.security.application-groups':[group]})):
                allowed = {'markedit':homes.protected(home,'markedit',app)}
            names = [str(home/'Library/Containers'/key) for key in (ident,ext)]
            names.append(str(home/'Library/Group Containers'/group))
            self.assertCountEqual(allowed['markedit'],names)
            before = {'markedit':{n:['name',0,1] for n in names}}
            after = {'markedit':{n:['name',0,2] for n in names}}
            for n in names: after['markedit'][n+'/file'] = ['file',1]
            self.assertEqual(homes.unexplained(home,before,after,{},allowed),[])
            after['markedit'][names[1]+'.other'] = ['name',0,2]
            self.assertEqual(homes.unexplained(home,before,after,{},allowed),
                             [('new','markedit',names[1]+'.other')])

    def test_put_back(self):
        with tempfile.TemporaryDirectory() as d:
            home, copies = Path(d).resolve()/'home', Path(d).resolve()/'copies'
            lists = home/'Library/Preferences/com.zettlr.app.plist', home/homes.RECENT_ALL
            for path in lists:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('mine')
            before = {'zettlr': homes.snapshot(home, 'zettlr')}
            kept = homes.Kept(home, copies)
            self.assertEqual(kept.restore(0,guard=lambda:None), ([], []))
            for change in (lambda p: p.write_text('changed'), lambda p: p.unlink()):
                change(lists[0])
                self.assertEqual(kept.restore(0,guard=lambda:None), (['Library/Preferences/com.zettlr.app.plist'], []))
                self.assertEqual([p.read_text() for p in lists], ['mine', 'mine'])
                self.assertEqual(list(homes.differences(before, {'zettlr': homes.snapshot(home, 'zettlr')})), [])
            with patch.object(subprocess, 'run'):  # Something keeps writing.
                lists[0].write_text('changed')
                self.assertEqual(kept.restore(0,guard=lambda:None)[1], ['Library/Preferences/com.zettlr.app.plist'])

    def test_private_files(self):
        home, own = Path('/Users/a'), Path('/Users/a/.t3/run')
        fine = ['/Users/a/.t3/run/obsidian/note.md', '/System/x', '/Users/a/Library/Caches/x', '/Users/a/.CFUserTextEncoding',
                '/Users/a/Library/Preferences/md.obsidian.plist']
        theirs = ['/Users/a/Documents/vault/x.md', '/Users/a/Library/Mobile Documents/x.md',
                  '/Users/a/Library/Application Support/obsidian/obsidian.json', '/Users/a/.vscode/argv.json']
        self.assertEqual(homes.private_files(fine+theirs, home, own), theirs)

    def test_artifact(self):
        with tempfile.TemporaryDirectory() as d, patch.object(prepare, 'copy_image', side_effect=AssertionError), \
                patch.object(lib, 'RUN', d), patch.object(prepare, 'RUN', d):
            dest = Path(d)
            app = dest/'Zed.app'
            app.mkdir()
            (app/'file').write_text('example')
            (app/'link').symlink_to('file')
            archive = dest/'zed.tar'
            subprocess.run(['/usr/bin/tar', '--mac-metadata', '--xattrs', '-cf', archive, '-C', dest, app.name], check=True)
            _, url, sha = prepare.SOURCES['zed']
            info = dict(source=url, sha256=sha, identifier='test', tar_sha256=prepare.verify(archive))
            with patch.object(prepare, 'check_bundle', return_value={'identifier':'test'}) as check:
                local.unpack(dest, dest, 'zed', info)
                check.assert_called_once_with('zed', dest/'zed/Zed.app', '1.33.0')
                self.assertTrue((dest/'zed/Zed.app/link').is_symlink())
                archive.write_text('bad')
                with self.assertRaises(prepare.ArchiveError):
                    local.unpack(dest, dest, 'zed', info)


class BothMemory(unittest.TestCase):
    def open_set(self, *, compare=True):
        apps = {
            'ours': dict(name='SimpleMD Blood', version='0.6.0', installed_bytes=5_800_000),
            'ours-source': dict(name='SimpleMD Blood (source)', version='0.6.0', installed_bytes=5_800_000),
            'markedit': dict(name='MarkEdit', version='1.38.0', installed_bytes=6_500_000, download_bytes=3_500_000),
            'obsidian': dict(name='Obsidian', version='1.16.2', installed_bytes=528_000_000, download_bytes=234_000_000),
            'vscode': dict(name='Visual Studio Code', version='1.151.1', installed_bytes=975_000_000, download_bytes=356_000_000),
            'vscode-source': dict(name='Visual Studio Code (source)', version='1.151.1', installed_bytes=975_000_000, download_bytes=356_000_000),
            'zettlr': dict(name='Zettlr', version='4.11.1', installed_bytes=578_000_000, download_bytes=202_000_000),
        }
        if compare:
            apps['compare'] = dict(name='SimpleMD', version='0.5.0', installed_bytes=275_000_000, source='isolated film copy')
        return dict(part='open', apps=apps, runs=[], left_out={}, missing={'small': {}, 'five': {}},
                    skipped={'typing': dict.fromkeys(apps, 'not part of this set'), 'scroll': dict.fromkeys(apps, 'not part of this set')},
                    scroll=False, kept_profiles=True, rounds=10, complete_through=-1)

    def row(self, *, word=300, mem=80, mem3=80, settled=True, with_3s=True):
        out = dict(outcome='ok', window_ms=200, word_ms=word, word_step_ms=10, earliest_ms=word-10, latest_ms=word,
                   first_gap_ms=40, onscreen_to_first_picture_ms=35, heading_count=1, load_before=4.0,
                   memory_mb=mem, memory_ms=5500 if settled else 30400, memory_check_ms=5501 if settled else 30401,
                   memory_readable=True, settled=settled, cpu_ms_in_10s=5)
        if with_3s:
            out['memory_3s_mb'] = mem3
            out['memory_3s_ms'] = 3200
        return out

    def test_compare_not_a_rival(self):
        # Even when 0.5.0 looks faster and lighter than Blood (which would be a loss for any rival),
        # or slower and heavier (which would be a win), it is listed apart and never counted as a rival.
        for fast in (True, False):
            with self.subTest(fast=fast):
                d = self.open_set(compare=True)
                def measure(app, kind, mode, after):
                    if app == 'compare':
                        self.assertEqual(kind, 'five')
                        return self.row(word=50 if fast else 900, mem=10 if fast else 1400, mem3=10 if fast else 880)
                    if app in ('ours', 'ours-source'):
                        return self.row(word=380, mem=76.9, mem3=77.1)
                    # Zettlr has high 3s memory and lower settled memory (close enough to tie if settled is used).
                    if app == 'zettlr' and kind == 'five':
                        return self.row(word=1500, mem=90, mem3=700)
                    return self.row(word=1000, mem=300, mem3=310)
                local.collect(d, measure, lambda: None)
                self.assertFalse(any(r['app'] == 'compare' and r['kind'] != 'five' for r in d['runs']))
                self.assertEqual(sum(r['app'] == 'compare' and r['round'] > 0 for r in d['runs']), 20)
                # Same Williams order rules on the 5 MB note: 8 apps, balanced positions across 10 rounds.
                self.assertEqual(len(d['positions']['five']['compare']), 8)
                self.assertEqual(sum(d['positions']['five']['compare']), 10)
                self.assertLessEqual(max(d['positions']['five']['compare']) - min(d['positions']['five']['compare']), 1)
                self.assertNotIn('compare', d['positions']['small'])
                steps.validate(d, 'open-1', 10)
                d['summary'] = local.summarize(d)
                self.assertNotIn('compare', d['summary']['small'])
                self.assertIn('compare', d['summary']['five'])
                result = report.score([d])
                self.assertFalse(any(v['app'] == 'compare' or 'compare' in v['against'] for v in result['verdicts']))
                self.assertNotIn('compare', result['claims']['word_ms'])
                self.assertNotIn('compare', result['claims']['memory_mb'])
                # Rivals keep using the reading at rest (90 vs 76.9 is a tie, even though 3s is 700 vs 77.1).
                zettlr = next(v for v in result['verdicts'] if v['view'] == 'ours' and v['app'] == 'zettlr'
                              and v['kind'] == 'five' and v['metric'] == 'memory_mb')
                self.assertEqual(zettlr['verdict'], 'tie')
                text = report.local_table(d)
                apart = text.index('SimpleMD 0.5.0')
                self.assertNotIn('\tcompare\t', text[:apart])
                self.assertNotIn('\nSimpleMD\t0.5.0\t', text[:apart])
                self.assertIn('\nSimpleMD\t0.5.0\tfive\t', text[apart:])

    def test_missing_three_second_reading(self):
        d = self.open_set(compare=True)
        local.collect(d, lambda a, k, m, after: self.row(
            word=380 if a.startswith('ours') else 600,
            mem=76.9 if a.startswith('ours') else 1416.88,
            mem3=77.1 if a.startswith('ours') else 876.97,
            settled=a != 'compare'), lambda: None)
        steps.validate(d, 'open-1', 10)
        # Drop memory_3s_mb from one counted round of SimpleMD Blood.
        target = next(r for r in d['runs'] if r['app'] == 'ours' and r['kind'] == 'five' and r['mode'] == 'memory' and r['round'] == 4)
        del target['memory_3s_mb']
        with self.assertRaisesRegex(ValueError, '3 s'):
            steps.validate(d, 'open-1', 10)
        # Reporting must never invent a value or compute a partial 9-round median.
        d['summary'] = local.summarize(d)
        self.assertNotIn('memory_3s_mb', d['summary']['five']['ours'])
        text = report.local_table(d)
        note = text[text.index('SimpleMD 0.5.0'):]
        self.assertIn('missing', note.lower())
        self.assertNotIn('may use one figure', note)
        self.assertNotIn('keeps two cases', note)
        # Even when 0.5.0 settled in every round, a missing three-second reading is still noted.
        d_settled = self.open_set(compare=True)
        local.collect(d_settled, lambda a, k, m, after: self.row(
            word=380 if a.startswith('ours') else 600,
            mem=76.9 if a.startswith('ours') else 500,
            mem3=77.1 if a.startswith('ours') else 490,
            settled=True), lambda: None)
        drop = next(r for r in d_settled['runs'] if r['app'] == 'compare' and r['mode'] == 'memory' and r['round'] == 2)
        del drop['memory_3s_mb']
        with self.assertRaisesRegex(ValueError, '3 s'):
            steps.validate(d_settled, 'open-1', 10)
        note_settled = '\n'.join(report.film_memory(d_settled))
        self.assertIn('came to rest in every round', note_settled)
        self.assertIn('Three-second memory reading is missing for SimpleMD 0.5.0', note_settled)

    def test_never_rests_and_whole_mb_cases(self):
        # Case 1: 0.5.0 came to rest in every round -> compare both versions at rest.
        d = self.open_set(compare=True)
        local.collect(d, lambda a, k, m, after: self.row(
            word=380 if a.startswith('ours') else 600,
            mem=76.9 if a.startswith('ours') else 500.0,
            mem3=77.1 if a.startswith('ours') else 480.0,
            settled=True), lambda: None)
        note = '\n'.join(report.film_memory(d))
        self.assertIn('came to rest in every round', note)
        self.assertIn('at rest', note)
        self.assertNotIn('keeps two cases', note)
        for other in ('MarkEdit', 'Obsidian', 'Visual Studio Code', 'Zettlr'):
            self.assertNotIn(other, note)

        # Case 2: 0.5.0 never rests; Blood's 3s and at-rest readings round to the SAME whole MB (81 MB vs 81 MB).
        d2 = self.open_set(compare=True)
        local.collect(d2, lambda a, k, m, after: self.row(
            word=380 if a.startswith('ours') else 600,
            mem=76.88 if a.startswith('ours') else 1416.88,
            mem3=77.15 if a.startswith('ours') else 876.97,
            settled=a not in ('compare', 'zettlr')), lambda: None)
        text2 = report.local_table(d2)
        self.assertIn('not settled in 1,2,3,4,5,6,7,8,9,10', text2)
        note2 = '\n'.join(report.film_memory(d2))
        self.assertIn('did not come to rest in every round', note2)
        self.assertIn('three seconds after the window appeared', note2)
        self.assertIn('same whole number of MB', note2)
        self.assertIn('81 MB', note2)
        self.assertIn('920 MB', note2)
        self.assertNotIn('Zettlr', note2)

        # Case 3: 0.5.0 never rests (or fails to rest in even one round); Blood's two readings differ by ONE whole MB (81 MB vs 80 MB).
        for boundary in ((77.0, 76.0), (76.8, 76.7)):
            with self.subTest(boundary=boundary):
                d3 = self.open_set(compare=True)
                local.collect(d3, lambda a, k, m, after: self.row(
                    word=380 if a.startswith('ours') else 600,
                    mem=boundary[1] if a.startswith('ours') else 1416.88,
                    mem3=boundary[0] if a.startswith('ours') else 876.97,
                    settled=not (a == 'compare' and d3['complete_through'] == 6)), lambda: None)
                note3 = '\n'.join(report.film_memory(d3))
                self.assertIn('did not come to rest in every round', note3)
                self.assertIn('three seconds after the window appeared', note3)
                self.assertIn('81 MB', note3)
                self.assertIn('80 MB', note3)
                self.assertIn('keeps two cases', note3)
                self.assertNotIn('same whole number of MB', note3)

    def test_old_result_file(self):
        # 1. Existing Jan 1 results without compare still report identically to results/report.txt.
        results = Path(lib.HERE)/'results'
        expected = (results/'report.txt').read_text()
        open1 = json.loads((results/'open-1.json').read_text())
        open2 = json.loads((results/'open-2.json').read_text())
        diary_data = json.loads((results/'diary.json').read_text())
        rebuilt = ('open-1\n' + report.local_table(open1) + '\nopen-2\n'
                   + report.local_table(open2) + '\ndiary\n' + report.diary_table(diary_data))
        self.assertEqual(rebuilt, expected)

        # 2. An even older result file without compare and without memory_3s_mb still validates and reports with no invented value.
        old = self.open_set(compare=False)
        old['apps'] = {a: old['apps'][a] for a in ('ours', 'ours-source')}
        old['apps']['macdown'] = dict(name='MacDown 3000', version='3000.0.9', installed_bytes=21_000_000)
        old['skipped'] = {'typing': dict.fromkeys(old['apps'], 'not part of this set'), 'scroll': dict.fromkeys(old['apps'], 'not part of this set')}
        local.collect(old, lambda a, k, m, after: self.row(
            word=380 if a.startswith('ours') else 600,
            mem=77 if a.startswith('ours') else 150, with_3s=False), lambda: None)
        steps.validate(old, 'open-2', 10)
        text = report.local_table(old)
        self.assertNotIn('SimpleMD 0.5.0', text)
        self.assertNotIn('three seconds after the window appeared', text)
        self.assertNotIn('memory_3s_mb', old['summary']['five']['ours'])
        header = next(line for line in text.splitlines() if line.startswith('App\tVersion\t')).split('\t')
        col = header.index('Memory at 3 s MiB')
        ours_row = next(line for line in text.splitlines() if line.startswith('SimpleMD Blood\t0.6.0\tfive\t')).split('\t')
        self.assertEqual(ours_row[col], '-')

    def test_compare_failed_round(self):
        # A failed memory round of 0.5.0 ends only 0.5.0's memory measurement, never affects rivals,
        # validates cleanly, and reports no complete memory result (no invented value).
        d = self.open_set(compare=True)
        def measure(app, kind, mode, after):
            if app == 'compare' and mode == 'memory' and d['complete_through'] == 3:
                return dict(outcome='no window')
            return self.row(word=380 if app.startswith('ours') else 600,
                            mem=77 if app.startswith('ours') else 300,
                            mem3=77 if app.startswith('ours') else 310)
        local.collect(d, measure, lambda: None)
        steps.validate(d, 'open-1', 10, announce=False)
        d['summary'] = local.summarize(d)
        result = report.score([d])
        self.assertFalse(any(v['app'] == 'compare' for v in result['verdicts']))
        self.assertEqual(set(result['claims']['memory_mb']), {'markedit', 'obsidian', 'vscode', 'zettlr'})
        text = report.local_table(d)
        apart = text[text.index('SimpleMD 0.5.0'):]
        self.assertIn('memory app round 4 no window', apart)
        self.assertIn('no complete memory result', apart)
        self.assertNotIn('came to rest in every round', apart)
        self.assertNotIn('may use one figure', apart)
        # Silently dropping a round of 0.5.0 without an ending must fail validation.
        d2 = self.open_set(compare=True)
        local.collect(d2, lambda *a: self.row(), lambda: None)
        d2['runs'] = [r for r in d2['runs'] if not (r['app'] == 'compare' and r['mode'] == 'memory' and r['round'] == 4)]
        with self.assertRaises(ValueError):
            steps.validate(d2, 'open-1', 10)

        # A failed opening round of 0.5.0 still keeps 0.5.0's memory result and film case.
        d3 = self.open_set(compare=True)
        def fail_word(app, kind, mode, after):
            if app == 'compare' and mode == 'word' and d3['complete_through'] == 2:
                return dict(outcome='no word')
            return self.row(word=380 if app.startswith('ours') else 600,
                            mem=77 if app.startswith('ours') else 500,
                            mem3=77 if app.startswith('ours') else 490)
        local.collect(d3, fail_word, lambda: None)
        steps.validate(d3, 'open-1', 10, announce=False)
        apart3 = report.local_table(d3)
        apart3 = apart3[apart3.index('SimpleMD 0.5.0'):]
        self.assertIn('word app round 3 no word', apart3)
        self.assertIn('came to rest in every round', apart3)

        # macOS's first-check window on the new copy works once in open-1 round 0 word, and is reported.
        d4 = self.open_set(compare=True)
        seen = []
        def macos_check(app, kind, mode, after):
            if app == 'compare' and mode == 'word' and not seen:
                seen.append(1)
                return dict(outcome='dialog', why='a question from macOS itself')
            return self.row(word=380 if app.startswith('ours') else 600,
                            mem=77 if app.startswith('ours') else 500,
                            mem3=77 if app.startswith('ours') else 490)
        with patch.object(local.time, 'sleep'):
            local.collect(d4, macos_check, lambda: None)
        steps.validate(d4, 'open-1', 10, announce=False)
        self.assertIn('first_check', d4)
        self.assertIn('first check', report.local_table(d4))

        # Safety stop on 0.5.0 ends only 0.5.0, never affects rivals.
        d5 = self.open_set(compare=True)
        def safety_stop(app, kind, mode, after):
            if app == 'compare' and d5['complete_through'] == 2:
                return dict(outcome='dialog', why='unexpected question')
            return self.row(word=380 if app.startswith('ours') else 600,
                            mem=77 if app.startswith('ours') else 500,
                            mem3=77 if app.startswith('ours') else 490)
        local.collect(d5, safety_stop, lambda: None)
        steps.validate(d5, 'open-1', 10, announce=False)
        apart5 = report.local_table(d5)
        self.assertIn('no complete memory result', apart5[apart5.index('SimpleMD 0.5.0'):])
        self.assertEqual(set(report.score([d5])['claims']['memory_mb']), {'markedit', 'obsidian', 'vscode', 'zettlr'})

    def test_invalid_memory_readings_never_reported(self):
        bad_values = (0, -1, -0.5, float('nan'), float('inf'), float('-inf'), True, False)
        for field in ('memory_3s_mb', 'memory_mb'):
            for bad in bad_values:
                with self.subTest(field=field, bad=bad):
                    d = self.open_set(compare=True)
                    local.collect(d, lambda a, k, m, after: self.row(
                        word=380 if a.startswith('ours') else 600,
                        mem=77 if a.startswith('ours') else 500,
                        mem3=77 if a.startswith('ours') else 490,
                        settled=a != 'compare'), lambda: None)
                    target = next(r for r in d['runs'] if r['app'] == 'ours' and r['kind'] == 'five'
                                  and r['mode'] == 'memory' and r['round'] == 3)
                    target[field] = bad
                    with self.assertRaises(ValueError):
                        steps.validate(d, 'open-1', 10)
                    text = report.local_table(d)
                    self.assertNotIn(field, d['summary']['five']['ours'])
                    header = next(line for line in text.splitlines() if line.startswith('App\tVersion\t')).split('\t')
                    col = header.index('Memory at 3 s MiB' if field == 'memory_3s_mb' else 'Memory MiB')
                    ours_row = next(line for line in text.splitlines()
                                    if line.startswith('SimpleMD Blood\t0.6.0\tfive\t')).split('\t')
                    self.assertEqual(ours_row[col], '-')
                    self.assertNotIn('nan', text.lower())
                    self.assertNotIn('inf', text.lower())
                    if field == 'memory_mb':
                        self.assertFalse(d['summary']['five']['ours'].get('verified_memory'))
                        self.assertFalse(local.outcomes.measured(target))

    def test_three_second_time_bounds_and_range(self):
        # Boundary values 2999 and 3300 ms after window_ms pass and print their actual range beside the table.
        d = self.open_set(compare=True)
        def timed(app, kind, mode, after):
            r = self.row(word=380 if app.startswith('ours') else 600,
                         mem=77 if app.startswith('ours') else 500,
                         mem3=77 if app.startswith('ours') else 490)
            r['window_ms'] = 200
            r['memory_3s_ms'] = 3199 if app == 'ours' else 3500 if app == 'compare' else 3250
            return r
        local.collect(d, timed, lambda: None)
        steps.validate(d, 'open-1', 10)
        text = report.local_table(d)
        self.assertIn('2999 to 3300 ms', text)
        # Missing memory_3s_ms, missing window_ms, non-finite/bool times and early ones fail. A late one leaves the app without a result.
        cases = (
            ('missing_3s_ms', lambda r: r.pop('memory_3s_ms')),
            ('missing_window_ms', lambda r: r.pop('window_ms')),
            ('too_early', lambda r: r.update(window_ms=200, memory_3s_ms=3198.9)),
            ('too_late', lambda r: r.update(window_ms=200, memory_3s_ms=3500.1)),
            ('nan_time', lambda r: r.update(memory_3s_ms=float('nan'))),
            ('bool_time', lambda r: r.update(memory_3s_ms=True)),
        )
        for label, mutate in cases:
            for app in ('ours', 'markedit'):
                with self.subTest(case=label, app=app):
                    d2 = self.open_set(compare=True)
                    local.collect(d2, timed, lambda: None)
                    target = next(r for r in d2['runs'] if r['app'] == app and r['kind'] == 'five'
                                  and r['mode'] == 'memory' and r['round'] == 4)
                    mutate(target)
                    if label == 'too_late':  # costs this app its figure, and keeps the set
                        steps.validate(d2, 'open-1', 10)
                    else:
                        with self.assertRaisesRegex(ValueError, '3 s'):
                            steps.validate(d2, 'open-1', 10)
                    out = report.local_table(d2)
                    self.assertNotIn('memory_3s_mb', d2['summary']['five'][app])
                    name = 'SimpleMD Blood' if app == 'ours' else 'MarkEdit'
                    self.assertIn(f'No 3 s memory result for {name} (five)', out)
                    if label == 'too_late':
                        self.assertIn('3300.1 ms', out)

    def test_ours_not_settled_when_compare_not_settled(self):
        # When both 0.5.0 and SimpleMD Blood fail to come to rest, the report must say so for SimpleMD Blood too.
        for drop_3s in (False, True):
            with self.subTest(drop_3s=drop_3s):
                d = self.open_set(compare=True)
                def measure(app, kind, mode, after):
                    unsettled = app == 'compare' or (app == 'ours' and d['complete_through'] in (2, 6))
                    return self.row(word=380 if app.startswith('ours') else 600,
                                    mem=77 if app.startswith('ours') else 1416.88,
                                    mem3=77 if app.startswith('ours') else 876.97,
                                    settled=not unsettled)
                local.collect(d, measure, lambda: None)
                if drop_3s:
                    target = next(r for r in d['runs'] if r['app'] == 'compare'
                                  and r['mode'] == 'memory' and r['round'] == 1)
                    del target['memory_3s_mb']
                note = '\n'.join(report.film_memory(d))
                self.assertIn('SimpleMD 0.5.0 did not come to rest', note)
                self.assertIn('SimpleMD Blood did not come to rest in rounds 3, 7.', note)

    def test_all_missing_3s_distinguished_by_ready_json(self):
        # 1. With compare present in open-1 and every row lacking memory_3s_mb, validation must fail.
        d = self.open_set(compare=True)
        local.collect(d, lambda a, k, m, after: self.row(with_3s=False), lambda: None)
        with self.assertRaisesRegex(ValueError, '3 s'):
            steps.validate(d, 'open-1', 10)
        # 2. Without compare (open-2), ready.json tells old and new runs apart, not the missing values.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            old = self.open_set(compare=False)
            old['apps'] = {a: old['apps'][a] for a in ('ours', 'ours-source')}
            old['apps']['macdown'] = dict(name='MacDown 3000', version='3000.0.9', installed_bytes=21_000_000)
            old['skipped'] = {'typing': dict.fromkeys(old['apps'], 'not part of this set'),
                              'scroll': dict.fromkeys(old['apps'], 'not part of this set')}
            local.collect(old, lambda a, k, m, after: self.row(with_3s=False), lambda: None)
            raw = (json.dumps(old, indent=2) + '\n').encode()
            # Old ready.json (no both_memory) accepts the old file lacking memory_3s_mb.
            local.save(root/'ready.json', dict(recipe='old', commit='old'))
            steps.receipt(root, 'open-2', 10, raw=raw)
            # New ready.json (both_memory=True) rejects the same file when every row lacks memory_3s_mb.
            local.save(root/'ready.json', dict(recipe='new', commit='new', both_memory=True))
            with self.assertRaisesRegex(ValueError, '3 s'):
                steps.receipt(root, 'open-2', 10, raw=raw)

    def test_cli_only_choices(self):
        # --only must accept 'compare' before diary.configure() adds it to homes.IDS, and reject unknown names.
        with tempfile.TemporaryDirectory() as tmp, patch.dict(homes.IDS), patch.dict(lib.SOURCE):
            homes.IDS.pop('compare', None)
            root = Path(tmp).resolve()
            argv = ['local.py', 'run', str(root), '--minutes', '5', '--app', str(root/'App.app'),
                    '--copies', str(root/'copies'), '--only', 'vscode', 'compare', '--part', 'open']
            with patch.object(local, 'configure'), patch.object(local, 'run') as run_mock, \
                    patch('sys.argv', argv):
                local.main()
            self.assertEqual(run_mock.call_args.args[4], ['vscode', 'compare'])
            bad_argv = [*argv[:-3], 'not-an-app', '--part', 'open']
            with patch('sys.argv', bad_argv), patch('sys.stderr'), self.assertRaises(SystemExit) as err:
                local.main()
            self.assertEqual(err.exception.code, 2)

    def test_summary_uses_data_rounds(self):
        # report.summary must honor data['rounds'] (report.py:361) even when report.ROUNDS is larger.
        d = self.open_set(compare=False)
        d['rounds'] = 7
        d['no_typing'] = d['skipped']['typing']
        with patch.object(rounds, 'ROUNDS', 7), patch.object(report, 'ROUNDS', 7):
            local.collect(d, lambda a, k, m, after: self.row(word=380, mem=77, mem3=77), lambda: None)
        with patch.object(report, 'ROUNDS', 10):
            stats = report.summary(d, 'five', 'ours')
            self.assertEqual(stats['memory_mb']['median'], 77)
            without_rounds = {k: v for k, v in d.items() if k != 'rounds'}
            with self.assertRaisesRegex(ValueError, 'Incomplete rounds'):
                report.summary(without_rounds, 'five', 'ours')

    def test_local_table_restores_rounds(self):
        # report.local_table must restore rounds.ROUNDS and report.ROUNDS (report.py:674), even on error.
        d = self.open_set(compare=False)
        d['rounds'] = 7
        with patch.object(rounds, 'ROUNDS', 7), patch.object(report, 'ROUNDS', 7):
            local.collect(d, lambda a, k, m, after: self.row(word=380, mem=77, mem3=77), lambda: None)
        with patch.object(rounds, 'ROUNDS', 10), patch.object(report, 'ROUNDS', 10):
            report.local_table(d)
            self.assertEqual((rounds.ROUNDS, report.ROUNDS), (10, 10))
            with patch.object(local, 'summarize', side_effect=RuntimeError('boom')):
                with self.assertRaises(RuntimeError):
                    report.local_table(d)
            self.assertEqual((rounds.ROUNDS, report.ROUNDS), (10, 10))


if __name__ == '__main__':
    unittest.main()
