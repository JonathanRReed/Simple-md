import os,sys,tempfile,subprocess,random,re
from pathlib import Path
exe=Path(sys.argv[1]).resolve()
R='key 63235 0'
S='key 63235 2'
D='key 63233 1'
T='key 9 0'
E='key 13 0'
B='key 127 0'
U='menu 54'
def check(raw):return 'source-bytes '+raw.replace(' ','␠').replace('\n','␊').replace('\r','␍')
def run(raw,steps,suffix='md'):
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp).resolve()/'session-proof'
        f.mkdir()
        note=f/('note.'+suffix)
        note.write_bytes(raw.encode())
        path=f/'steps'
        path.write_text('\n'.join([f'open {note}','menu 51',*steps]))
        p=subprocess.run([exe,'--headless-drive',path],capture_output=True,timeout=14,env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(f/'home'),SIMPLEMD_BLOOD_EDIT_ONLY=str(f)))
        return p.returncode,p.stderr.decode()
def capture(raw,steps,suffix='md'):
    rc,out=run(raw,[*steps,'menu 13','menu 11','say'],suffix)
    if rc:raise RuntimeError(out)
    return out.split(' copied [')[-1].split('] hover [')[0]
def keys(s):
    for k in re.split('(<Esc>|<CR>)',s):
        if k:yield {'<Esc>':'key 27 0','<CR>':E}.get(k,'type '+k)
def vim(raw,s):
    with tempfile.TemporaryDirectory() as t:
        path=Path(t)/'raw'
        path.write_bytes(raw.encode())
        cmd=s.replace('"','\\"').replace('<','\\<')
        args=['vim','-u','NONE','-es','-i','NONE','-n','-c','set encoding=utf-8','-c','edit ++ff=dos ++enc=utf-8 raw','-c','set nofixendofline','-c','normal! gg0']
        for part in cmd.split('|'):
            args+=['-c','execute "normal! '+part+'"']
        subprocess.run(args+['-c','wq!'],check=True,cwd=t,timeout=4)
        return path.read_bytes().decode()
def compare():
    raw='one two 😀\r\nred fox\r\none end'
    seq=[p+k for p in ['','w','j','G','2l','2w','j$'] for k in ['x','2x','X','dw','d2w','de','db','d$','d0','dj','dk','dd','2dd','diw','daw','yiwp','yyp','ddp','vld','Vjd','Vkd','x.','dw.','rZ','2rZ','cwQ<Esc>','ciwA<Esc>','iB<Esc>','aB<Esc>','maw`ax','"ayyj"ap']]
    seq+=['/one<CR>x','/one<CR>nx','?one<CR>x','/fox<CR>Nx','/😀<CR>x','/red<CR>daw','ccQ<Esc>','ccQ<Esc>j.','ciwQ<Esc>|u','iQ<Esc>|u','oQ<Esc>|u','dG','Gdgg','ggd2j','dd|u','VjyGp','Gmaij<Esc>`ax','2d3w','Gddp']
    bad=0
    aborted=0
    for s in seq:
        expected=vim(raw,s)
        if s=='G"ayyj"ap':
            # :normal! aborts remaining input on a failed j. A subsequent
            # paste is a separate command in an interactive editor.
            assert expected==raw
            aborted+=1
            expected=vim(raw,'G"ayyj|"ap')
        got=capture(raw,['menu 167',*keys(s.replace('|',''))])
        if expected!=got:
            bad+=1
            print(s,repr(expected),repr(got),flush=True)
    print('comparisons',len(seq),'different',bad,'normal! batches split after an impossible motion',aborted)
    assert bad==0
if __name__=='__main__':compare()
