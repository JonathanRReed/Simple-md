"""Check the app's TeX shapes, inert HTML and printed page. Run from blood."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from lxml import html
from PIL import Image, ImageChops

assert os.environ['MAC_SLOT_HELD']
app = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=Path('build').resolve()) as tmp:
    folder = Path(tmp)
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(folder/'home'),
               SIMPLEMD_BLOOD_EDIT_ONLY=str(folder), SIMPLEMD_BLOOD_DRAW='cpu')
    file = folder/'note.md'

    def render(text, kind='png', theme='light'):
        file.write_text(text)
        output = folder/('read.'+kind)
        output.unlink(missing_ok=True)
        opts = ['--theme',theme,'--width','760','--height','900'] if kind=='png' else ['--'+kind]
        subprocess.run([app,'--headless-render',file,output,*opts], env=env, check=True,
                       timeout=15,capture_output=True)
        assert file.read_text()==text
        return output

    samples = [
        (r'\qty{9.81}{\metre\per\second\squared}',r'{9.81}\,\mathrm{m/s^{2}}'),
        (r'\SI{32}{ft/s}',r'{32}\,\mathrm{ft/s}'),
        (r'\unit{\kilo\gram}',r'\mathrm{kg}'),
    ]
    for theme in ['light','dark']:
        for qty, standard in samples:
            def line(source):
                return render('At $'+source+'$ again.',theme=theme).read_bytes()
            assert line(qty)==line(standard)!=line(r'\unknown{12}'),qty
        # Compare the ink baseline of a math digit with its two neighbors.
        def bounds(raw):
            img=Image.open(render(raw,theme=theme)).convert('RGB')
            bg=Image.new('RGB',img.size,img.getpixel((0,0)))
            diff=ImageChops.difference(img,bg).convert('L').point(lambda x:255 if x>64 else 0)
            return diff.getbbox()
        normal=bounds('1')
        formula=bounds('$1$')
        assert normal and formula and abs(normal[3]-formula[3])<=3,(normal,formula)

        # The widest STIX accent alone covers only the middle letters.
        for accent in (r'\widehat',r'\widetilde'):
            img=Image.open(render('$'+accent+'{ABCDE}$',theme=theme)).convert('RGB')
            bg=Image.new('RGB',img.size,img.getpixel((0,0)))
            ink=ImageChops.difference(img,bg).convert('L').point(lambda x:255 if x>64 else 0)
            ink=ink.crop(ink.getbbox())
            gap=next(y for y in range(ink.height) if not ink.crop((0,y,ink.width,y+1)).getbbox())
            def span(region):
                left,_,right,_=region.getbbox()
                return right-left
            top=ink.crop((0,0,ink.width,gap))
            mark=span(top)
            letters=span(ink.crop((0,gap,ink.width,ink.height)))
            assert mark>=letters*0.9,(accent,mark,letters)
            assert sum(top.getprojection()[0])==mark,(accent,mark)

    body=r"""At $\qty{12}{m/s}$ and $\text{<script>}$.

$$
\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}
$$

$$
\left(\frac{a}{b}\right)+\textcolor{red}{\cancel{x}}
$$

```mermaid
flowchart LR
A[Desk] --> B[Files]
click A "https://example.invalid/link"
```

```mermaid
flowchart LR
A -->
```

$\href{https://example.invalid/}{bad}$
"""
    root=html.parse(str(render(body,'html')))
    assert len(root.xpath('//math'))==4
    assert len(root.xpath('//mtable/mtr/mtd'))==4 and root.xpath('//mfrac')
    assert root.xpath('//menclose[@notation="updiagonalstrike"]')
    assert root.xpath('//mtext/text()')==['<script>']
    assert len(root.xpath('//svg[@class="mermaid"]'))==1
    assert root.xpath('//svg/text/text()')==['Desk','Files']
    assert not root.xpath('//a|//script|//svg//*[@href or @onclick]|//math//*[@href or @onclick]')
    assert root.xpath('//pre/text()')[-1].strip().endswith('A -->')
    assert root.xpath('//code/text()')[-1].startswith(r'\href')
    pdf=render(body.split('click A')[0]+'\n```\n','pdf')
    images=subprocess.check_output(['pdfimages','-list',pdf],text=True)
    assert any(row.split()[2]=='image' for row in images.splitlines()[2:])
    def sheet(raw):
        return subprocess.check_output(['pdftoppm','-r','96','-singlefile',render(raw,'pdf')])
    assert sheet(r'$\qty{12}{m/s}$')==sheet(r'${12}\,\mathrm{m/s}$')!=sheet(r'$\qty{13}{m/s}$')
    print('Unit equivalents, inline baselines, inert vectors and printable formulas passed')
