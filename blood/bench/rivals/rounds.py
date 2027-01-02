"""Run each app on the same three notes, one app at a time."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time

import lib
from lib import APPS, KINDS, NO_RECENTS, PROGRAM, RUN, STAND, WORD, command, env, notes, profile, require_runner

ROUNDS = 10
LETTERS = 60


def select_apps(data):
    for app, info in data['apps'].items():
        if 'error' in info:
            data['left_out'][app] = info['error']
        else:
            PROGRAM[app] = info['executable']


def order(apps, number, offset):
    """Balance positions and directed neighbors in the ten counted rounds."""
    n = len(apps)
    if not n:
        return apps
    if not number:
        return apps[offset%n:] + apps[:offset%n]
    # Williams design. For odd groups, reverse the second block of n rows.
    # At seven, ten rounds leave only three extra rows. The first seven
    # omit distance 5 and repeat distance 1. The last three cover every
    # missing pair, avoid distance 1 and never repeat a position or pair.
    if n == 7:
        if number <= n:
            row = [number+x for x in (0, 1, 2, 5, 4, 6, 3)]
        else:
            row = [(0,5,3,1,6,4,2), (1,0,2,4,3,6,5), (3,2,0,6,1,5,4)][number-8]
    elif n in (9, 11):
        # Larger than the scheduled sets. Keep one repeated distance per
        # row when there aren't ten more rounds for the reverse block.
        base = (0,2,1,6,3,7,5,8,4) if n == 9 else (0,1,2,5,9,7,6,3,8,4,10)
        row = [number+x for x in base] if number <= n else range(n)
    else:
        row = [number + ((i+1)//2 if i%2 else -i//2) for i in range(n)]
        if n%2 and ((number-1)//n)%2:
            row.reverse()
    return [apps[(x+offset)%n] for x in row]


def schedule(data, plan, checkpoint, trial=False):
    """Only commit the counted order once the warm-up exclusions are known."""
    if 'order' not in data:
        data['order'] = [list(key) for key in plan([0])]
        if checkpoint:
            checkpoint()
    yield from data['order']
    if not trial and not any(key[0] for key in data['order']):
        start = len(data['order'])
        data['order'].extend(list(key) for key in plan(range(1, ROUNDS+1)))
        if checkpoint:
            checkpoint()
        yield from data['order'][start:]


def positions(data):
    """One position per actual turn, including the attempt that failed."""
    mode = 'scroll' if data.get('part') == 'scroll' else 'word'
    planned = {}
    for number, kind, app, *_ in data['order']:
        if number:
            planned.setdefault(kind, set()).add(app)
    counts = {kind: {app: [0]*len(apps) for app in sorted(apps)} for kind, apps in planned.items()}
    turns = {}
    for r in data['runs']:
        if not r['round'] or r['mode'] != mode:
            continue
        kind, app = r['kind'], r['app']
        key = kind, r['round']
        index = turns.get(key, 0)
        turns[key] = index + 1
        counts[kind][app][index] += 1
    return counts


def print_positions(data, name):
    for kind, group in data.get('positions', {}).items():
        for app, counts in group.items():
            print(name, kind, app, 'turns by position, first to last', *counts)


def collect(data, apps, measure, offset, trial=False, deadline=None, checkpoint=None):
    rows = data['runs']
    excluded = data['left_out']
    missing = data.setdefault('missing', {k: {} for k in KINDS})
    no_typing = data.setdefault('no_typing', {})

    def plan(numbers):
        for i in numbers:
            for j, kind in enumerate(KINDS):
                active = [a for a in apps if a not in excluded and a not in missing[kind]]
                for app in order(active, i, offset+j):
                    yield i, kind, app

    for i, kind, app in schedule(data, plan, checkpoint, trial):
        modes = ['word'] if trial else ['word', 'memory']
        if not trial and kind == 'five' and app not in no_typing:
            modes.append('typing')
        for mode in modes:
            if app in excluded or app in missing[kind]:
                break
            prior = [r for r in rows if r['app'] == app and r['kind'] == kind]
            if any(r['round'] == i and r['mode'] == mode for r in prior):
                continue
            times = [r['word_ms'] for r in prior if r['mode'] == 'word']
            # Allow headroom for startup variation. Don't carry a slow first launch
            # into every memory run or all ten counted capture intervals.
            after = max(times[1:] or times, default=0) if mode == 'word' else times[-1]
            if deadline is not None and time.time() >= deadline:
                if mode == 'typing':
                    no_typing[app] = 'time limit'
                else:
                    missing[kind][app] = 'time limit'
                break
            # A notification can take the focus for a moment. Try the letters twice more, and keep what failed.
            for tries in range(3 if mode == 'typing' else 1):
                if tries:
                    data.setdefault('failed_tries', []).append(dict(row, round=i, app=app))
                try:
                    row = measure(app, kind, mode, after)
                except subprocess.TimeoutExpired:
                    row = dict(outcome='measurement timed out')
                except (OSError, subprocess.CalledProcessError, ValueError) as e:
                    row = dict(outcome='measurement failed', why=type(e).__name__)
                if row['outcome'] in ('ok', 'dialog'):
                    break
            row.update(app=app, kind=kind, mode=mode, round=i)
            rows.append(row)
            if mode == 'typing' and row['outcome'] not in ('ok', 'dialog'):
                no_typing[app] = row.get('why', row['outcome'])
            elif row['outcome'] in ('no word', 'no window'):
                missing[kind][app] = row['outcome']
            elif row['outcome'] != 'ok':
                excluded[app] = row.get('why', row['outcome'])
            elif row.get('covered'):
                excluded[app] = 'covered window'
            if checkpoint:
                checkpoint()
    if not trial:
        data['positions'] = positions(data)


def check_control(row, draws):
    # Compare frame numbers, not callback counts. Draws right at either edge
    # may be recorded just outside the scoring window. Use the drained stream.
    if 'start_ms' not in row:
        return
    start = row['start_ms']
    painted = {serial for serial, t in draws if start <= t < start+5000}
    captured = set(row['frame_ids'])
    # Like the recorder: the draws in the middle of their refresh, so that a tremble is no miss.
    turns = [(t-start)*120/1000*2*math.pi for _, t in draws if start <= t < start+5000]
    first = math.atan2(sum(map(math.sin, turns)), sum(map(math.cos, turns)))/(2*math.pi) % 1 - .5
    painted_ticks = {math.floor((t-start)*120/1000 - first) for _, t in draws}
    row.update(draws=draws, empty_draw_ticks=sorted(set(range(600))-painted_ticks),
               draw_misses=len(set(range(600))-painted_ticks),
               capture_misses=len(painted-captured), missing_ids=sorted(painted-captured))
    if row['outcome'] == 'ok' and row['draw_misses'] + row['capture_misses'] >= 12:
        row['outcome'] = 'control lost at least 2% of pictures'


def launch(app, kind, mode, after, reader, body, guard=None, audit=False, on_exit=None):
    args = [RUN+'/measure', '--word', WORD]
    if audit:
        args.append('--check-files')
    if mode == 'scroll':
        args += ['--scroll', '--after', str(after)]
        if app == 'macdown':
            args.append('--split')
    if mode == 'calibrate':
        trace = Path(RUN, app, 'profile', 'draws.log')
        args += ['--calibrate', '--log', str(trace)]
    if reader == 'unavailable':
        return dict(outcome='window text unavailable')
    if reader == 'picture' and mode != 'memory':
        args.append('--picture')
    if app in ('markedit', 'macdown'):
        args.append('--document')
    if mode == 'word' and reader == 'picture' and not app.startswith('standin-'):
        pictures = lib.direct_directory(Path(RUN, 'pictures'),RUN)
        pictures.mkdir(exist_ok=True)
        duration = min(25000, max(5000, 2500 + 1.6*after)) if after else 25000
        args += ['--last', str(lib.direct_file(pictures/f'{app}-{kind}.png',RUN)), '--capture', str(duration)]
    if mode == 'typing':
        if reader != 'picture':
            return dict(outcome='typing needs pictures')
        args += ['--typing', '--after', str(after)]
        if app in ('ours', 'release'):
            args.append('--edit')
    if mode == 'memory':
        args.append('--memory')
    if app.startswith('standin-'):
        args += ['--limit', '6']
    else:
        args += ['--front']
    if app in NO_RECENTS:
        args.append('--no-recents')
    with profile(app, kind, body, mode == 'typing'):
        for k, v in env(app).items():
            args += ['--env', f'{k}={v}']
        target = [RUN+'/moving'] if mode == 'calibrate' else command(app, kind, typing=mode == 'typing')
        if mode == 'calibrate':
            lib.direct_file(trace,RUN)
        if guard:
            guard()
        p = subprocess.Popen(args + ['--'] + target, stdout=subprocess.PIPE,
                             text=True, start_new_session=True, cwd=env(app)['HOME'])
        output = None
        try:
            end = time.monotonic() + 130
            while True:
                try:
                    output = p.communicate(timeout=.55 if guard else 130)[0]
                    break
                except subprocess.TimeoutExpired:
                    if not guard or time.monotonic() >= end:
                        raise
                    guard()
            if guard:
                guard()
            if p.returncode:
                raise subprocess.CalledProcessError(p.returncode, p.args)
        except BaseException:
            # Let the native tool close the app first. Reap its group if the tool hung or crashed.
            if p.poll() is None:
                p.terminate()
            if output is None:
                try:
                    if on_exit:
                        output = p.communicate(timeout=10)[0]
                    else:
                        p.wait(10)
                except subprocess.TimeoutExpired:
                    pass
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            if output and on_exit:
                try:
                    receipt = json.loads(output)
                except ValueError:
                    pass  # No authority to clean without a valid launch record.
                else:
                    on_exit(receipt)
            raise
        row = json.loads(output)
        if on_exit:
            on_exit(row)
        row.pop('program', None)
        if mode == 'calibrate' and 'start_ms' in row:
            draws = []
            for line in trace.read_text(errors='replace').splitlines():
                fields = line.split()
                if len(fields) == 3 and fields[0] == 'draw':
                    draws.append((int(fields[1]), float(fields[2])))
            check_control(row, draws)
        if not audit:
            row.pop('outside', None)
        return row


def machine():
    def sysctl(key):
        return subprocess.check_output(['sysctl', '-n', key], text=True).strip()
    return dict(boot=hashlib.sha256(sysctl('kern.bootsessionuuid').encode()).hexdigest()[:16],
                model=sysctl('hw.model'), cpu=sysctl('machdep.cpu.brand_string'),
                cores=int(sysctl('hw.logicalcpu')), ram_bytes=int(sysctl('hw.memsize')),
                macos=platform.mac_ver()[0], arch=platform.machine(), image=os.getenv('ImageVersion'))


def main():
    require_runner()
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--try', dest='trial', action='store_true')
    parser.add_argument('standins', nargs='*')
    args = parser.parse_args()
    if args.standins and (not args.trial or any(a[8:] not in STAND or not a.startswith('standin-') for a in args.standins)):
        parser.error('Expected stand-ins for a trial')
    reader = subprocess.check_output([RUN+'/measure', '--reader'], text=True).strip()
    texts = notes()
    data = dict(commit=os.environ['GITHUB_SHA'], machine=machine(), reader=reader, kept_profiles=lib.KEEP,
                notes={k: dict(bytes=len(v), sha256=hashlib.sha256(v.encode()).hexdigest()) for k,v in texts.items()},
                runs=[], left_out={})
    if not args.standins:
        data['apps'] = json.loads(Path(RUN, 'apps.json').read_text())
        select_apps(data)
    elif args.out.exists():
        data = json.loads(args.out.read_text())

    def measure(app, kind, mode, after):
        return launch(app, kind, mode, after, reader, texts[kind])

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    # The Mac creates RUN before the build. Reserve time for the last launch and upload.
    deadline = Path(RUN).stat().st_birthtime + 170 * 60
    def checkpoint():
        temp = args.out.with_suffix('.tmp')
        temp.write_text(json.dumps(data, indent=2))
        temp.replace(args.out)

    collect(data, args.standins or APPS, measure, int(os.getenv('MAC_NUMBER', 1))-1, args.trial, deadline, checkpoint)
    checkpoint()
    print_positions(data, 'hosted')


if __name__ == '__main__':
    main()
