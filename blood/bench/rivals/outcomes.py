"""Outcomes shared by the local collector, receipt checks and tables."""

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


def measured(row):
    mode = row['mode']
    if mode == 'scroll':
        return moved(row) and all(k in row for k in ('still_share','standstill_ms','empty_share'))
    field = {'word':'word_ms','memory':'memory_mb','typing':'letters'}.get(mode)
    return field and row.get(field) is not None


def missing(data, kind, mode):
    return data.get('tool_failures',{}).get(kind,{}).get(mode,{})


def exclusions(data):
    """A third failure ends just this app's launches for one note and mode."""
    excluded = {}
    for row in data['runs']:
        if not row.get('app'):
            raise ValueError('Missing app in launch evidence')
        number, kind, app, mode = key(row)
        slot = kind, mode, app
        if slot in excluded:
            raise ValueError(f'Launch after tool failure for {app}')
        reason = fault(row)
        if not reason:
            continue
        tries = [r for r in data.get('failed_tries', []) if key(r) == key(row)]
        if (len(tries) != 3 or not all(fault(r) and not measured(r) and not r.get('covered') for r in tries)
                or tries[-1] != row or missing(data,kind,mode).get(app) != PREFIX+reason):
            raise ValueError(f'Unverified tool failure for {app}')
        excluded[slot] = number
    declared = {(k,m,a) for k,modes in data.get('tool_failures',{}).items()
                for m,apps in modes.items() for a in apps}
    if declared != excluded.keys() or any(reason.startswith(PREFIX) for reason in data['left_out'].values()):
        raise ValueError('Missing evidence for tool failure')
    return excluded


def moved(row):
    start, end, distance = (row.get(k) for k in ('scroll_from_line','scroll_to_line','scroll_distance_lines'))
    return (all(type(n) is int and n > 0 for n in (start,end,distance))
            and start+distance == end)


def calibrated(row):
    return (row['outcome']=='ok' and row.get('hz')==row.get('screen_hz')==120
            and row.get('refreshes')==600 and row.get('still_share',1)<.02
            and row.get('draw_misses',600)+row.get('capture_misses',600)<12)


def recorder_failed(attempts):
    misses = {'recorder missed at least 2%', 'control lost at least 2% of pictures',
              'needs a 120 Hz main screen'}
    if len(attempts)<9:
        return False
    last = attempts[-9:]
    first = last[0].get('call')
    if type(first) is not int or first<1 or (len(attempts)>9 and attempts[-10].get('call')==first):
        return False
    return all(row.get('call')==first+i//3 and row.get('attempt')==1+i%3 and
               (row['outcome'] in misses or (fault(row) and row['outcome']!='measurement failed')
                or (row['outcome']=='ok' and 'refreshes' in row and not calibrated(row)))
               for i,row in enumerate(last))
