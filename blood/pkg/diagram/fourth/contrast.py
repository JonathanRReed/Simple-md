"""Measure every exported caption against the fills under its SVG anchor."""
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET


def rgb(value):
    return tuple(v / 255 for v in bytes.fromhex(value[1:]))


def luminance(color):
    def linear(c):
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055)**2.4
    return sum(w * linear(c) for w, c in zip((.2126, .7152, .0722), color))


def over(el, bg):
    a = float(el.get('fill-opacity', '1'))
    return tuple(a*c + (1-a)*b for c, b in zip(rgb(el.get('fill')), bg))


def covers(el, x, y):
    if el.tag.endswith('}rect'):
        dx, dy = x-float(el.get('x')), y-float(el.get('y'))
        dx = min(dx, float(el.get('width'))-dx)
        dy = min(dy, float(el.get('height'))-dy)
        r = float(el.get('rx', 0))
        return min(dx, dy) >= 0 and max(r-dx, 0)**2 + max(r-dy, 0)**2 <= r*r
    for tri in el.get('d').split('M')[1:]:
        a, b, c, d, e, f = map(float, re.split(r' L | ', tri.strip(' Z')))
        sides = [(u-x)*(t-y)-(v-y)*(s-x) for u,v,s,t in
                 [(a,b,c,d), (c,d,e,f), (e,f,a,b)]]
        if min(sides) >= 0 or max(sides) <= 0:
            if (c-a)*(f-b) != (d-b)*(e-a):
                return True
    return False


def captions(path):
    page = rgb('#0d1117' if path.name.endswith('.dark.svg') else '#ffffff')
    fills = []
    for el in ET.parse(path).getroot():
        if el.tag.endswith('}text'):
            x, y = float(el.get('x')), float(el.get('y'))
            bg = page
            for shape in fills:
                if covers(shape, x, y):
                    bg = over(shape, bg)
            a, b = sorted([luminance(over(el, bg)), luminance(bg)])
            yield (b+.05)/(a+.05), el.text, el.get('fill'), [round(c*255) for c in bg]
        elif el.get('fill', 'none') != 'none':
            fills.append(el)


if __name__ == '__main__':
    failed = False
    for folder in map(Path, sys.argv[1:]):
        total = low = 0
        worst = 21
        for path in sorted(folder.glob('sheet-*.mmd')):
            for theme in ('light', 'dark'):
                file = Path(f'{path}.{theme}.svg')
                if not file.stat().st_size:
                    continue
                for ratio, label, fg, bg in captions(file):
                    total += 1
                    worst = min(worst, ratio)
                    if ratio < 4.5:
                        print(file, round(ratio, 3), repr(label), fg, bg)
                        low += 1
        print(folder.name, total, 'captions,', low, 'below 4.5, minimum', round(worst, 4))
        failed |= low > 0 or not total
    sys.exit(int(failed))
