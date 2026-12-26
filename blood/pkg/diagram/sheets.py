"""Render static comparison sheets with resvg. No browser or document scripts."""
from cases import kinds,Path
import re,io
from PIL import Image,ImageDraw,ImageFont
import resvg_py
Path('pictures').mkdir(exist_ok=True)
thumb=Image.new('RGB',(1200,4*300),'white')
for index,kind in enumerate(kinds):
    base='.run/sheet-'+kind+'.mmd.'
    image=Image.new('RGB',(1440,1080),'white')
    draw=ImageDraw.Draw(image)
    for row,theme in enumerate(['light','dark']):
        bg,fg,muted,line,s,a,b,c=('#ffffff #1f2328 #59636e #57606a #f6f8fa #e6edf3 #afb8c1 #0969da' if not row else '#0d1117 #e6edf3 #9da7b3 #8b949e #161b22 #222934 #3b434d #58a6ff').split()
        colors=dict(zip('bg fg m l s a b c'.split(),[bg,fg,muted,line,s,a,b,c]),r='4px',tw='bold',hw='bold')
        draw.rectangle((0,row*540,1440,row*540+539),fill=bg)
        for col,which in enumerate([theme,'old']):
            svg=Path(base+which+'.svg').read_text()
            svg=re.sub(r'var\(--_([a-z]+)\)',lambda m: colors[m[1]],svg)
            svg=re.sub(r'var\(--pele-[\w-]+,([^)]+)\)',r'\1',svg)
            svg=svg.replace('sans-serif','Helvetica')
            data=resvg_py.svg_to_bytes(svg_string=svg,background=bg,zoom=2.0)
            tile=Image.open(io.BytesIO(data)).convert('RGB')
            tile.thumbnail((684,456),Image.Resampling.LANCZOS)
            image.paste(tile,(720*col+(720-tile.width)//2,540*row+56+(456-tile.height)//2))
            title=('Blood' if col==0 else 'Pele')+'   /   '+kind+'   /   '+theme
            draw.text((720*col+24,540*row+16),title,font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',20),fill=fg)
    image.save('pictures/'+kind+'.png')
    thumb.paste(image.resize((400,300)),(index%3*400,index//3*300))
thumb.save('.run/contact.png')
