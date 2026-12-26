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
def race(root,rounds):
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
                seen=doc.read_bytes()
                os.replace(root/'tmp',doc)
            else:
                with doc.open('r+b',buffering=0) as f:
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
            if status in [b'saved',b'conflict'] and not any(local in b for b in files) and local not in seen:
                totals['blind external overwrite '+str(kind)]+=1
            for x in root.iterdir():
                if x!=doc:x.unlink()
        assert p.wait()==0
    print(rounds,dict(totals),flush=True)
if __name__=='__main__':
    kills()
    with tempfile.TemporaryDirectory() as td:race(Path(td),3200)
