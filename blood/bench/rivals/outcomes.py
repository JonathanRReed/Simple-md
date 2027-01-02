"""Outcomes shared by the local collector, receipt checks and tables."""

import math
from lib import VIEWS

# Native recorder and process census failures. Input, safety gates and app
# behavior (including changed windows and missing text) are not retries.
TOOL_FAULTS = {
    'recorder did not start', 'recorder window unavailable', 'capture failed', 'capture timeout',
    'capture unavailable', 'window switch failed', 'window switch timeout', 'recognition failed',
    'unreadable picture', 'thumbnail failed', 'no pictures', 'invalid picture time',
    'unexpected picture format', 'unexpected picture size', 'picture count limit',
    'picture compression failed', 'picture memory limit', 'invalid scrolling picture',
    'invalid scrolling area', 'wheel schedule missed', 'no initial scrolling picture',
    'no pictures during wheel events', 'no initial picture', 'no final picture',
    'incomplete process list', 'incomplete footprint', 'incomplete CPU sample',
    'helper accounting unavailable', 'scrolling unavailable', 'keyboard event unavailable',
    'bad typing area', 'no stable typing picture', 'posting keys unavailable',
    'typing needs pictures', 'measurement failed', 'measurement timed out',
    'source note unavailable', 'needs a 120 Hz main screen', 'window off main screen',
}
PREFIX = 'measurement tool failed: '


def fault(row):
    name = row.get('why') if row['outcome'] == 'not scrolled' else row['outcome']
    return name if name in TOOL_FAULTS else None


def key(row):
    return row['round'], row['kind'], row['app'], row['mode']


def finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def positive_number(value):
    return finite_number(value) and value > 0


def valid_3s(row):
    if not positive_number(row.get('memory_3s_mb')):
        return False
    at, window = row.get('memory_3s_ms'), row.get('window_ms')
    return finite_number(at) and finite_number(window) and 2999 <= at - window <= 3300


def recorded_3s(row):
    """A late reading leaves that app without a three-second result. It does not void the set."""
    at, window = row.get('memory_3s_ms'), row.get('window_ms')
    return finite_number(at) and finite_number(window) and (valid_3s(row) or at - window > 3300)


def measured(row):
    mode = row['mode']
    if mode == 'scroll':
        return moved(row) and all(k in row for k in ('still_share','standstill_ms','empty_share'))
    if mode == 'memory':
        return positive_number(row.get('memory_mb'))
    field = {'word':'word_ms','typing':'letters'}.get(mode)
    return field and row.get(field) is not None


def missing(data, kind, mode):
    return data.get('tool_failures',{}).get(kind,{}).get(mode,{})


def ending(row):
    """The terminal launch is the evidence for a named cell ending."""
    if row['outcome']=='ok' and not row.get('covered'):
        return None
    failure = fault(row)
    reason = failure or row.get('why') or ('covered window' if row.get('covered') else row['outcome'])
    if not isinstance(reason,str) or not reason.strip() or row['outcome'] in ('input','not quiet'):
        raise ValueError('Invalid launch ending')
    return dict(round=row['round'],kind=row['kind'],app=row['app'],mode=row['mode'],
                reason=reason,fault='tool' if failure else 'app',
                safety=row['outcome'] in ('dialog','system prompt','opened private file','private file'))


def blocks(end, kind, mode, app, part):
    if end['safety']:
        return VIEWS.get(end['app'],end['app']) == VIEWS.get(app,app)
    if end['app'] != app:
        return False
    # Scrolling depends on opening the note once in the warm-up.
    return end['kind']==kind and (end['mode']==mode or part=='scroll' and end['mode']=='word')


def stopped(data, kind, mode, app):
    return next((e for e in data.get('endings',[]) if blocks(e,kind,mode,app,data.get('part'))),None)


def describe(end):
    return f"{end['fault']} round {end['round']} {end['reason']}"


