"""Headless checks. Never open an app or download anything."""
from pathlib import Path
import json
import os
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import check_recorder
import report
import lib
import prepare
import rounds


class Inputs(unittest.TestCase):
    def test_known_answers_wait_for_the_load_but_not_forever(self):
        busy, idle = (20*os.cpu_count(),)*3, (0,0,0)
        loads = iter([busy,busy,idle])
        slept = []
        self.assertEqual(check_recorder.settle(600,slept.append,lambda: next(loads)),590)
        self.assertEqual(slept,[5,5])
        self.assertEqual(check_recorder.settle(600,lambda s: None,lambda: busy),0)
        self.assertEqual(check_recorder.settle(0,self.fail,lambda: busy),0)

    def test_recorder_warmup(self):
        starts = []
        check_recorder.delays(lambda *a,**kw: starts.append((a,kw)) or True)
        self.assertEqual(len(starts),12)
        self.assertEqual(starts[:3],[(('delay',d),{'warmup':True}) for d in (50,200,1000)])
        self.assertEqual(starts[3:],[(('delay',d),{'again':True}) for d in (50,200,1000)]*3)
        late = []
        check_recorder.delays(lambda *a,**kw: late.append(kw))
        self.assertEqual(late[3:],[{'again':True},{'again':True},{'again':False}]*9)

    def test_late_test_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp,'paint')
            row = dict(delay_ms=200,screen_hz=60)
            for paint, result in ((1330,False),(1334,True)):
                log.write_text(f'onscreen 1100\npaint {paint}\n')
                self.assertEqual(check_recorder.unscheduled(log,row),result)
                # The recorder's own times play no part.
                self.assertEqual(check_recorder.unscheduled(log,dict(row,word_ms=9999,latest_ms=9999)),result)
            log.write_text('onscreen 1100\n')
            self.assertFalse(check_recorder.unscheduled(log,row))

    def test_known_answers(self):
        def sample(prior=314, latest=330, delay=200, first=143):
            early = 90 if prior is None else prior
            return dict(outcome='ok', delay_ms=delay, events_ms=dict(onscreen=100,paint=100+delay),
                        screen_hz=60, word_ms=latest, earliest_ms=early, latest_ms=latest,
                        word_step_ms=latest-early, last_no_window_ms=90, window_ms=105,
                        first_picture_ms=first, first_gap_ms=first-90, previous_picture_ms=prior,
                        word_delivery_ms=500)
        for good in (sample(),sample(305,320),sample(None,150,50,150),sample(None,180,50,180),
                     sample(155,164,50,170)):  # the first picture is from before the switch and came late
            self.assertEqual(check_recorder.known_answer(good)['failures'],[])
        for bad in (sample(330,360),sample(252,270),sample(334,338),sample(145,320),sample(80,164,50,170),
                    sample(None,310,200,310),sample(first=260),dict(sample(),last_no_window_ms=106)):
            with self.subTest(row=bad):
                self.assertTrue(check_recorder.known_answer(bad)['failures'])

    def test_no_rounding_at_thresholds(self):
        for key, ours, theirs in [('word_ms',200.49,249.51),('memory_mb',80.04,99.96)]:
            self.assertEqual(report.verdict(key,report.spread([ours]),report.spread([theirs])),'tie')
            self.assertEqual(report.verdict(key,report.spread([theirs]),report.spread([ours])),'tie')

    def test_scroll_distance(self):
        def compare(distance, worse=False):
            apps = ['ours','markedit']
            stats = {a:dict(still_share=report.spread([.01 if (a=='ours') != worse else .20]),
                            standstill_ms=report.spread([10 if (a=='ours') != worse else 100])) for a in apps}
            rows = [dict(app=a,kind='five',mode='scroll',round=i,outcome='ok',scroll_from_line=5,
                         scroll_to_line=5+n,scroll_distance_lines=n)
                    for a,n in zip(apps,(100,distance)) for i in range(11)]
            rows[0]['scroll_to_line'] = 6
            data = dict(part='scroll',summary={'five':stats},apps=apps,left_out={},runs=rows,
                        rounds=10,scroll=True,calibrated=True)
            result = report.score([data])
            return [r for r in result['verdicts'] if r['view']=='ours']
        for n in (50,80,125):
            self.assertEqual([r['verdict'] for r in compare(n)],['win','win'])
        for n in (0,126):
            rows = compare(n)
            self.assertEqual([r['verdict'] for r in rows],['no result','no result'])
            self.assertIn('distance' if not n else 'fewer',rows[0]['reason'])
        # A loss stays one, however far either of us went.
        for n in (50,100,300):
            self.assertEqual([r['verdict'] for r in compare(n,worse=True)],['loss','loss'])

    def test_host(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit):
                lib.require_runner()

    def test_reject_archive(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d, "standin.zip")
            archive.write_bytes(b"standin")
            for _, _, expected in prepare.SOURCES.values():
                with self.assertRaises(ValueError):
                    prepare.verify(archive, expected)

    def test_prepare_failure(self):
        for error in [prepare.ArchiveError("Checksum mismatch"), subprocess.CalledProcessError(1, ["ditto"]),
                      subprocess.TimeoutExpired(["curl"], 180), FileNotFoundError()]:
            with patch.object(prepare, "prepare", side_effect=[{'name': 'ours'}, error, {}, {'name': 'Code'}] + [{}]*5) as attempt:
                apps = prepare.prepare_all()
            self.assertEqual(attempt.call_count, len(lib.APPS) - len(lib.VIEWS))
            self.assertIn("error", apps["markedit"])
            self.assertEqual(apps["markedit"]["expected_sha256"], prepare.SOURCES["markedit"][2])
            if isinstance(error, prepare.ArchiveError):
                self.assertEqual(apps["markedit"]["error"], "Checksum mismatch")
            self.assertNotIn("sha256", apps["markedit"])
            self.assertEqual(apps["vscode"], {'name': 'Code'})
            self.assertEqual(apps['vscode-source']['name'], 'Code (source)')
            self.assertEqual(lib.bundle('ours-source'), lib.bundle('ours'))

    def test_unsigned(self):
        with patch.object(subprocess, 'run') as run:
            with self.assertRaisesRegex(prepare.ArchiveError, 'unsigned'):
                prepare.prepare('marktext')
            run.assert_not_called()
            run.return_value = subprocess.CompletedProcess([], 0, stderr='source=Developer ID')
            with self.assertRaisesRegex(prepare.ArchiveError, 'notarization'):
                prepare.check_bundle('zed', Path('Zed.app'), '1.33.0')

    def test_release(self):
        version, url, digest = prepare.SOURCES['release']
        self.assertEqual(version, '0.5.0')
        self.assertTrue(url.endswith('/v0.5.0/SimpleMD-0.5.0-mac-arm64.dmg'))
        self.assertEqual(digest, '879be3601a27fc1e10abe5b250f0587067e4998899ccbd6c4aee741fdca1f8aa')

    def test_kept_profile(self):
        with tempfile.TemporaryDirectory() as d, patch.object(lib, 'RUN', d), patch.object(lib, 'KEEP', True):
            for typing in (False, True):
                for start in range(3):
                    with lib.profile('vscode', 'small', f'note {start}', typing):
                        used = Path(lib.home('vscode'), 'cache')
                        self.assertEqual(used.exists(), start > 0 and not typing)
                        used.touch()
                        self.assertEqual(Path(lib.note('vscode', 'small')).read_text(), f'note {start}')
                    self.assertFalse(Path(d, 'vscode/profile').exists())
            with lib.profile('vscode', 'five', 'x'):
                self.assertFalse(Path(lib.home('vscode'), 'cache').exists())

    def test_left_out(self):
        with patch.object(subprocess, 'run', side_effect=AssertionError):
            for app in ('zed', 'marktext'):
                with self.assertRaises(prepare.ArchiveError):
                    prepare.prepare(app)

    def test_macdown_settings(self):
        with tempfile.TemporaryDirectory() as d, patch.object(prepare, 'RUN', d), patch.object(lib, 'RUN', d), \
                patch.object(subprocess, 'run') as run, patch.object(prepare, 'copy_image'), \
                patch.object(prepare, 'verify', return_value='0'), patch.dict(os.environ, clear=True), \
                patch.object(prepare, 'check_bundle', return_value={'identifier': 'app.macdown.macdown3000'}):
            Path(d, 'macdown.dmg').write_bytes(b'')
            with self.assertRaises(SystemExit):
                prepare.prepare('macdown')
            self.assertFalse(any('defaults' in c.args[0] for c in run.call_args_list))
            Path(d, 'macdown').rmdir()
            with patch.object(prepare, 'require_runner'):
                prepare.prepare('macdown')
            self.assertEqual(run.call_args.args[0], ['defaults', 'import', 'app.macdown.macdown3000', '-'])
            self.assertEqual(plistlib.loads(run.call_args.kwargs['input'])['firstVersionInstalled'], '3000.0.9')

    def test_image(self):
        with tempfile.TemporaryDirectory() as d, patch.object(prepare, 'require_runner'), \
                patch.object(subprocess, 'run') as run:
            root = Path(d)
            archive, app = root/'test.dmg', root/'Test.app'
            mount = root/'volume'
            (mount/app.name).mkdir(parents=True)
            for licensed in (True, False):
                run.reset_mock()
                run.return_value.stdout = plistlib.dumps({'Properties': {'Software License Agreement': licensed}})
                if licensed:
                    with self.assertRaisesRegex(prepare.ArchiveError, 'licence'):
                        prepare.copy_image(archive, app)
                    self.assertEqual(run.call_count, 1)
                    continue
                prepare.copy_image(archive, app)
                commands = [c.args[0] for c in run.call_args_list]
                self.assertEqual(commands[1][:5], ['hdiutil', 'attach', '-readonly', '-nobrowse', '-noautoopen'])
                self.assertEqual(run.call_args_list[1].kwargs['stdin'], subprocess.DEVNULL)
                self.assertEqual(commands[2], ['ditto', mount/app.name, app])
                self.assertEqual(commands[3], ['hdiutil', 'detach', mount])
                run.side_effect = [run.return_value, None, OSError(), None]
                with self.assertRaises(OSError):
                    prepare.copy_image(archive, app)
                self.assertEqual(run.call_args.args[0], commands[3])

    def test_strict_verification(self):
        with tempfile.TemporaryDirectory() as d, patch.object(lib, 'RUN', d), patch.object(prepare, 'RUN', d), \
                patch.object(subprocess, 'run') as run, patch.object(prepare, 'copy_image') as copy:
            for app in ('obsidian', 'release'):
                with self.subTest(app=app):
                    with patch.object(prepare, 'verify', side_effect=prepare.ArchiveError('checksum')):
                        with self.assertRaisesRegex(prepare.ArchiveError, 'checksum'):
                            prepare.prepare(app)
                    copy.assert_not_called()
                    Path(d, app).rmdir()
                    run.side_effect = [None, subprocess.CalledProcessError(1, ['codesign'])]
                    with patch.object(prepare, 'verify', return_value='digest') as verify:
                        with self.assertRaises(subprocess.CalledProcessError):
                            prepare.prepare(app)
                        verify.assert_called_once_with(Path(d, app+'.dmg'), prepare.SOURCES[app][2])
                    copy.assert_called_once_with(Path(d, app+'.dmg'), Path(lib.bundle(app)))
                    self.assertEqual(run.call_args.args[0],
                                     ['codesign', '--verify', '--deep', '--strict', Path(lib.bundle(app))])
                    run.side_effect = None
                    copy.reset_mock()

    def test_launch_commands(self):
        with tempfile.TemporaryDirectory() as d, patch.object(lib, 'RUN', d), patch.object(rounds, 'RUN', d), \
                patch.object(subprocess, 'Popen') as popen:
            popen.return_value.communicate.return_value = ('{"outcome":"ok"}', None)
            popen.return_value.returncode = 0
            for app in lib.APPS:
                for mode in ('word', 'memory', 'typing'):
                    rounds.launch(app, 'five', mode, 0, 'picture', 'stand-in')
                    args = popen.call_args.args[0]
                    self.assertEqual('--document' in args, app in ('markedit', 'macdown'))
                    self.assertEqual('--typing' in args, mode == 'typing')
                    self.assertEqual('--edit' in args, mode == 'typing' and app in ('release', 'ours'))
                    self.assertEqual('--memory' in args, mode == 'memory')
                    self.assertEqual('--picture' in args, mode != 'memory')
                    self.assertEqual('--last' in args, mode == 'word')
                    if mode == 'word':
                        self.assertEqual(args[args.index('--last')+1], f'{d}/pictures/{app}-five.png')
                        self.assertEqual(args[args.index('--capture')+1], '25000')
                    if app == 'markedit':
                        self.assertEqual(args[args.index('--')+2], lib.note(app, 'five'))
            popen.reset_mock()
            row = rounds.launch('ours', 'five', 'typing', 0, 'accessibility', '')
            self.assertEqual(row['outcome'], 'typing needs pictures')
            popen.assert_not_called()

    def test_same_notes(self):
        texts = lib.notes()
        self.assertEqual(len(texts['five'].encode()), 5_000_000)
        self.assertIn('<Card', texts['mdx'])
        self.assertEqual(texts['five'].count('Meadow'), 1)
        self.assertEqual(texts['five'][2499992:2500002], '\n\nMeadow\n\n')
        with tempfile.TemporaryDirectory() as d, patch.object(lib, "RUN", d):
            for app in lib.APPS:
                for kind, body in texts.items():
                    self.assertTrue(body.startswith('# ' + lib.WORD + ' '))
                    with lib.profile(app, kind, body):
                        path = Path(lib.note(app, kind))
                        self.assertEqual(path.read_bytes(), body.encode())
                        self.assertEqual(lib.env(app)['HOME'], lib.home(app))
                        self.assertNotIn('SIMPLEMD_BLOOD_HOME', lib.env(app))
                        self.assertEqual(lib.env(app)['CFFIXED_USER_HOME'], lib.home(app))
                        self.assertTrue(lib.command(app, kind)[0].startswith(lib.bundle(app)))
                        if app == 'ours-source':
                            self.assertEqual(lib.command(app, kind)[1], str(path)+':1')
                        if app == 'vscode-source':
                            settings = Path(d, app, 'profile/d/User/settings.json')
                            self.assertEqual(json.loads(settings.read_text())['workbench.editorAssociations'], {})
                        if app == 'vscode':
                            settings = Path(d, app, 'profile/d/User/settings.json')
                            self.assertNotEqual(json.loads(settings.read_text()).get('editor.accessibilitySupport'), 'off')
                            self.assertIn('*.md', json.loads(settings.read_text())['workbench.editorAssociations'])
                            lib.command(app, kind, typing=True)
                            self.assertEqual(json.loads(settings.read_text())['workbench.editorAssociations'], {})
                        if app == 'obsidian':
                            settings = path.parent/'.obsidian/workspace.json'
                            self.assertIn('"mode": "preview"', settings.read_text())
                            lib.command(app, kind, typing=True)
                            self.assertIn('"mode": "source"', settings.read_text())
                        if app in ('ours', 'release'):
                            config, = Path(lib.home(app), '.config').glob('*/config')
                            self.assertIn('auto-update = false', config.read_text())
                    self.assertFalse(path.exists())


if __name__ == '__main__':
    unittest.main()
