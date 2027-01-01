"""Known paints, allocations and control draws. Only rehearse runs this on a hosted Mac."""
import os
from pathlib import Path
import sys
import time

import diary
import lib
import local
import rounds


def rehearse(root):
    if not diary.hosted() or root != Path('/tmp/night').resolve():
        raise SystemExit('Only on the disposable rehearsal Mac')
    local.configure(root)
    os.environ['LOCAL_MEASURE'] = 'quiet'
    app = diary.STANDINS[0]
    note = lib.notes()['small']
    proof = dict(starts=[], calibrations=[], apps=[app], skipped={'scroll':{}}, scroll=True)
    errors = []

    def save():
        local.save(root/'recorder.json', dict(proof, failures=errors))

    def require(ok, message):
        if not ok:
            errors.append(message)
            print('FAIL', message, flush=True)

    def run(kind, delay=0, mb=0, mode='word', after=0):
        lib.STAND['text'] = (kind, delay, mb)
        log = root/app/'kept-probe/h/paint'
        log.unlink(missing_ok=True)
        row = rounds.launch(app, 'probe', mode, after, 'picture', note)
        row.update(test=kind, delay_ms=delay, allocated_mb=mb)
        proof['starts'].append(row)
        save()
        label = f'{kind} {delay} ms {mb} MiB'
        require(row['outcome'] == ('no word' if kind == 'chrome' else 'ok'), label+' '+row['outcome'])
        require(row.get('load_before') == row.get('load') and 'load_after' in row, label+' load')
        if log.exists():
            row['events_ms'] = {k:float(v)-row['launch_uptime_ms'] for k,v in
                                (line.split() for line in log.read_text().splitlines())}
        if mode == 'memory':
            require('pictures' not in row and not row.get('stream_ready'), label+' started a stream')
            checks = row.get('memory_checks', [])
            require(checks and all(c['read_ms'] <= c['check_ms'] for c in checks), label+' readiness after memory')
            require(row.get('memory_anchor_ms') == row.get('window_ms') and
                    2999 <= row['memory_3s_ms']-row['window_ms'] <= 3300, label+' memory timing')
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
            if kind == 'delay' and row['outcome'] == 'ok':
                window, paint = [row['events_ms'][k] for k in ('window', 'paint')]
                frame = 1000/(row['screen_hz'] or 60)
                gap = row['first_gap_ms']
                require(abs(gap-row['first_picture_ms']+row['last_no_window_ms']) <= 1,label+' wrong first gap')
                error = row['word_ms']-paint
                bound = 2*frame + max(0, row['word_delivery_ms'])
                row.update(test_window_ms=window, test_paint_ms=paint, error_ms=error, allowed_ms=bound,
                           first_gap_ms=gap)
                require(abs(row['window_ms']-window) <= 2*frame, label+' late window detection')
                require(0 <= gap <= 3*frame, label+' late first picture')
                require(abs(error) <= bound, label+' missed paint')
                require(0 <= paint-window-delay <= 2*frame, label+' test app painted late')
                prior = row['previous_picture_ms']
                require(row['earliest_ms'] == prior and row['latest_ms'] == row['word_ms'], label+' bad bounds')
                require(prior is not None and row['first_picture_ms'] <= prior <= paint+1
                        and abs(row['word_ms'] - prior - row['word_step_ms']) <= 1, label+' bad bracket')
                print(label, 'first gap %.1f ms, error %.1f ms, limit %.1f ms' % (gap, error, bound), flush=True)
        save()
        return row

    for _ in range(3):
        for delay in (50, 200, 1000):
            run('delay', delay)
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
        sample.update(expected_delta_mb=expected, error_mb=delta-expected, allowed_mb=20)
        require(abs(delta-expected) <= 20, kind+' footprint')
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