def reason(data,kind,mode,app):
    end = stopped(data,kind,mode,app)
    if not end:
        return ''
    if end['safety'] and end['round']==data.get('rounds',10) and any(
            key(r)==(end['round'],kind,app,mode) and not ending(r) for r in data['runs']):
        return ''  # This cell had finished before the safety stop.
    return describe(end)


def validate_cells(data, cells, *, require_3s=None):
    """Replay endings against the raw attempts, then require each surviving round."""
    rows = data['runs']
    need_3s = (bool(require_3s) or bool(data.get('both_memory'))
               or (data.get('part') != 'diary' and 'compare' in data.get('apps', {})))
    stops = [e for batch in data.get('stopped_rounds',[]) for r in batch
             if (e:=ending(r)) and e['safety']]
    ends = []
    seen = {}
    retries = {}
    for r in data.get('failed_tries',[]):
        if not fault(r) or measured(r) or r.get('covered'):
            raise ValueError('Invalid retry evidence')
        retries.setdefault(key(r),[]).append(r)
    for row in rows:
        n,k,a,m = key(row)
        cell = k,m,a
        if cell not in cells or not 0<=n<=cells[cell] or any(blocks(e,k,m,a,data['part']) for e in ends):
            raise ValueError(f'Unexpected launch for {a} {k} {m}')
        if any(n>=e['round'] and blocks(e,k,m,a,data['part']) for e in stops):
            raise ValueError(f'Launch after safety stop for {a}')
        seen.setdefault(cell,[]).append(n)
        tries = retries.pop(key(row),[])
        if fault(row):
            if len(tries)!=3 or tries[-1]!=row or missing(data,k,m).get(a)!=PREFIX+fault(row):
                raise ValueError(f'Unverified tool failure for {a}')
        elif len(tries)>2:
            raise ValueError(f'Too many attempts for {a}')
        if end:=ending(row):
            ends.append(end)
        elif m=='scroll' and not moved(row):
            raise ValueError(f'No scrolling distance for {a}')
        elif m=='memory':
            if 'memory_mb' in row and not positive_number(row['memory_mb']):
                raise ValueError(f'Invalid memory reading for {a}')
            if (need_3s or 'memory_3s_mb' in row or 'memory_3s_ms' in row) and not recorded_3s(row):
                raise ValueError(f'Invalid or missing 3 s memory reading for {a}')
    if retries or sorted(ends+stops,key=key)!=sorted(data.get('endings',[]),key=key):
        raise ValueError('Missing or inconsistent launch evidence')
    for (k,m,a),last in cells.items():
        numbers = seen.get((k,m,a),[])
        end = stopped(data,k,m,a)
        if end:
            if end['safety']:
                # Another cell may already have run in the stopping round.
                last = min(last,end['round'] if end['round'] in numbers else end['round']-1)
            elif end['mode']!=m:
                last = -1
            else:
                last = end['round']
            if m=='scroll' and end['mode']==m and end['fault']=='app' and not end['safety']:
                if data['skipped']['scroll'].get(a)!=end['reason']:
                    raise ValueError(f'Inconsistent scrolling exclusion for {a}')
        if numbers!=list(range(last+1)):
            raise ValueError(f'{a} {k} {m} not complete: missing or duplicate launch')


def moved(row):
    start, end, distance = (row.get(k) for k in ('scroll_from_line','scroll_to_line','scroll_distance_lines'))
    return (all(type(n) is int and n > 0 for n in (start,end,distance))
            and start+distance == end)


def calibrated(row):
    return (row['outcome']=='ok' and row.get('hz')==row.get('screen_hz')==120
            and row.get('refreshes')==600 and row.get('still_share',1)<.02
            and row.get('draw_misses',600)+row.get('capture_misses',600)<12)


def recorder_failed(attempts):
    if len(attempts)<9:
        return False
    last = attempts[-9:]
    first = last[0].get('call')
    if type(first) is not int or first<1 or (len(attempts)>9 and attempts[-10].get('call')==first):
        return False
    return all(row.get('call')==first+i//3 and row.get('attempt')==1+i%3 and
               row.get('outcome') not in (None,'','input','not quiet') and not calibrated(row)
               for i,row in enumerate(last))
