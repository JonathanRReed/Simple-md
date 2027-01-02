"""Combine the two runners' observations without pooling their samples."""
from collections import Counter
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import sys

import diary
import outcomes
import steps
from lib import APPS, KINDS
from rounds import LETTERS, ROUNDS

METRICS = {'window_ms': 'word', 'word_ms': 'word', 'word_step_ms': 'word', 'memory_mb': 'memory', 'cpu_ms_in_10s': 'memory'}
TYPING = ('key_ms', 'key_p95_ms', 'key_step_ms', 'key_step_p95_ms')
SIZES = ('download_bytes', 'installed_bytes')
STARTUP = {
    'ours-source': 'SimpleMD Blood opens the note at line one in Source.',
    'vscode-source': 'VS Code opens the same file in its source editor with the same startup settings.',
    'zettlr': 'Zettlr opens its formatted editor with onboarding and update checks off.',
    'marktext': 'MarkText is excluded because the publisher reports an unsigned Mac build.',
    'macdown': 'MacDown 3000 opens source beside the preview with Help and updates off.',
    'ours': 'SimpleMD Blood opens one local note in its reading view.',
    'markedit': 'Launch Services opens the note in the MarkEdit source editor.',
    'release': 'SimpleMD 0.5.0 starts Electron and opens one local note in its reading view.',
    'obsidian': 'Obsidian opens a vault and restores its workspace in reading view.',
    'vscode': 'VS Code starts its workbench with Markdown preview selected. Updates, telemetry, AI and welcome pages are off.',
}
READING = {
    'picture': 'First word uses the display time of the first picture where Vision reads the heading in the note. '
               'Word step starts at the previous picture or the last look without a window. '
               'Heading copies count the panes showing it in that picture.',
    'accessibility': 'First word measures when the app exposes "Sunflower" through accessibility. '
                     'The text can appear earlier or later. Word step starts when the previous check began, '
                     'or when the first check began if it found the word.',
    'unavailable': 'Neither screen capture nor accessibility was available.',
}
# Published HTTP Content-Length. No launch or local copy of Typora.
PUBLISHED = dict(name='Typora', version='1.14.18', download_bytes=15711799,
                 source='https://downloads.typora.io/mac/Typora-1.14.18.dmg')

# Ten rounds are planned. A clock fixed beforehand may end a set after a whole round, with at least this many.
LEAST = 5


def excluded(data, kind, app):
    return data['left_out'].get(app) or data['missing'][kind].get(app, '')


