"""Record the desktop on a disposable hosted Mac. Keep the measurements separate."""
from contextlib import contextmanager, nullcontext
import os
from pathlib import Path
import random
import re
import select
import signal
import subprocess
import time

import diary
import lib
import local
import prepare
import read_clock
import rounds

APPS = ('ours', 'markedit', 'macdown', 'obsidian', 'zettlr', 'vscode', 'vscode-source')
CONTROL = diary.STANDINS[0]
README = """The heading is "Sunflower by the water".

The digits show the Mac's uptime in whole milliseconds when the clock was drawn.
The clock redraws on each screen refresh. Both sides show the same number.
Read the top row left to right, with black for one and white for zero.
After the black marker come 40 Gray code bits, low bit first, then even parity.
The bottom row reverses the colors. Skip a reading if the copies disagree,
the squares blend or the parity check fails.
"""


def order():
    for app in APPS:
        yield 0, app, None
    for number in range(1, 4):
        apps = [*APPS, CONTROL]
        random.shuffle(apps)
        for i, app in enumerate(apps, 1):
            yield number, app, f'start-{(number-1)*len(apps)+i:02}.mov'


def settle():
    for _ in range(30):
        time.sleep(2)
        load = os.getloadavg()[0]
        if load < .86*os.cpu_count():
            break
    return load


def prepare_apps(root, temp):
    shipping = Path(lib.bundle('ours'))
    local.configure(root)
    local.prepare_local(root, temp/'apps', rehearsal=True)
    apps = local.load(root/'ready.json')['apps']
    if 'error' not in apps['ours']:
        try:
            dest = Path(lib.bundle('ours'))
            dest.parent.mkdir()
            subprocess.run(['ditto', shipping, dest], check=True, timeout=90)
            info = prepare.check_bundle('ours', dest, apps['ours']['version'])
            exe = 'Contents/MacOS/'+info['executable']
            prepare.verify(dest/exe, prepare.verify(shipping/exe))
            subprocess.run(['/System/Library/Frameworks/CoreServices.framework/Frameworks/'
                            'LaunchServices.framework/Support/lsregister', '-f', shipping], check=True, timeout=30)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            apps['ours']['error'] = 'build preparation failed: '+type(error).__name__
    rounds.select_apps(dict(apps=apps, left_out={}))
    lib.STAND['text'] = ('delay', 200, 0)
    os.environ['LOCAL_MEASURE'] = 'quiet'
    return {app: info['error'] for app, info in apps.items() if 'error' in info}


@contextmanager
def clock(binary):
    with subprocess.Popen([binary], stdout=subprocess.PIPE) as proc:
        try:
            if not select.select([proc.stdout], [], [], 10)[0]:
                raise RuntimeError('Clock did not start')
            width, height, hz = map(int, proc.stdout.readline().split())
            yield dict(width_pt=width, height_pt=height, hz=hz)
        finally:
            proc.terminate()


@contextmanager
def recording(command, path):
    if not diary.hosted():
        raise SystemExit('Only on a hosted Mac')
    path.unlink(missing_ok=True)
    with subprocess.Popen([*command, path], stdin=subprocess.PIPE) as proc:
        try:
            time.sleep(1.5)
            if proc.poll() is not None:
                raise RuntimeError('Recorder did not start')
            yield
        finally:
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise


def check_movie(path, screen):
    width, height = read_clock.dimensions(path)
    if (width, height) not in [(s*screen['width_pt'], s*screen['height_pt']) for s in (1, 2)]:
        raise ValueError('Not the whole screen')
    stamps = list(read_clock.frames(path))
    valid = [n for n in stamps if n is not None]
    if len(valid) < 2 or valid[-1] <= valid[0] or len(valid) < .9*len(stamps):
        raise ValueError('Unreadable clock')
    return stamps, 1000*(len(set(valid))-1)/(valid[-1]-valid[0])


def recorder(temp, screen):
    path = temp/'probe.mov'
    hz = screen['hz']
    best = None
    for name in ('screencapture', 'ffmpeg'):
        try:
            if name == 'screencapture':
                command = ['screencapture', '-v', '-x', '-D', '1', '-T', '0']
            else:
                devices = subprocess.run(['ffmpeg', '-f', 'avfoundation', '-list_devices', 'true', '-i', ''],
                                         capture_output=True, text=True, timeout=15).stderr
                index = re.search(r'\[(\d+)\] Capture screen 0', devices)
                if not index:
                    continue
                command = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'avfoundation', '-framerate', str(hz),
                           '-i', index[1]+':none', '-an', '-c:v', 'libx264', '-preset', 'ultrafast',
                           '-crf', '12', '-pix_fmt', 'yuv420p', '-fps_mode', 'passthrough']
            with recording(command, path):
                time.sleep(1)
            _, rate = check_movie(path, screen)
            if not best or rate > best[0]:
                best = rate, name, command
            if rate >= .9*hz:
                break
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
            pass
    if not best:
        raise RuntimeError('No usable recording of the clock')
    return best


