"""Home and open trace checks on generated files. No live tracing."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import apart
import homes
import lib
import local


class Apart(unittest.TestCase):
    def test_trace(self):
        home = Path('/Users/runner')
        name = 'Library/Application Support/obsidian/a b'
        line = '10:20:30.100123  openat  F=20 (R__________) '+str(home)+'/'+name+'    0.000132 W Obsidian.400'
        self.assertEqual(apart.opened(line, home), name)
        self.assertIsNone(apart.opened(line.replace('openat', 'stat64'), home))
        self.assertIsNone(apart.opened(line.replace('runner', 'else'), home))
        self.assertEqual(apart.opened(line.split('0.000132')[0], home), '')

    def test_processes(self):
        home = Path('/Users/runner')
        trace = apart.Trace(home)
        trace.process = Mock(stdout=[f'10:20:30.100123 openat F=20 {home}/a b    0.000132 {who}\n'
                                    for who in ('W Code Helper (Re.400','mdworker.99','unknown','')])
        trace.read()
        self.assertEqual(trace.processes,{'a b':{'Code Helper (Re','mdworker',None}})

    def test_sealed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(['/usr/bin/openssl', 'genrsa', '-out', root/'key', '2048'], check=True, capture_output=True)
            subprocess.run(['/usr/bin/openssl', 'rsa', '-in', root/'key', '-pubout', '-out', root/'apart.pub'],
                           check=True, capture_output=True)
            (root/'zed.tar').write_bytes(b'app'*70000)
            with patch.object(lib, 'HERE', tmp):
                apart.seal(root/'zed.tar')
            self.assertFalse((root/'zed.tar').exists())
            self.assertNotIn(b'appapp', (root/'zed.tar.sealed').read_bytes())
            apart.unseal(root, root/'key')
            self.assertEqual((root/'zed.tar').read_bytes(), b'app'*70000)

    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(lib, 'RUN', tmp), \
                patch.object(apart, 'Trace') as trace, patch.object(apart.time, 'sleep'), \
                patch.object(apart.rounds, 'launch') as launch:
            home = Path(tmp).resolve()/'user'
            apps = {app:{} for app in lib.APPS}
            roots = apart.data_paths(apps)
            apart.seed(home, roots)
            for path in homes.PRIVATE:
                self.assertTrue((home/path).exists())
            for path in roots:
                self.assertTrue((home/path).is_file() or (home/path/'sample.txt').is_file())
            sample = '.vscode/sample.txt'
            def simulate(*args, **kwargs):
                (home/sample).write_text('changed')
                (home/'other').touch()
                return dict(outcome='ok', programs=['Code','Code Helper (Renderer)'], outside=[str(home/'Library/Preferences/md.obsidian.plist')])
            launch.side_effect = simulate
            reader = trace.return_value.__enter__.return_value
            other = 'Library/Application Support/obsidian/owner'
            unproven = other+'2'
            helper = Path(lib.bundle('vscode'))/'Contents/Frameworks/Brief Helper'
            helper.parent.mkdir(parents=True)
            helper.touch(mode=0o755)
            brief = '.vscode/brief'
            reader.traced, reader.paths = True, {sample,other,unproven,brief}
            reader.processes = {sample:{'Code Helper (Re'},other:{'mdworker','lsd','sharedfilelistd'},unproven:{None,'unknown'},brief:{'Brief Hel'}}
            result = apart.inspect('vscode', home, roots, 'small')
            self.assertEqual(result['changed'], [sample])
            self.assertEqual(result['home_changes']['other'], 'new')
            self.assertIn('mdworker',result['services'])
            self.assertEqual(result['opened_data'], [brief,sample, 'Library/Preferences/md.obsidian.plist'])
            self.assertEqual(result['opened_by_app'],result['opened_data'])
            self.assertEqual(result['unproven'],[unproven])
            self.assertIn(other,result['opened'])
            self.assertFalse(result['picture'])
            self.assertTrue(launch.call_args.kwargs['audit'])

    def test_required_proof(self):
        ok = dict(outcome='ok', second_start='ok', traced=True, picture=True, changed=[], opened_data=[], opened_by_app=[], unproven=[])
        listed = homes.RECENT+'com.microsoft.vscode.sfl4'
        for field in ('outcome', 'second_start', 'traced', 'picture', 'changed', 'opened_by_app'):
            with tempfile.TemporaryDirectory() as tmp, patch.object(Path, 'home', return_value=Path(tmp)), \
                    patch.object(local.diary, 'prepare_set', return_value={}), patch.object(local.prepare, 'compile_measure'), \
                    patch.object(local.homes, 'state', return_value={}), patch.object(local, 'unpack', side_effect=lambda *args: {'name':'app'}), patch('builtins.print'):
                root = Path(tmp)
                apps = {app: dict(name=app) for app in lib.APPS}
                checks = dict.fromkeys(lib.APPS, ok)
                for name in ('Library/Caches/Code/a', listed):
                    (root/name).parent.mkdir(parents=True)
                    (root/name).touch()
                checks['vscode-source'] = dict(ok, changed=['Library/Caches/Code/a'])  # exists, not put back
                checks['zettlr'] = dict(ok, changed=[listed, 'Library/Preferences/com.zettlr.app.plist'])  # put back, new
                code = 'Library/Application Support/Code'
                checks['markedit'] = dict(ok, opened_by_app=[code+'/User/x'])
                checks['macdown'] = dict(ok, opened_by_app=[code], unproven=[code+'/other'])
                checks['obsidian'] = {k:v for k,v in ok.items() if k != field}
                local.save(root/'apart.json', dict(recipe=local.recipe(), commit='a', apps=apps, checks=checks))
                local.prepare_local(root/'new', root)
                ready = local.load(root/'new/ready.json')['apps']
                self.assertIn('error', ready['obsidian'])
                self.assertIn('error', ready['vscode'])
                self.assertIn('error', ready['vscode-source'])
                self.assertIn('error', ready['release'])
                self.assertNotIn('error', ready['zettlr'])
                self.assertNotIn('error', ready['ours'])
                self.assertIn('error', ready['markedit'])
                self.assertIn('error', ready['macdown'])
                found = local.load(root/'new/ready.json')['checks']
                self.assertEqual(found['macdown']['unproven'],[code+'/other'])
                self.assertEqual(found['markedit']['opened_by_app'],[code+'/User/x'])


if __name__ == '__main__':
    unittest.main()
