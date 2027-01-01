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


def exclusions(data):
    """Only a terminal third failure justifies dropping the app from the set."""
    excluded = {}
    for row in data['runs']:
        app = row.get('app')
        if not app:
            raise ValueError('Missing app in launch evidence')
        if app in excluded:
            raise ValueError(f'Launch after tool failure for {app}')
        reason = fault(row)
        if not reason:
            continue
        tries = [r for r in data.get('failed_tries', []) if key(r) == key(row)]
        if (len(tries) != 3 or not all(fault(r) for r in tries) or tries[-1] != row
                or data['left_out'].get(app) != PREFIX+reason):
            raise ValueError(f'Unverified tool failure for {app}')
        excluded[app] = key(row)
    if any(reason.startswith(PREFIX) and app not in excluded for app,reason in data['left_out'].items()):
        raise ValueError('Missing evidence for tool failure')
    return excluded


def moved(row):
    start, end, distance = (row.get(k) for k in ('scroll_from_line','scroll_to_line','scroll_distance_lines'))
    return (all(type(n) is int and n > 0 for n in (start,end,distance))
            and start+distance == end)
