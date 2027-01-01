"""Generated strips and a silent test movie. Never start an app or capture a screen."""
from contextlib import nullcontext
import csv
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import eye
import read_clock


def strip(ms, scale=1, bad_parity=False):
    gray = ms ^ (ms >> 1)
    bits = [int(b) for b in f'{gray:040b}'[::-1]]
    bits = [1, *bits, sum(bits) % 2 ^ bad_parity]
    white = b'\xff'*scale
    blank = white*856

    def line(invert):
        squares = b''.join(bytes([255*(bit == invert)])*8*scale for bit in bits)
        return white*24 + squares + white*160 + squares

    return blank*scale + line(0)*(8*scale) + blank*(2*scale) + line(1)*(8*scale) + blank*(21*scale)


class Eye(unittest.TestCase):
    def test_clock(self):
        rng = random.Random(17)
        for scale in (1, 2):
            for ms in [0, 1, 2**40-1] + [rng.getrandbits(40) for _ in range(100)]:
                self.assertEqual(read_clock.decode(strip(ms, scale), 856*scale, scale), ms)
                self.assertIsNone(read_clock.decode(strip(ms, scale, True), 856*scale, scale))

    def test_blend_and_tear(self):
        a, b = strip(65534), strip(65551)
        for weight in (.25, .5, .75):
            mixed = bytes(round(weight*x+(1-weight)*y) for x,y in zip(a,b))
            self.assertIsNone(read_clock.decode(mixed, 856, 1))
        self.assertIsNone(read_clock.decode(a[:8560]+b[8560:], 856, 1))
        self.assertIsNone(read_clock.decode(bytes(x if i%856 < 428 else b[i] for i,x in enumerate(a)), 856, 1))
        self.assertIsNone(read_clock.decode(bytes(856*40), 856, 1))

    def test_movie(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw, movie = root/'raw.mov', root/'start-01.mov'
            values = [70000, 70200, 70400, 70600, 70800, 71000, 71200, 71400, 71600, 71800, 72000]
            pictures = b''.join(strip(t, 2, bad_parity=i == 2) for i, t in enumerate(values))
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '1712x80',
                            '-r', '5', '-i', '-', '-metadata', 'title=obsidian 70123', '-c:v', 'libx264',
                            '-pix_fmt', 'yuv420p', '-crf', '14', raw], input=pictures, check=True)
            entry = dict(row=dict(launch_uptime_ms=70123, word_ms=150))
            with patch.object(eye.random, 'uniform', return_value=1000):
                eye.save_movie(raw, movie, dict(width_pt=856, height_pt=40), entry)
            self.assertNotIn(b'obsidian', movie.read_bytes())
            out = root/'frames'
            read_clock.extract(movie, out)
            with (out/'index.csv').open() as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 8)
            self.assertEqual(len(list(out.glob('*.png'))), len(rows))
            for i, row in enumerate(rows):
                self.assertTrue((out/f'{i+1:06}.png').is_file())
                self.assertEqual(row, dict(frame=str(i+1), clock_ms=str(values[i]) if i != 2 else '',
                                           parity_ok='0' if i == 2 else '1'))

    def test_order(self):
        with patch.object(eye.random, 'shuffle', side_effect=lambda apps: apps.reverse()) as shuffle:
            starts = list(eye.order())
        self.assertEqual(shuffle.call_count, 3)
        self.assertEqual(starts[:7], [(0, app, None) for app in eye.APPS])
        self.assertEqual([m for _, _, m in starts[7:]], [f'start-{i:02}.mov' for i in range(1, 25)])
        for number in (1, 2, 3):
            self.assertEqual([app for n, app, _ in starts if n == number], [eye.CONTROL, *reversed(eye.APPS)])

    def test_wait(self):
        with patch.object(eye.time, 'sleep') as sleep, patch.object(eye.os, 'cpu_count', return_value=2), \
                patch.object(eye.os, 'getloadavg', return_value=(1.72,)) as load:
            self.assertEqual(eye.settle(), 1.72)
            self.assertEqual(sum(c.args[0] for c in sleep.call_args_list), 60)
            sleep.reset_mock()
            load.return_value = (1.71,)
            self.assertEqual(eye.settle(), 1.71)
            sleep.assert_called_once_with(2)

    def test_recorder_choice(self):
        with patch.object(eye, 'recording', return_value=nullcontext()), patch.object(eye.time, 'sleep'), \
                patch.object(eye, 'check_movie') as check, patch.object(subprocess, 'run') as devices:
            devices.return_value.stderr = '[3] Capture screen 0'
            check.return_value = ([], 59)
            self.assertEqual(eye.recorder(Path('.'), {'hz': 60})[1], 'screencapture')
            devices.assert_not_called()
            for problem in (ValueError('No clock'), ([], 30)):
                check.side_effect = [problem, ([], 58)]
                _, name, command = eye.recorder(Path('.'), {'hz': 60})
                self.assertEqual(name, 'ffmpeg')
                self.assertIn('3:none', command)
                self.assertIn('-an', command)

    def test_separate(self):
        def launch(app, kind, mode, after, reader, note, on_exit):
            self.assertEqual((mode, reader), ('word', 'picture'))
            self.assertTrue(note.startswith('# Sunflower by the water'))
            if app == 'zettlr':
                raise RuntimeError('failed to launch')
            if app == eye.CONTROL:
                log = root/app/'kept-probe/h/paint'
                log.parent.mkdir(parents=True, exist_ok=True)
                log.write_text('onscreen 123460\npaint 123660\n')
            row = dict(outcome='ok', launch_uptime_ms=123456, program=app, word_ms=207)
            on_exit(row)
            row.pop('program')
            return row

        with tempfile.TemporaryDirectory() as tmp, patch.object(eye.rounds, 'launch', side_effect=launch), \
                patch.object(eye, 'settle', return_value=1), patch.object(eye, 'recording', return_value=nullcontext()), \
                patch.object(eye, 'save_movie', side_effect=lambda raw, dest, *_: dest.write_bytes(b'film')):
            root = Path(tmp).resolve()
            self.assertFalse(eye.collect(root, root, {}, {}, (60, 'recorder', [])))
            rows = json.loads((root/'tool/rows.json').read_text())
            self.assertEqual(len(rows), 31)
            self.assertEqual(sum(r.get('error') == 'failed to launch' for r in rows), 4)
            movies = root/'movies'
            names = {r['movie'] for r in rows if r['movie'] and 'error' not in r}
            self.assertEqual({p.name for p in movies.iterdir()}, names | {'READ-ME.txt'})
            text = (movies/'READ-ME.txt').read_text()
            self.assertIn('Sunflower by the water', text)
            for app in [*eye.APPS, eye.CONTROL]:
                self.assertNotIn(app, text.lower())
            self.assertNotRegex(text, r'\d{3}|word_ms|launch|result')
            for r in rows:
                if 'error' not in r:
                    self.assertEqual(r['row']['program'], r['app'])
                    if r['movie']:
                        self.assertEqual((movies/r['movie']).read_bytes(), b'film')
                    if r['app'] == eye.CONTROL:
                        self.assertEqual(r['row']['events_ms']['paint'], 204)

    def test_hosted(self):
        env = dict(GITHUB_ACTIONS='true', RUNNER_OS='macOS', RUNNER_ENVIRONMENT='github-hosted')
        for key in env:
            with patch.dict(os.environ, {**env, key: ''}, clear=True), patch.object(eye, 'prepare_apps') as prepare:
                with self.assertRaisesRegex(SystemExit, 'Only on a hosted Mac'):
                    eye.main()
                prepare.assert_not_called()
                with self.assertRaisesRegex(SystemExit, 'Only on a hosted Mac'):
                    with eye.recording([], None):
                        self.fail('recorder started')


if __name__ == '__main__':
    unittest.main()