def p95(values):
    return sorted(values)[(95*len(values) + 99)//100 - 1]


def typing_stats(data, app, rows):
    if app in data['no_typing'] or app in outcomes.missing(data,'five','typing'):
        return {}
    trials = [r for r in rows if r['mode'] == 'typing' and r['outcome'] == 'ok']
    if (sorted(r['round'] for r in trials) != list(range(ROUNDS+1)) or
            any(len(r['letters']) != LETTERS for r in trials)):
        raise ValueError(f'Incomplete typing for {app}')
    stats = {}
    for field, middle, tail in [('key_ms', *TYPING[:2]), ('step_ms', *TYPING[2:])]:
        groups = [[letter[field] for letter in r['letters']] for r in trials if r['round']]
        for key, statistic in [(middle, median), (tail, p95)]:
            values = [statistic(group) for group in groups]
            combined = [v for group in groups for v in group]
            stats[key] = dict(value=statistic(combined), min=min(values), max=max(values))
            if statistic is median:
                stats[key]['exact_median'] = str(decimal_median(combined))
    if stats['key_step_p95_ms']['value'] > 50:
        data['typing_excluded'][app] = 'pictures too far apart (p95 over 50 ms)'
        return {}
    return stats


def decimal_median(values):
    ordered = sorted(values)
    i = len(ordered)//2
    if len(ordered)%2:
        return Decimal(str(ordered[i]))
    return (Decimal(str(ordered[i-1])) + Decimal(str(ordered[i])))/2


def median(values):
    return float(decimal_median(values))


def spread(values):
    exact = decimal_median(values)
    stats = dict(median=float(exact), min=min(values), max=max(values))
    # Keep the numeric table field and preserve any digits lost in its JSON representation.
    if Decimal(str(stats['median'])) != exact:
        stats['exact_median'] = str(exact)
    return stats


def center(stats):
    return Decimal(str(stats.get('exact_median',stats.get('median',stats.get('value')))))


def verdict(metric, ours, theirs, hz=None):
    if not ours or not theirs:
        return 'no result'
    if metric in TYPING and hz not in (60,120):
        return 'no result'
    ratio, absolute = {
        'word_ms': (.20,50), 'memory_mb': (.20,20),
        'still_share': (0,.05), 'standstill_ms': (0,50),
        'download_bytes': (.10,0), 'installed_bytes': (.10,0),
        'key_ms': (.20,1000/(hz or 60)), 'key_p95_ms': (.20,1000/(hz or 60)),
    }[metric]

    def better(a,b):
        a, b = Decimal(str(a)), Decimal(str(b))
        if metric in SCROLL:
            # Fractions of a refresh repeat in decimal. Nine places preserve
            # even a half-refresh median while removing binary division noise.
            unit = Decimal('0.000000001')
            a, b = a.quantize(unit), b.quantize(unit)
        return a < b and b-a >= max(Decimal(str(absolute)),Decimal(str(ratio))*b)

    a,b = center(ours),center(theirs)
    if better(b,a):
        return 'loss'
    if better(a,b) and ours['max'] < theirs['min']:
        return 'win'
    return 'tie'


def complete_verdict(data, view, app, kind, key):
    stats = data['summary'].get(kind,{})
    own = stats.get(view,{})
    rival = stats.get(app,{})
    against = app
    hz = None
    if key == 'word_ms':
        # The same adverse endpoints apply in both directions. A missing
        # interval cannot be replaced with an exact point estimate.
        left, right = own.get('latest_ms'),rival.get('earliest_ms')
    elif key in SIZES:
        def size(a):
            info = data['apps'].get(a,{})
            if key == 'download_bytes' and a == 'ours' and info.get('archive','').endswith('.zip'):
                return None  # Only the shipping DMG counts.
            return spread([info[key]]) if info.get(key) else None
        left, right = size(view),size(app)
    else:
        left, right = own.get(key),rival.get(key)
        if key == 'memory_mb' and not (own.get('verified_memory') and rival.get('verified_memory')):
            return 'no result',against
        if key in TYPING:
            rates = {r.get('screen_hz') for r in data['runs'] if r['mode']=='word' and r['round']
                     and r['kind']==kind and r['app'] in (app,view)}
            hz = rates.pop() if len(rates) == 1 else None
        if key in ('still_share','standstill_ms') and not (data.get('scroll') and data.get('calibrated')):
            return 'no result',against
    if key not in SIZES and data.get('rounds',10) < LEAST:
        return 'no result',against
    outcome = verdict(key,left,right,hz)
    if key in ('still_share','standstill_ms') and outcome=='win' and own.get('empty_share',{}).get('max',0)>0:
        outcome = 'tie'
    return outcome,against


SCROLL = ('still_share','standstill_ms')
DISTANCE = 'scroll_distance_lines'


def scroll_distances(data):
    # Rebuild from the counted launches. Older rows without endpoint
    # evidence cannot support a verdict, even if they have movement scores.
    for app,stats in data['summary'].get('five',{}).items():
        rows = [r for r in data['runs'] if r['app']==app and r['kind']=='five'
                and r['mode']=='scroll' and r['round']]
        complete = sorted(r['round'] for r in rows) == list(range(1,data.get('rounds',10)+1))
        if complete and rows and all(r['outcome']=='ok' and outcomes.moved(r) for r in rows):
            stats[DISTANCE] = spread([r[DISTANCE] for r in rows])
        else:
            for key in (*SCROLL,DISTANCE,'empty_share'):
                stats.pop(key,None)


def distance_reason(data, view, app):
    stats = data['summary']['five']
    if any(DISTANCE not in stats.get(a,{}) for a in (view,app)):
        return 'scroll distance unproven'
    return ''


def short(data, view, app):
    """Letters differ in size, so the same wheel turns pass more lines in one app than in another.
    Passing far fewer lines is less work. It can take a win from us, never a loss."""
    ours, theirs = (data['summary']['five'][a][DISTANCE]['median'] for a in (view,app))
    return f'we passed fewer source lines ({ours:g}, they {theirs:g})' if 5*ours < 4*theirs else ''


def common_rounds(data, view, app, kind, key, mode):
    """An incomplete comparison can establish a loss, never a win or tie."""
    def samples(name,field):
        result = {}
        for r in data['runs']:
            if (r['app']!=name or r['kind']!=kind or r['mode']!=mode or not r['round']
                    or outcomes.ending(r) or r.get(field) is None):
                continue
            if mode=='memory' and not (outcomes.positive_number(r.get('memory_mb')) and r.get('memory_readable') and 'settled' in r
                    and r.get('memory_check_ms',-1)>=r.get('memory_ms',0)):
                continue
            if mode=='scroll' and not outcomes.moved(r):
                continue
            result[r['round']] = r[field]
        return result
    ours = samples(view,'latest_ms' if mode=='word' else key)
    theirs = samples(app,'earliest_ms' if mode=='word' else key)
    shared = ours.keys() & theirs.keys()
    if not shared:
        return None
    left,right = [spread([samples[i] for i in shared]) for samples in (ours,theirs)]
    return dict(rounds=len(shared),ours=str(center(left)),theirs=str(center(right)),against=app,
                loss=len(shared)>=3 and verdict(key,left,right)=='loss')


def assess(data,view,app,kind,key):
    mode = 'scroll' if key in SCROLL else METRICS.get(key)
    choices = ('vscode','vscode-source') if app=='vscode' and mode else (app,)
    comparisons = []
    for rival in choices:
        result,_ = complete_verdict(data,view,rival,kind,key)
        reason, shared = '',None
        if mode and data.get('rounds',10) >= LEAST:
            reasons = []
            for name in (view,rival):
                why = (outcomes.reason(data,kind,mode,name) or data.get('left_out',{}).get(name)
                       or data.get('missing',{}).get(kind,{}).get(name))
                if why:
                    reasons.append(f'{name} {why}')
            if mode=='scroll':
                if not data.get('scroll') or not data.get('calibrated'):
                    reasons.append('recorder check failed')
                elif not reasons and (why:=distance_reason(data,view,rival)):
                    reasons.append(why)
                elif result=='win' and (why:=short(data,view,rival)):
                    reasons.append(why)
            if reasons or result=='no result':
                reason = ', '.join(reasons) or f'{rival} incomplete measurement evidence'
                result = 'no result'
                if reasons and (mode!='scroll' or data.get('calibrated') or
                                any(outcomes.calibrated(r) for r in data.get('calibrations',[]))):
                    shared = common_rounds(data,view,rival,kind,key,mode)
                    if shared:
                        reason += (f", {shared['rounds']} shared rounds, medians "
                                   f"{view} {shared['ours']}, {rival} {shared['theirs']}")
                        if shared['loss']:
                            result = 'loss'
        comparisons.append((result,rival,reason,shared))
    # A missing view can never hide a loss against the other view.
    def priority(item):
        result,rival,_,shared = item
        stats = data['summary'].get(kind,{}).get(rival,{}).get('earliest_ms' if mode=='word' else key)
        return (('loss','no result','tie','win').index(result), bool(shared),
                center(stats) if stats else Decimal('Infinity'), stats['min'] if stats else 0)
    result,rival,reason,shared = min(comparisons,key=priority)
    if result=='no result' and len(choices)>1:
        reason = ', '.join(c[2] for c in comparisons if c[2])
    return result,rival,reason,shared


def judge(data,view,app,kind,key):
    return assess(data,view,app,kind,key)[:2]


def score(machines):
    rows = []
    kinds = machines[0]['summary']
    part = machines[0].get('part','hosted')
    tests = []
    if part != 'scroll':
        tests.extend((kind,k) for kind in kinds if kind in ('small','five') for k in ('word_ms','memory_mb'))
        tests.extend(('all',k) for k in SIZES)
    if part in ('all','scroll'):
        for data in machines:
            scroll_distances(data)
        tests.extend(('five',k) for k in SCROLL)
    if any(r['mode']=='typing' for d in machines for r in d['runs']):
        tests.extend(('five',k) for k in TYPING[:2])
    for view in ('ours','ours-source'):
        for app in machines[0]['apps']:
            if app in ('ours','ours-source','zed','compare') or all(
                    d['left_out'].get(app) in ('measured in another group','measured on the other Macs') for d in machines):
                continue
            for kind,key in tests:
                if app=='vscode-source' or (key in SIZES and view!='ours'):
                    continue
                results,against,reasons,shared = zip(*(assess(d,view,app,kind,key) for d in machines))
                if 'loss' in results:
                    outcome = 'loss'
                elif 'no result' in results:
                    outcome = 'no result'
                else:
                    outcome = 'win' if all(v=='win' for v in results) else 'tie'
                rows.append(dict(view=view,app=app,kind=kind,metric=key,against=list(against),
                                 machines=list(results),verdict=outcome,shared=list(shared),reason=', '.join(dict.fromkeys(filter(None,reasons)))))
    rows.sort(key=lambda row: ('loss','tie','no result','win').index(row['verdict']))
    claims = {}
    for key in ('word_ms','memory_mb'):
        apps = {r['app'] for r in rows if r['metric']==key and r['app']!='release'}
        claims[key] = sorted(a for a in apps if {r['kind'] for r in rows if r['view']=='ours' and
                             r['app']==a and r['metric']==key and r['verdict']=='win'} == {'small','five'}
                             and all(d.get('kept_profiles') and d.get('rounds',10) >= LEAST for d in machines))
    return dict(verdicts=rows,claims=claims)


def gaps(machines):
    lines = ['Mac\tApp\tLast absent to first picture median ms\tLargest ms\tOnscreen to first picture median ms\tLargest ms']
    for n,data in enumerate(machines,1):
        for app in data['apps']:
            if app == 'compare':
                continue
            values = [r['first_gap_ms'] for r in data['runs'] if r['app']==app and r['mode']=='word'
                      and r['round'] and r['outcome']=='ok' and 'first_gap_ms' in r]
            if values:
                visible = [r['onscreen_to_first_picture_ms'] for r in data['runs'] if r['app']==app and
                           r['mode']=='word' and r['round'] and r['outcome']=='ok' and r.get('onscreen_to_first_picture_ms') is not None]
                pair = f'{median(visible):.2f}\t{max(visible):.2f}' if visible else '-\t-'
                lines.append(f'{n}\t{app}\t{median(values):.2f}\t{max(values):.2f}\t{pair}')
    return lines


def decisions(result):
    lines = ['Verdict\tOur view\tApp\tNote\tMeasure\tCompared with on each Mac\tPer Mac\tReason']
    for r in result['verdicts']:
        label = r['verdict']
        if label=='loss' and not any(v=='loss' and not s for v,s in zip(r['machines'],r['shared'])):
            n = max(s['rounds'] for s in r['shared'] if s and s['loss'])
            label = f'loss (from {n} rounds)'
        lines.append('\t'.join([label,r['view'],r['app'],r['kind'],r['metric'],
                                ', '.join(r['against']),', '.join(r['machines']),r.get('reason','')]))
    for key,apps in result['claims'].items():
        lines.append('Both notes, reading view, used profile\t'+key+'\t'+(', '.join(apps) or 'none'))
    return lines


DETAIL = {'earliest_ms':'Earliest ms','latest_ms':'Latest ms','first_gap_ms':'Last absent to first picture ms',
          'onscreen_to_first_picture_ms':'Onscreen to first picture ms',
          'load_before':'Load before launch','memory_3s_mb':'Memory at 3 s MiB','memory_ms':'Memory read ms',
          'empty_share':'Empty share'}


def details(stats):
    values = ['{median:g} [{min:g}, {max:g}]'.format(**stats[k]) if k in stats else '-' for k in DETAIL]
    status = '-'
    if 'not_settled' in stats:
        status = 'not settled in '+','.join(map(str,stats['not_settled'])) if stats['not_settled'] else 'settled'
    if stats.get('verified_memory') is False:
        status += ' (unverified)'
    return [*values,status]


def summary(data, kind, app):
    if excluded(data, kind, app):
        return {}
    count = data.get('rounds', ROUNDS)
    rows = [r for r in data['runs'] if r['kind'] == kind and r['app'] == app]
    stats = {}
    for key, mode in METRICS.items():
        if outcomes.reason(data,kind,mode,app):
            continue
        samples = [r for r in rows if r['mode'] == mode and r['outcome'] == 'ok' and not r.get('covered')]
        if sorted(r['round'] for r in samples) != list(range(count+1)):
            raise ValueError(f'Incomplete rounds for {app} {kind} {mode}')
        if key=='cpu_ms_in_10s' and any(key not in r and r.get('close_fault') for r in samples):
            continue
        values = [r[key] for r in samples if r['round']]
        if key == 'memory_mb' and not all(outcomes.positive_number(v) for v in values):
            continue
        stats[key] = spread(values)
    counted = [r for r in rows if r['round'] and r['outcome']=='ok' and not r.get('covered')
               and not outcomes.reason(data,kind,r['mode'],app)]
    for key in DETAIL:
        samples = [r for r in counted if r['mode'] in (('word','memory') if key=='load_before' else
                   ('memory',) if key.startswith('memory_') else ('word',))]
        if key not in ('load_before',) and samples and outcomes.reason(data,kind,samples[0]['mode'],app):
            continue
        if key == 'memory_3s_mb':
            if samples and all(outcomes.valid_3s(r) for r in samples):
                stats[key] = spread([r[key] for r in samples])
            continue
        if samples and all(r.get(key) is not None for r in samples):
            stats[key] = spread([r[key] for r in samples])
    memory = [r for r in counted if r['mode']=='memory']
    if not stats:
        return {}
    stats['verified_memory'] = bool(memory) and all(
        outcomes.positive_number(r.get('memory_mb')) and r.get('memory_readable') and
        r.get('memory_check_ms',-1) >= r.get('memory_ms',0) and 'settled' in r for r in memory)
    if memory and all('settled' in r for r in memory):
        stats['not_settled'] = [r['round'] for r in memory if not r['settled']]
    if kind == 'five':
        stats.update(typing_stats(data, app, rows))
    return stats


def comparison(data, kind, app, key):
    def value(a):
        if key in SIZES:
            size = data['apps'][a].get(key)
            if size is not None:
                return dict(median=size, min=size, max=size)
        if key == 'word_ms':
            return data['summary'][kind][a].get('latest_ms' if a=='ours' else 'earliest_ms')
        return data['summary'][kind][a].get(key)

    other, base = value(app), value('ours')
    field = 'value' if key in TYPING else 'median'
    if not other or not base or not base[field]:
        return None, 0, None
    ratio = other[field] / base[field]
    sign = 1 if other['min'] > base['max'] else -1 if other['max'] < base['min'] else 0
    return ratio, sign, other[field] - base[field]


def combine(pair):
    first, second = pair
    if first['machine']['boot'] == second['machine']['boot']:
        raise ValueError('Expected two Mac sessions')
    for key in ('commit', 'notes', 'reader'):
        if first[key] != second[key]:
            raise ValueError(f'Different {key} on each Mac')
    for app in APPS:
        if any('error' in data['apps'][app] for data in pair):
            continue
        for key in ('version', 'source' if app in ('ours', 'ours-source') else 'sha256'):
            if first['apps'][app].get(key) != second['apps'][app].get(key):
                raise ValueError(f'Different {app} {key}')
    deltas, ratios = {}, []
    for data in pair:
        data['typing_excluded'] = dict(data['no_typing'])
        data['summary'] = {k: {a: summary(data,k,a) for a in APPS} for k in KINDS}
    for kind in KINDS:
        deltas[kind] = {}
        for app in APPS[1:]:
            metrics = ['window_ms', 'word_ms', 'memory_mb', 'cpu_ms_in_10s']
            if kind == 'five':
                metrics.extend(TYPING[:2])
            if kind == KINDS[0]:
                metrics.extend(SIZES)
            for key in metrics:
                values, signs, diff = zip(*(comparison(data, kind, app, key) for data in pair))
                agree = signs[0] * signs[1] > 0
                ratios.append(dict(kind='all' if key in SIZES else kind, app=app, metric=key,
                                   ratios=list(values), agree=agree))
                if agree:
                    deltas[kind].setdefault(app, {})[key] = list(diff)
    return dict(machines=pair, **score(pair), startup=STARTUP, published=[PUBLISHED], deltas=deltas, ratios=ratios,
                units='Memory in MiB. CPU in ms per 10 s. Deltas subtract SimpleMD Blood on each Mac.')


def table(result):
    lines = ['Mac\tNote\tApp\tVersion\tDownload B\tInstalled B\tWindow ms\tFirst word ms\tWord step ms\tMemory MiB\tCPU ms per 10 s\tHeading copies\tExcluded\t'+'\t'.join([*DETAIL.values(),'Memory status'])]
    for n, data in enumerate(result['machines'], 1):
        for kind in KINDS:
            for app, stats in data['summary'][kind].items():
                info = data['apps'][app]
                row = [n, kind, info['name'], info.get('version', '-'), *(info.get(k, '-') for k in SIZES)]
                for k in METRICS:
                    row.append('{median:g} [{min:g}, {max:g}]'.format(**stats[k]) if k in stats else '-')
                counts = {r['heading_count'] for r in data['runs'] if r['app'] == app and r['kind'] == kind
                          and r['round'] and r['outcome'] == 'ok' and 'heading_count' in r}
                row.append(', '.join(map(str, sorted(counts))) or '-')
                row.append(excluded(data, kind, app))
                row.extend(details(stats))
                lines.append('\t'.join(map(str, row)))
    lines.extend(['',*decisions(result),'',*gaps(result['machines'])])
    lines.extend(['', f'{ROUNDS} rounds per Mac, median [minimum, maximum].',
                  '', 'Mac\t5 MB note\tKey median ms\tKey p95 ms\tPicture gap median ms\tPicture gap p95 ms\tTyping excluded'])
    for n, data in enumerate(result['machines'], 1):
        for app, stats in data['summary']['five'].items():
            row = [n, data['apps'][app]['name']]
            for key in TYPING:
                row.append('{value:.2f} [{min:.2f}, {max:.2f}]'.format(**stats[key]) if key in stats else '-')
            row.append(excluded(data, 'five', app) or data['typing_excluded'].get(app, ''))
            lines.append('\t'.join(map(str, row)))
    lines.extend(['', f'Typing uses {LETTERS*ROUNDS} letters per Mac. Brackets show the range of the ten round estimates.',
                  'Key times start at key down and end at the first visible change on the middle line.',
                  'A picture gap runs from the previous picture to the changed one.',
                  READING[result['machines'][0]['reader']],
                  'The timer starts just before the launch request. The first word can appear before the preview finishes.',
                  'SimpleMD Blood uses a ZIP of the release build. The other archive sizes come from publisher downloads.',
                  *STARTUP.values(),
                  'Obsidian and VS Code read the MDX text with a .md extension.',
                  'Typora 1.14.18 published download size in bytes\t' + str(PUBLISHED['download_bytes']),
                  '', 'Ratios divide each value by SimpleMD Blood on that Mac.',
                  'Agreement requires separate ranges in the same direction on both Macs.',
                  'Note\tApp\tMeasure\tMac 1\tMac 2\tAgreement'])
    for row in result['ratios']:
        name = result['machines'][0]['apps'][row['app']]['name']
        values = ['-' if r is None else f'{r:.5g}' for r in row['ratios']]
        lines.append('\t'.join([row['kind'], name, row['metric'], *values, 'agree' if row['agree'] else '']))
    return '\n'.join(lines) + '\n'


def repeated(data):
    """Attempts thrown away because the recorder or the process list failed, named so nobody has to take our word."""
    tries = [*data.get('failed_tries', []), *(r for batch in data.get('stopped_tries', []) for r in batch)]
    counts = Counter()
    lines = []
    if 'first_check' in data:
        lines.append("One more warm-up start\tSimpleMD 0.5.0\tround 0\tmacOS showed its window for the first check of a new copy")
    for r in tries:
        counts[outcomes.key(r)] += 1
        lines.append(f"Failed attempt {counts[outcomes.key(r)]}\t{data['apps'][r['app']]['name']}\tround {r['round']}\t{r['kind']}\t{r['mode']}\t{r.get('why') or r['outcome']}")
    return lines


def diary_table(data):
    title = 'Plant diary for the film (5,000,000 bytes, separate from the scorecard)'
    if data.get('rehearsal'):
        title = 'Rehearsal with stand-ins only. ' + title
    if not diary.complete(data):
        return title + '\nSet not complete.\n'
    lines = [title, 'SHA-256 ' + data['notes']['diary'],
             f"{data['rounds']} rounds, median [minimum, maximum]. Time stops when Vision first reads Today.",
             'App\tVersion\tReadable ms\tMemory MiB\t'+'\t'.join([*DETAIL.values(),'Memory status'])]
    if not data.get('rehearsal'):
        lines.insert(-1, 'SimpleMD 0.5.0 runs as Electron with updates, login items and system recents off.')
    diary_stats = {}
    for app, info in data['apps'].items():
        if app in data['left_out']:
            lines.append(f"{info['name']}\t{info['version']}\tno result\t{data['left_out'][app]}")
            continue
        stats = summary(data, 'diary', app)
        diary_stats[app] = stats
        values = ['{median:g} [{min:g}, {max:g}]'.format(**stats[k]) if k in stats else
                  'no result '+outcomes.reason(data,'diary',METRICS[k],app) for k in ('word_ms', 'memory_mb')]
        lines.append('\t'.join([info['name'], info['version'], *values,*details(stats)]))
    return '\n'.join([*lines, *three_second_notes(dict(data, summary={'diary': diary_stats})), *repeated(data)]) + '\n'


def three_second_notes(data):
    if data.get('part') == 'scroll':
        return []
    is_new = bool(data.get('both_memory') or (data.get('part') != 'diary' and 'compare' in data.get('apps', {})))
    has_any_3s = any(r.get('mode') == 'memory' and ('memory_3s_mb' in r or 'memory_3s_ms' in r)
                     for r in data.get('runs', []))
    if not is_new and not has_any_3s:
        return []
    times = []
    problems = []
    for kind, apps in data.get('summary', {}).items():
        for app, stats in apps.items():
            if not stats or excluded(data, kind, app) or outcomes.reason(data, kind, 'memory', app):
                continue
            samples = [r for r in data.get('runs', []) if r['app'] == app and r['kind'] == kind
                       and r['mode'] == 'memory' and r['round'] and r['outcome'] == 'ok' and not r.get('covered')]
            if not samples:
                continue
            bad = []
            for r in samples:
                at, win = r.get('memory_3s_ms'), r.get('window_ms')
                delta = at - win if outcomes.finite_number(at) and outcomes.finite_number(win) else None
                if outcomes.valid_3s(r):
                    times.append(delta)
                else:
                    if delta is not None and not (2999 <= delta <= 3300):
                        bad.append(f"round {r['round']} ({delta:g} ms)")
                    else:
                        bad.append(f"round {r['round']}")
            if bad:
                name = 'SimpleMD 0.5.0' if app == 'compare' else data['apps'][app]['name']
                problems.append(
                    f"No 3 s memory result for {name} ({kind}): "
                    f"{', '.join(bad)} outside 2999 to 3300 ms after window_ms or invalid reading."
                )
    lines = []
    if is_new and times:
        lines.append(
            f'Three-second memory reading times after window_ms: '
            f'{min(times):g} to {max(times):g} ms (allowed 2999 to 3300 ms).'
        )
    lines.extend(problems)
    return lines


MB_PER_MIB = Decimal('1.048576')  # 1,048,576 / 1,000,000 (1 MB = 1,000,000 bytes)


def whole_mb(stats):
    """Median memory in whole decimal megabytes (1 MB = 1,000,000 bytes)."""
    return int((center(stats) * MB_PER_MIB).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def film_memory(data):
    """Plain sentences stating which case of the January 2, 2027, 12:05 rule applies for 0.5.0 and SimpleMD Blood."""
    if ('compare' not in data.get('apps', {}) or data.get('part') == 'scroll'
            or data.get('left_out', {}).get('compare') == 'measured in another group'):
        return []
    summary_five = data.get('summary', {}).get('five', {})
    if not summary_five and data.get('complete_through') == data.get('rounds'):
        import local
        prev_rounds, prev_tables = local.rounds.ROUNDS, local.tables.ROUNDS
        try:
            local.rounds.ROUNDS = local.tables.ROUNDS = data['rounds']
            summary_five = local.summarize(data).get('five', {})
        finally:
            local.rounds.ROUNDS, local.tables.ROUNDS = prev_rounds, prev_tables
    old = summary_five.get('compare', {})
    new = summary_five.get('ours', {})
    lines = []

    def missing_reason(app, stats):
        if data.get('rounds', ROUNDS) < LEAST:
            return f'fewer than {LEAST} rounds'
        why = (outcomes.reason(data, 'five', 'memory', app)
               or data.get('left_out', {}).get(app)
               or data.get('missing', {}).get('five', {}).get(app))
        if why:
            return why
        if not stats.get('verified_memory') or 'memory_mb' not in stats or 'not_settled' not in stats:
            return 'incomplete memory evidence'
        return ''

    old_missing = missing_reason('compare', old)
    new_missing = missing_reason('ours', new)
    if old_missing or new_missing:
        if old_missing:
            lines.append(f'SimpleMD 0.5.0 has no complete memory result for the 5 MB note ({old_missing}).')
        if new_missing:
            lines.append(f'SimpleMD Blood has no complete memory result for the 5 MB note ({new_missing}).')
        lines.append('No film memory case applies.')
        return lines

    missing_3s = [name for name, st in (('SimpleMD 0.5.0', old), ('SimpleMD Blood', new))
                  if 'memory_3s_mb' not in st]
    if not old['not_settled']:
        old_rest = whole_mb(old['memory_mb'])
        new_rest = whole_mb(new['memory_mb'])
        lines.append(
            f'SimpleMD 0.5.0 came to rest in every round. Compare both versions at rest: '
            f'SimpleMD 0.5.0 uses {old_rest} MB and SimpleMD Blood uses {new_rest} MB (1 MB = 1,000,000 bytes).'
        )
        if new['not_settled']:
            rounds_str = ', '.join(map(str, new['not_settled']))
            lines.append(f'SimpleMD Blood did not come to rest in rounds {rounds_str}.')
        if missing_3s:
            lines.append(f"Three-second memory reading is missing for {' and '.join(missing_3s)}.")
        return lines

    rounds_str = ', '.join(map(str, old['not_settled']))
    if missing_3s:
        lines.append(
            f'SimpleMD 0.5.0 did not come to rest in every round (not settled in rounds {rounds_str}), '
            f'so the comparison uses the reading three seconds after the window appeared. '
            f"That reading is missing for {' and '.join(missing_3s)}, so no film comparison can be made."
        )
        if new['not_settled']:
            new_rounds = ', '.join(map(str, new['not_settled']))
            lines.append(f'SimpleMD Blood did not come to rest in rounds {new_rounds}.')
        return lines

    old_3s = whole_mb(old['memory_3s_mb'])
    new_3s = whole_mb(new['memory_3s_mb'])
    new_rest = whole_mb(new['memory_mb'])
    lines.append(
        f'SimpleMD 0.5.0 did not come to rest in every round (not settled in rounds {rounds_str}). '
        f'Compare both versions three seconds after the window appeared: '
        f'SimpleMD 0.5.0 uses {old_3s} MB and SimpleMD Blood uses {new_3s} MB (1 MB = 1,000,000 bytes).'
    )
    if new['not_settled']:
        new_rounds = ', '.join(map(str, new['not_settled']))
        lines.append(f'SimpleMD Blood did not come to rest in rounds {new_rounds}.')
    if new_3s == new_rest:
        lines.append(
            f"SimpleMD Blood's two readings are the same whole number of MB "
            f'({new_3s} MB at 3 s and {new_rest} MB at rest), so the film may use one figure for SimpleMD Blood.'
        )
    else:
        lines.append(
            f"SimpleMD Blood's two readings differ "
            f'({new_3s} MB at 3 s and {new_rest} MB at rest), so the film keeps two cases and names them.'
        )
    return lines


def local_table(data):
    import local
    if data.get('complete_through') != data['rounds']:
        raise ValueError('Incomplete local set')
    prev_rounds, prev_tables = local.rounds.ROUNDS, local.tables.ROUNDS
    try:
        local.rounds.ROUNDS = local.tables.ROUNDS = data['rounds']
        data['summary'] = local.summarize(data)
        header = '\t'.join(
            ['App','Version','Note','Download B','Installed B','Opening ms','Memory MiB','Distance in source lines','Still share','Longest stop ms',
             'Heading copies',*DETAIL.values(),'Memory status','Excluded'])

        def format_row(kind, app, stats):
            reason = excluded(data,kind,app)
            faults = [mode+' '+why for mode in ('word','memory','scroll')
                      if (why:=outcomes.reason(data,kind,mode,app))]
            reason = ', '.join(filter(None,[reason,*faults]))
            if reason == 'measured in another group':
                return None
            if data['part']=='scroll':
                reason = reason or data['skipped']['scroll'].get(app,'')
            samples = [r for r in data['runs'] if r['app']==app and r['kind']==kind and
                       r['outcome']=='ok' and r['round']]
            counts = sorted({r['heading_count'] for r in samples if 'heading_count' in r})
            if samples and all('load_before' in r for r in samples):
                stats['load_before'] = spread([r['load_before'] for r in samples])
            values = ['{median:g} [{min:g}, {max:g}]'.format(**stats[key]) if key in stats else '-'
                      for key in ('word_ms','memory_mb',DISTANCE,'still_share','standstill_ms')]
            info = data['apps'][app]
            return '\t'.join([info['name'],info.get('version','-'),kind,*(str(info.get(k,'-')) for k in SIZES),*values,
                              ', '.join(map(str,counts)) or '-',*details(stats),reason])

        lines = decisions(score([data])) + ['', *gaps([data])]
        lines += ['', 'Median [minimum, maximum], excluding warm-up', header]
        for kind,apps in data['summary'].items():
            if data['part']=='scroll' and kind!='five':
                continue
            for app,stats in apps.items():
                if app == 'compare':
                    continue
                row = format_row(kind, app, stats)
                if row is not None:
                    lines.append(row)
        if ('compare' in data['apps'] and data.get('part') != 'scroll'
                and data.get('left_out', {}).get('compare') != 'measured in another group'):
            compare_row = format_row('five', 'compare', data['summary'].get('five', {}).get('compare', {}))
            if compare_row is not None:
                lines += ['', 'SimpleMD 0.5.0 (5 MB test note, reading view, listed apart and never counted as a rival)',
                          header, compare_row, *film_memory(data)]
        return '\n'.join([*lines, *three_second_notes(data), *repeated(data)])+'\n'
    finally:
        local.rounds.ROUNDS, local.tables.ROUNDS = prev_rounds, prev_tables


def save(pair, dest):
    dest.mkdir(exist_ok=True)
    try:
        result = combine(pair)
    except ValueError as e:
        # The workflow still uploads the raw data when the two Macs cannot be compared.
        (dest/'results.json').write_text(json.dumps(dict(machines=pair, error=str(e)), indent=2)+'\n')
        return False
    (dest/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    (dest/'table.txt').write_text(table(result))
    return any(all(not excluded(data, kind, a) for a in ('ours', other) for data in pair)
               for other in APPS[1:] for kind in KINDS)


if __name__ == '__main__':
    if len(sys.argv) == 2:
        path = Path(sys.argv[1])
        try:
            if path.is_dir():
                results = steps.verify(path, final=True)
            else:
                verified = steps.verify(path.parent)
                if path.suffix != '.json' or path.stem not in verified:
                    raise ValueError(f'No verified result for {path.name}')
                results = {path.stem: verified[path.stem]}
        except (OSError, ValueError) as error:
            sys.exit(str(error))
        for name, data in results.items():
            ROUNDS = data['rounds']
            print(name, data.get('started',''), data.get('machine',{}).get('model',''),
                  data.get('machine',{}).get('macos',''))
            if data.get('part') == 'diary':
                print(diary_table(data),end='')
                if not diary.complete(data):
                    sys.exit(1)
            else:
                print(local_table(data),end='')
        sys.exit(0)
    if not save([json.loads(Path(p).read_text()) for p in sys.argv[1:]], Path('results')):
        sys.exit('No complete pair of measurements on both Macs')
