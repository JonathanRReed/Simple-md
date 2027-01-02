"""Known paints, allocations and control draws. Only rehearse runs this on a hosted Mac."""
import math
import os
from pathlib import Path
import sys
import time

import diary
import lib
import local
import rounds


# Rehearsal 3 at 60 Hz had 44-87 ms initial blind intervals. Six
# refreshes (100 ms) bound a first-picture hit. Once recording, the
# six observed adjacent brackets were 15-18 ms. Allow two ticks + 5 ms.
MAX_FIRST_MS = 100
MAX_MEMORY_ERROR_MB = 5
# A counted set starts below load 12 on 14 cores. Judge the known answers at the same
# load per core: a hosted Mac has three and is often far above that.
LOAD_PER_CORE = 12/14
LOAD_WAIT_S = 600


def settle(budget, sleep=time.sleep, load=os.getloadavg):
    """Wait for that load. Returns the seconds left for the other starts. The limits stay the same without it."""
    while budget > 0 and load()[0] >= LOAD_PER_CORE*os.cpu_count():
        sleep(5)
        budget -= 5
    return budget


def known_answer(row):
    """Compare display timestamps with the test window's independent clock."""
    failures = []
    try:
        hz = row['screen_hz']
        if hz not in (60,120):
            return dict(failures=['unknown refresh rate'])
        frame = 1000/hz
        onscreen, paint = (row['events_ms'][key] for key in ('onscreen','paint'))
        first, prior = row['first_picture_ms'], row['previous_picture_ms']
        absent, window = row['last_no_window_ms'], row['window_ms']
        early, late = row['earliest_ms'], row['latest_ms']
        gap, width = first-absent, late-early
        error = late-paint
        if not all(math.isfinite(t) for t in (early,late,window,absent,first,paint,onscreen)):
            return dict(failures=['invalid timestamp'])
        if row['outcome'] != 'ok' or not 0 <= absent <= window <= (first if prior is None else min(first,late)) <= late:
            failures.append('invalid capture order')
        if not math.isfinite(row['first_gap_ms']) or abs(row['first_gap_ms']-gap) > 1e-6 or gap > MAX_FIRST_MS:
            failures.append('bad first gap')
        if abs(window-onscreen) > 2*frame or absent > onscreen+5:
            failures.append('late window detection')
        if not 0 <= paint-onscreen-row['delay_ms'] <= 2*frame:
            failures.append('test app painted off schedule')
        if (early != (absent if prior is None else prior) or late != row['word_ms'] or
                not math.isfinite(row['word_step_ms']) or abs(row['word_step_ms']-width) > 1e-6):
            failures.append('bad bounds')
        if prior is None:
            if late != first or row['delay_ms'] > MAX_FIRST_MS:
                failures.append('missing previous picture')
        elif not absent <= prior < late:  # a picture from before the switch counts from its old time
            failures.append('invalid previous picture')
        limit = MAX_FIRST_MS if prior is None else 2*frame+5
        if not 0 <= width <= limit:
            failures.append('bracket too wide')
        if error < -1 or (prior is not None and error > 2*frame+5):
            failures.append('missed paint')
        if early > paint+2*frame or late < paint:
            failures.append('bracket outside paint interval')
    except (KeyError,TypeError,ValueError):
        return dict(failures=['missing or invalid timing evidence'])
    return dict(failures=failures, error_ms=error, allowed_ms=limit, bracket_ms=width,
                onscreen_to_first_picture_ms=first-onscreen, truth_ms=[paint,paint+2*frame], test_onscreen_ms=onscreen, test_paint_ms=paint)


def unscheduled(log, row):
    try:
        events = dict(line.split() for line in log.read_text().splitlines())
        late = float(events['paint'])-float(events['onscreen'])-row['delay_ms']
        return late > 2000/row['screen_hz']
    except (OSError,KeyError,ValueError):
        return False  # Judge a broken start as it is.


def delays(run):
    for delay in (50, 200, 1000):
        run('delay',delay,warmup=True)
    for _ in range(3):
        for delay in (50, 200, 1000):
            for attempt in range(3):
                # Without a paint on time there is no known answer to compare with.
                # Only the test window's own clock decides that, never the recorder's error.
                if run('delay', delay, again=attempt<2):
                    break


