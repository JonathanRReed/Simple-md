"""Shuffle paired probe sheets, then reveal the key only after recording choices."""
# /// script
# requires-python = ">=3.12"
# dependencies = ["resvg-py", "pillow"]
# ///
import json, random, sys, shutil, subprocess
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image
from gallery import tile

families = 'architecture c4 class er flowchart git mindmap requirement sequence state'.split()
root = Path('.run')


def candidates(exclude, splits):
    groups = defaultdict(list)
    for split in splits:
        for path,(_,_,kind) in json.loads((root/(split+'.json')).read_text()).items():
            if kind not in families or path in exclude:
                continue
            if json.loads(Path(path+'.new').read_text())['error'] or 'error' in json.loads(Path(path+'.old').read_text()):
                continue
            groups[kind].append(path)
    return groups


def make(name,probe):
    splits = ['trial','work','real']
    if name=='third':
        count = 9
        prior = {'.run/'+line.split()[3] for line in Path('sides.tsv').read_text().splitlines()[1:]}
        splits.append('round')
    else:
        count = 6 if name=='first' else 3
        prior = [] if name=='first' else [line.split()[1] for line in (root/'first.key').read_text().splitlines()]
    groups = candidates(prior,splits)
    keys = []
    files = []
    for kind in families:
        # Spread the selection over both the shorter and the longer sources.
        pool = sorted(groups[kind],key=lambda p:Path(p).stat().st_size)
        assert len(pool)>=count,kind
        for index in range(count):
            path = pool[(2*index+1)*len(pool)//(2*count)]
            side = random.SystemRandom().choice('LR')
            keys.append(f'{kind} {path} {side}')
            file = str(root/f'sheet-{name}-{len(keys)}.mmd')
            files.append(file)
            shutil.copy(path,file)
            shutil.copy(path+'.old.svg',file+'.old.svg')
    subprocess.run([probe,*files],check=True)
    (root/(name+'.key')).write_text('\n'.join(keys)+'\n')
    for i,file in enumerate(files):
        if i%6==0:
            sheet = Image.new('RGB',(1440,6*310),'#808080')
        theme = ['light','dark'][i%2]
        bg,fg,m,l,s,a,b,c=('#ffffff #1f2328 #59636e #57606a #f6f8fa #e6edf3 #afb8c1 #0969da' if theme=='light' else '#0d1117 #e6edf3 #9da7b3 #8b949e #161b22 #222934 #3b434d #58a6ff').split()
        colors=dict(zip('bg fg m l s a b c'.split(),[bg,fg,m,l,s,a,b,c]),r='4px',tw='bold',hw='bold')
        for col,which in enumerate([theme,'old'] if keys[i].endswith('L') else ['old',theme]):
            t=tile(file+'.'+which+'.svg',bg,colors)
            t.thumbnail((696,290),Image.Resampling.LANCZOS)
            left,top=720*col,310*(i%6)
            sheet.paste(bg,(left,top,left+718,top+308))
            sheet.paste(t,(left+(720-t.width)//2,top+(310-t.height)//2))
        if i%6==5:
            sheet.save(root/f'{name}-{i//6}.png')
            if name=='third':
                sheet.resize((864,1116),Image.Resampling.LANCZOS).save(root/f'review-{i//6}.png')


def reveal(name):
    choices = Path(name+'.txt').read_text().splitlines()
    keys = (root/(name+'.key')).read_text().splitlines()
    assert len(choices)==len(keys)
    score = Counter()
    for choice,key in zip(choices,keys):
        kind,path,side = key.split()
        assert choice[0] in 'LR' and len(choice)>6
        score[kind] += side==choice[0]
        print(key,choice)
    print(score, sum(score.values()))


if __name__=='__main__':
    if len(sys.argv)==3:
        make(*sys.argv[1:])
    else:
        reveal(sys.argv[1])
