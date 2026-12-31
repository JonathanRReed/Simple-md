"""Headless checks. Never open an app or download anything."""
from pathlib import Path
import json
import os
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import lib
import prepare


class Inputs(unittest.TestCase):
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
            with patch.object(prepare, "prepare", side_effect=[{}, error, {}, {}, {}]) as attempt:
                apps = prepare.prepare_all()
            self.assertEqual(attempt.call_count, len(lib.APPS))
            self.assertIn("error", apps["markedit"])
            self.assertEqual(apps["markedit"]["expected_sha256"], prepare.SOURCES["markedit"][2])
            if isinstance(error, prepare.ArchiveError):
                self.assertEqual(apps["markedit"]["error"], "Checksum mismatch")
            self.assertNotIn("sha256", apps["markedit"])
            self.assertEqual(apps["vscode"], {})

    def test_release(self):
        version, url, digest = prepare.SOURCES['release']
        self.assertEqual(version, '0.5.0')
        self.assertTrue(url.endswith('/v0.5.0/SimpleMD-0.5.0-mac-arm64.dmg'))
        self.assertEqual(digest, '879be3601a27fc1e10abe5b250f0587067e4998899ccbd6c4aee741fdca1f8aa')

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
