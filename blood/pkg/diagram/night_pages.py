"""Native 2x reader sheets and repeated frame timings. Run inside mac-slot."""
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
from PIL import Image, ImageChops
from night import run, sources

assert os.environ['MAC_SLOT_HELD']
folder = Path('../../build').resolve()/sys.argv[1]
folder.mkdir(exist_ok=True)
app = Path(sys.argv[2]).resolve()
note = run.resolve()/'night.md'

def draw(name, raw, theme, height):
    note.write_text(raw)
    path = folder/f'{name}-{theme}.png'
    p = subprocess.run([app,'--headless-render',note,path,'--width','760','--height',str(height),'--theme',theme],
                       check=True,capture_output=True,timeout=15)
    assert note.read_text()==raw
    with Image.open(path) as img:
        assert img.width == 1520, img.size
        image = img.convert('RGB')
        rect = ImageChops.difference(image,Image.new('RGB',image.size,image.getpixel((0,0)))).getbbox()
        assert rect, name
        image.crop((0,0,1520,min(image.height,rect[3]+36))).save(path)
    return int(re.search(rb'draw (\d+) us',p.stderr)[1])

def fence(raw):
    return f'```mermaid\n{raw}```\n'

for theme in ['light','dark']:
    for stem,source in sources():
        draw(stem,fence(source),theme,1600 if stem.endswith('-2') else 960)
    draw('math',Path('../page/proof/pages/math.md').read_text(),theme,1400)
    draw('units',r"""Moving at $\qty{9.81}{\metre\per\second\squared}$ or $\SI{32}{ft/s}$.

$$
\hat x + \widetilde{ABC} = \textcolor{orange}{\cancel{12}} + \vec y
$$

$$
\left(\frac{\sum_{i=1}^n i}{n}\right) \qquad \lim_{x\to 0} \frac{\sin x}{x}
$$

$$
\begin{aligned}a&=\text{مدينة}\\b&=\text{東京}\end{aligned}
$$
""",theme,700)
    draw('bad',fence('flowchart TD\nA -->\n'),theme,480)
for name in ['flow-0','sequence-2','packet-2']:
    raw = fence(dict(sources())[name])
    times = [draw('time',raw,'light',900) for _ in range(9)]
    print(name,statistics.median(times),max(times),'us draw including chart layout, nine frames')
