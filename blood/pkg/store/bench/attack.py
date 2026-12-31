from pathlib import Path
import sys, random, time, subprocess, os, tempfile, collections
exe = Path(sys.argv[1]).resolve()
rng = random.Random(1223)
def kill(root, op, delay=0):
    with subprocess.Popen([exe,op,root], stdout=subprocess.PIPE) as p:
        assert p.stdout.read(1) == b'.', (op,p.poll())
        if delay: time.sleep(delay)
        p.kill()
        assert p.wait() == -9
def kills():
    for i in range(60):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            doc=root/'doc'
            doc.write_bytes(b'base')
            op=['burst','before','compact'][i%3]
            kill(root,op,rng.random()*.009 if op=='compact' else 0)
            for _ in range(2): kill(root,'recover')
            subprocess.run([exe,'inspect',root],check=True)
            kill(root,'clear',rng.random()*.0002)
            assert doc.read_bytes()==b'base'
    print('60 cycles, 240 kills')
def patient(doc):
    # Volumes without exchange have a moment in which the name is free.
    while True:
        try: return doc.open('r+b',buffering=0)
        except FileNotFoundError: pass
def read(p):
    try: return p.read_bytes()
    except FileNotFoundError: return b''
def held(root):
    """A program that opened the note earlier is halfway through writing it when the app saves.
    The app waits a quarter of a second for it. A round in which this machine stalled for longer
    than that says nothing, so it is done again."""
    halfway=done=stalled=0
    while done<40:
        doc=root/'doc'
        with doc.open('wb',buffering=0) as f, subprocess.Popen([exe,'race',doc,'1'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
            f.write(b'first half')
            p.stdin.write(b'.')
            p.stdin.flush()
            start=time.monotonic()
            time.sleep(rng.uniform(.02,.1))
            f.write(b', second half')
            f.close()
            pause=time.monotonic()-start
            line=p.stdout.readline()
        files=[x.read_bytes() for x in root.iterdir()]
        for x in root.iterdir(): x.unlink()
        if pause>=.2:
            stalled+=1
            assert stalled<20,'this machine is too slow for the check'
            continue
        # What the app had read, it may replace.
        assert b'second half' in line or any(b'second half' in b for b in files),(line,files,pause)
        halfway+=b'second half' not in line
        done+=1
    print('40 saves while another program was writing,',halfway,'of them halfway,',stalled,'rounds repeated',flush=True)
    assert halfway>=10,halfway
def race(root,rounds,allowed=()):
    doc=root/'doc'
    totals=collections.Counter()
    with subprocess.Popen([exe,'race',doc,str(rounds)],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
        for i in range(rounds):
            seed=f'seed{i}'.encode()
            other=f'other{i}'.encode()
            local=f'local{i}'.encode()
            doc.write_bytes(seed)
            kind=i%4
            p.stdin.write(b'.')
            p.stdin.flush()
            time.sleep(rng.uniform(0,.008))
            if kind==1:
                (root/'tmp').write_bytes(other)
                seen=read(doc)
                os.replace(root/'tmp',doc)
            else:
                with patient(doc) as f:
                    seen=f.read()
                    if kind!=2:
                        f.seek(0)
                        f.truncate()
                    if kind==3:
                        f.write(other[:3])
                        time.sleep(rng.uniform(0,.012))
                        f.write(other[3:])
                    else:
                        f.write(other)
            status,_,baseline=p.stdout.readline().rstrip(b'\n').partition(b' ')
            assert status, p.poll()
            totals[status.decode()]+=1
            files=[x.read_bytes() for x in root.iterdir()]
            if not any(other in b for b in files) and other not in baseline:
                totals['outside lost '+str(kind)]+=1
                print('lost',kind,status,'baseline',baseline,'seen',seen,{x.name[:14]:x.read_bytes()[:20] for x in root.iterdir() if x.name[0]!='.'},flush=True)
            if status in [b'saved',b'conflict'] and not any(local in b for b in files) and local not in seen:
                totals['blind external overwrite '+str(kind)]+=1
            for x in list(root.iterdir()):
                if x!=doc:x.unlink(missing_ok=True)
        assert p.wait()==0
    print(rounds,dict(totals),flush=True)
    assert not any(k.startswith('outside lost') and k not in allowed for k in totals)
    return totals
if __name__=='__main__':
    kills()
    with tempfile.TemporaryDirectory() as td:held(Path(td))
    from late import late
    late()
    with tempfile.TemporaryDirectory() as td:race(Path(td),3200)