def rehearse(root):
    if not diary.hosted() or root != Path('/tmp/night').resolve():
        raise SystemExit('Only on the disposable rehearsal Mac')
    local.configure(root)
    os.environ['LOCAL_MEASURE'] = 'quiet'
    app = diary.STANDINS[0]
    note = lib.notes()['small']
    proof = dict(starts=[], calibrations=[], apps=[app], skipped={'scroll':{}}, scroll=True, load_wait_left_s=LOAD_WAIT_S)
    errors = []

    def save():
        local.save(root/'recorder.json', dict(proof, failures=errors))

    def require(ok, message):
        if not ok:
            errors.append(message)
            print('FAIL', message, flush=True)

    def run(kind, delay=0, mb=0, mode='word', after=0, warmup=False, again=False):
        lib.STAND['text'] = (kind, delay, mb)
        log = root/app/'kept-probe/h/paint'
        log.unlink(missing_ok=True)
        if kind == 'delay' and not warmup:
            proof['load_wait_left_s'] = settle(proof['load_wait_left_s'])
        row = rounds.launch(app, 'probe', mode, after, 'picture', note)
        row.update(test=kind, delay_ms=delay, allocated_mb=mb)
        if warmup:
            row['test'] = 'warm-up, not judged'
            proof.setdefault('warmup',[]).append(row)
            print(row,flush=True)
            save()
            return
        if again and unscheduled(log,row):
            row['test'] = 'test window painted late, not judged'
            proof.setdefault('unscheduled',[]).append(row)
            print('Repeated, the test window painted late', delay, 'ms', flush=True)
            save()
            return
        proof['starts'].append(row)
        save()
        label = f'{kind} {delay} ms {mb} MiB'
        require(row['outcome'] == ('no word' if kind == 'chrome' else 'ok'), label+' '+row['outcome'])
        require(row.get('load_before') == row.get('load') and 'load_after' in row, label+' load')
        if row['outcome'] in ('ok','no word'):
            require(all((row.get(key) or 0)>0 for key in ('window_width_pt','window_height_pt','window_scale',
                    'recording_width_px','recording_height_px')),label+' missing capture geometry')
        if log.exists():
            row['events_ms'] = {k:float(v)-row['launch_uptime_ms'] for k,v in
                                (line.split() for line in log.read_text().splitlines())}
        if mode == 'memory':
            require('pictures' not in row and not row.get('stream_ready'), label+' started a stream')
            checks = row.get('memory_checks', [])
            require(checks and all(c['read_ms'] <= c['check_ms'] for c in checks), label+' readiness after memory')
            require(row.get('memory_anchor_ms') == row.get('window_ms') and
                    2999 <= row['memory_3s_ms']-row['window_ms'] <= 3300 and
                    isinstance(row.get('memory_3s_mb'), (int, float)) and row['memory_3s_mb'] > 0, label+' memory timing')
            if kind == 'chrome':
                require(len(checks)>1 and not any(c['readable'] for c in checks)
                        and 'memory_mb' not in row, label+' accepted a blank note')
            else:
                require(row.get('memory_readable') and row['memory_check_ms'] >= row['memory_ms']
                        and row['memory_ms'] >= row['memory_3s_ms']+1999, label+' unverified memory')
                if kind == 'delay':
                    require(len(checks)>1 and not checks[0]['readable'] and checks[-1]['readable']
                            and checks[-1]['read_ms']-checks[-2]['check_ms'] >= 1999, label+' missing retry')
        else:
            require(row.get('stream_ready') and row.get('pictures'), label+' cold recorder')
            if kind != 'chrome':
                require(row.get('heading_count') == (2 if kind == 'split' else 1), label+' wrong pane count')
            if 'first_picture_ms' in row and 'onscreen' in row.get('events_ms',{}):
                row['onscreen_to_first_picture_ms'] = row['first_picture_ms']-row['events_ms']['onscreen']
                print(label, 'onscreen to first picture %.2f ms' % row['onscreen_to_first_picture_ms'], flush=True)
            if kind == 'delay':
                result = known_answer(row)
                row.update(result, load_per_core=row.get('load_before',0)/os.cpu_count())
                for reason in result['failures']:
                    require(False, label+' '+reason)
                print(label, 'load per core %.2f' % row['load_per_core'], result, flush=True)
        save()
        return row

    delays(run)
    run('chrome')
    run('split')
    run('chrome', mode='memory')
    run('delay', delay=6500, mode='memory', after=22000)
    baseline = run('hold', mode='memory')
    for kind, expected in [('hold',200), ('release',100), ('helper',200)]:
        sample = run(kind, mb=200, mode='memory')
        if 'memory_mb' not in sample or 'memory_mb' not in baseline:
            require(False, kind+' no footprint')
            continue
        delta = sample['memory_mb']-baseline['memory_mb']
        sample.update(expected_delta_mb=expected, error_mb=delta-expected, allowed_mb=MAX_MEMORY_ERROR_MB)
        require(abs(delta-expected) <= MAX_MEMORY_ERROR_MB, kind+' footprint')
        if kind == 'helper':
            require(sample['processes'] > baseline['processes'], 'helper missing')
            idle = sample.get('events_ms', {}).get('helper_idle')
            require(idle and sample['memory_3s_ms'] < idle <= sample['memory_ms']-1900, 'ignored busy helper')
        if kind == 'release':
            events = sample.get('events_ms', {})
            require('release' in events and events['release']-events['paint'] >= 1999
                    and sample['memory_ms'] >= events['release']+1999, 'sampled before release')
        save()

    def measure(app, kind, mode, after):
        row = rounds.launch(app, kind, mode, after, 'picture', note)
        row['finished'] = time.monotonic()
        return row

    local.calibrate(proof, measure, save)
    attempts = proof['calibrations']
    for attempt in attempts:
        observed = set(attempt.get('frame_ids', ()))
        drawn = {serial for serial, _ in attempt.get('draws', ())}
        require(len(observed & drawn) >= 2 and 'draw_misses' in attempt and 'capture_misses' in attempt,
                'no control trace')
    require(all(b['finished']-a['finished'] >= 20 for a,b in zip(attempts, attempts[1:])), 'retry gap')
    if proof['scroll']:
        require(attempts[-1]['screen_hz'] == 120 and attempts[-1]['still_share'] < .02, 'bad control passed')
    else:
        require(len(attempts) == 3 and proof['skipped']['scroll'], 'missing failed tries')
    save()
    if errors:
        raise SystemExit('Recorder rehearsal failed. See recorder.json.')


if __name__ == '__main__':
    rehearse(Path(sys.argv[1]).resolve())
