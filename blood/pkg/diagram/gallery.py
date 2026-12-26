"""Render three working cases per type, using the same scale within each pair."""
from pathlib import Path
import re,io,sys
from PIL import Image,ImageDraw,ImageFont
import resvg_py
def tile(path,bg,colors):
    svg=Path(path).read_text()
    svg=re.sub(r'var\(--_([a-z]+)\)',lambda m: colors.get(m[1],colors['fg']),svg)
    svg=re.sub(r'var\(--pele-[\w-]+,([^)]+)\)',r'\1',svg)
    svg=svg.replace('sans-serif','Helvetica')
    if re.search(r'<(?:image|script|foreignObject)\b',svg):raise ValueError(path)
    w,h=map(float,re.search('viewBox="0 0 ([.0-9]+) ([.0-9]+)"',svg).groups())
    zoom=min(2,3400/max(w,h))
    # Isolate symbols so resvg can choose a fallback without replacing the entire run.
    svg=re.sub(r'<text([^>]*)>([^<>]*⟶[^<>]*)</text>',
               lambda m:'<text'+re.sub(r' font-family="[^"]*"','',m[1])+' font-family="Inter">'+m[2]+'</text>',svg)
    data=resvg_py.svg_to_bytes(svg_string=svg,background=bg,zoom=zoom)
    return Image.open(io.BytesIO(data)).convert('RGB')
def sheet(kind,cases):
    image=Image.new('RGB',(1760,len(cases)*1200),'white')
    draw=ImageDraw.Draw(image)
    for i,case in enumerate(cases):
        base='.run/sheet-'+case+'.mmd.'
        for row,theme in enumerate(['light','dark']):
            top=600*(i*2+row)
            bg,fg,muted,line,s,a,b,c=('#ffffff #1f2328 #59636e #57606a #f6f8fa #e6edf3 #afb8c1 #0969da' if not row else '#0d1117 #e6edf3 #9da7b3 #8b949e #161b22 #222934 #3b434d #58a6ff').split()
            colors=dict(zip('bg fg m l s a b c'.split(),[bg,fg,muted,line,s,a,b,c]),r='4px',tw='bold',hw='bold')
            draw.rectangle((0,top,1760,top+599),fill=bg)
            tiles=[tile(base+which+'.svg',bg,colors) for which in [theme,'old']]
            ratio=min(1,840/max(t.width for t in tiles),526/max(t.height for t in tiles))
            for col,t in enumerate(tiles):
                t=t.resize((max(1,int(t.width*ratio)),max(1,int(t.height*ratio))),Image.Resampling.LANCZOS)
                image.paste(t,(880*col+(880-t.width)//2,top+52+(526-t.height)//2))
                title=('Blood' if col==0 else 'Pele')+'   /   '+kind+'   /   '+theme+'   /   '+case
                draw.text((880*col+24,top+16),title,font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',19),fill=fg)
    image.save('.run/full-'+kind+'.png')
    image.resize((740,round(image.height*740/image.width)),Image.Resampling.LANCZOS).save('.run/'+kind+'.png')
if __name__=="__main__": sheet(sys.argv[1],sys.argv[2:])