def save_movie(raw, dest, screen, entry):
    stamps, entry['clock_hz'] = check_movie(raw, screen)
    row = entry.get('row', {})
    launch = row.get('launch_uptime_ms')
    if launch is not None and not any(t is not None and t < launch for t in stamps):
        raise ValueError('No picture before launch')
    count = len(stamps)
    if launch is not None and 'word_ms' in row:
        # The tool reads its pictures after recording. Keep a little extra at
        # the end so the last frame doesn't give away its exact reading.
        end = launch + row['word_ms'] + random.uniform(950, 1250)
        count = next((i for i, t in enumerate(stamps, 1) if t is not None and t >= end), None)
        if count is None:
            raise ValueError('Recording stopped early')
    cut = raw.with_name('cut.mov')
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', raw, '-map', '0:v:0',
                    '-map_metadata', '-1', '-map_metadata:s:v', '-1', '-an', '-c:v', 'libx264', '-preset', 'ultrafast',
                    '-crf', '0', '-fps_mode', 'passthrough', '-frames:v', str(count), cut], check=True, timeout=60)
    if list(read_clock.frames(cut)) != stamps[:count]:
        raise ValueError('Frames changed during export')
    cut.replace(dest)


def launch(root, app, note, entry, prior):
    kind = 'probe' if app == CONTROL else 'small'
    log = root/app/'kept-probe/h/paint'
    if app == CONTROL:
        log.unlink(missing_ok=True)
    row = rounds.launch(app, kind, 'word', prior.get(app, 0), 'picture', note,
                        on_exit=lambda result: entry.update(row=result.copy()))
    if row['outcome'] == 'ok':
        prior[app] = row['word_ms']
    else:
        entry['error'] = row['outcome']
    if app == CONTROL:
        entry['row'].update(test='delay', delay_ms=200, events_ms={
            key: float(value)-row['launch_uptime_ms'] for key, value in
            (line.split() for line in log.read_text().splitlines())})
        if 'paint' not in entry['row']['events_ms']:
            raise ValueError('Missing paint')


def collect(root, temp, screen, errors, choice):
    rate, name, command = choice
    movies, tool = temp/'movies', temp/'tool'
    movies.mkdir()
    tool.mkdir()
    (movies/'READ-ME.txt').write_text(README)
    note = lib.notes()['small']
    raw = temp/'raw.mov'
    rows = []
    prior = {}
    for number, app, movie in order():
        entry = dict(round=number, app=app, movie=movie, screen=screen, cores=os.cpu_count(),
                     recorder=name if movie else None, probe_hz=rate)
        rows.append(entry)
        try:
            if app in errors:
                entry['error'] = errors[app]
                continue
            entry['load'] = settle()
            with recording(command, raw) if movie else nullcontext():
                launch(root, app, note, entry, prior)
            if movie:
                save_movie(raw, movies/movie, screen, entry)
        except Exception as error:
            entry['error'] = str(error) if isinstance(error, (ValueError, RuntimeError)) else type(error).__name__
        finally:
            local.save(tool/'rows.json', rows)
    return all('error' not in row for row in rows if row['movie'])


def main():
    if not diary.hosted():
        raise SystemExit('Only on a hosted Mac')
    temp = Path(os.environ['RUNNER_TEMP']).resolve()
    root = Path('/tmp/night').resolve()
    # Keep child output and measurement details out of the public log.
    with open(os.devnull, 'w') as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
    stage = 'prepare apps'
    try:
        errors = prepare_apps(root, temp)
        stage = 'start clock'
        with clock(temp/'clock') as screen:
            stage = 'check recorder'
            choice = recorder(temp, screen)
            stage = 'record starts'
            if not collect(root, temp, screen, errors, choice):
                raise SystemExit(1)
    except Exception as error:
        (temp/'tool').mkdir(exist_ok=True)
        local.save(temp/'tool/failure.json', dict(stage=stage, error=type(error).__name__))
        raise


if __name__ == '__main__':
    main()
