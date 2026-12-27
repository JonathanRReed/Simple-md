"""Run one case per tools/proofs call. Set CASE to the name."""
from vim_reference import *
assert os.environ.get("MAC_SLOT_HELD")
case=os.environ.get('CASE','search_commit')
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp).resolve()
    peer=f/'peer.md'
    peer.write_text('peer')
    raw='foo bar'
    suffix='md'
    search=['menu 71','literal foo','matches 1 matches']
    if case=='search_typing':
        steps=[*search,D,'type X',check(raw+'X'),'type Y',check(raw+'XY')]
    elif case=='search_commit':
        steps=[*search,D,'commit X',check(raw+'X'),'commit Y',check(raw+'XY')]
    elif case=='selection':
        steps=[D,*['key 63234 2']*3,*search,check(raw),'carets 7,4','menu 15','carets 0,3']
    elif case=='late':
        raw='teh'
        steps=[D,'key 32 0','type X',*['say']*9,check('teh X')]
    elif case=='vim_focus':
        steps=['menu 167','menu 71','to 100 112','click','stroke 6 z',check(raw)]
    elif case=='vim_search':
        steps=['menu 167',*search,D,'stroke 6 z',check(raw)]
    elif case=='vim_ime':
        steps=['menu 167','vim-mode NORMAL','mark に','commit 日本',check(raw)]
    elif case=='ime_search':
        steps=[*search,D,'mark に','replace-all Z','commit 日本',check(raw+'日本')]
    elif case=='ime_table':
        raw='a|b\r\n-|-\r\nx|y'
        steps=['mark に',T,'commit 日本',check('日本'+raw)]
    elif case=='ime_tab':
        steps=['mark に',f'open {peer}',check('peer'),'cmd {',check('に'+raw)]
    elif case=='regex':
        raw='😀a1\r\nb2\r\na3\r\nb4'
        steps=['menu 71',r'pattern a(\d)\r\nb(\d)','matches 2 matches','replace-all a$2-b$1',check('😀a2-b1\r\na4-b3'),U,check(raw),'pattern (?=a)','matches 0 matches','replace-all X',check(raw),'literal a','replace-all aa',check(raw.replace('a','aa')),U,check(raw)]
    elif case.startswith('race'):
        raw=('foo '+('bar '*22)+'\n\n')*2100
        steps=['menu 71','cancel-search foo']
        if case=='race_disk':
            steps+=['say']*14+['matches 1 matches','replace-all ok',check('ok new'),U,check('foo new')]
        if case=='race_edit':
            steps+=['type X','matches 1000+ matches','replace-all apple',check('X'+raw.replace('foo','apple')),U,check('X'+raw)]
        if case=='race_undo':
            steps=['type X',*steps,U,'matches 1000+ matches','replace-all apple',check(raw.replace('foo','apple')),U,check(raw)]
        if case=='race_tab':
            steps+=[f'open {peer}','menu 51','menu 78',check('peer'),'cmd {',check(raw)]
        if case=='race_close':steps+=['cmd w',check('peer'),'say',check('peer')]
    elif case.startswith('correct'):
        prefix,suf={'front':('---\n','\n---\n'), 'math':('$$\n','\n$$'), 'code':('```\n','\n```'), 'mdx':('{\n','\n}'), 'link':('[link](\n','\n)')}[case[7:]]
        if case.endswith('mdx'):suffix='mdx'
        raw=prefix+'teh'+suf
        steps=[*[R]*(len(prefix)+3),'key 32 0',check(prefix+'teh '+suf)]
    elif case.startswith('perf'):
        raw={'small':10000,'big':10485760,'table':0,'many':0}[case[4:]]
        if raw:
            target=raw
            para='abc '*249+'a.\n\n'
            raw=('abc abc abc abc foo '+para*(target//1000+1))[:target]
            steps=['type Q',R]*5+search
        elif case=='perftable':
            raw='a|b\n-|-\n'+'x|y\n'*2000
            steps=[E]
        else:
            raw='A x\n'*200
            steps=[S,'menu 164']
        steps+=(['type Q',R,U]*5 if case=='perfmany' else [R,'type Q']*5)
        if case=='perftable':steps+=[T,E]*4
    else: raise ValueError(case)
    note=f/('note.'+suffix)
    note.write_bytes(raw.encode())
    path=f/'steps'
    path.write_text('\n'.join([*([f'open {peer}'] if case=='race_close' else []),f'open {note}','menu 51',*steps]))
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(f/'home'),SIMPLEMD_BLOOD_EDIT_ONLY=str(f))
    if case.startswith('race'):env['SIMPLEMD_PROOF_DELAY']='1'
    p=subprocess.Popen([exe,'--window-drive',path],stderr=subprocess.PIPE,env=env)
    if case=='race_disk':
        import select
        assert select.select([p.stderr],[],[],8)[0]
        assert p.stderr.readline()==b'worker started\n'
        note.write_text('foo new')
    out=p.communicate(timeout=15)[1].decode()
    if case.startswith('race') and case!='race_disk' and exe.name=='worker':
        assert 'worker started' in out,out[:200]
    if case.startswith('perf'):
        (Path(os.environ['TMPDIR'])/(case+'.log')).write_text(str(os.getloadavg())+'\n'+out)
    print(case,p.returncode,out[-210:])
    sys.exit(p.returncode)
