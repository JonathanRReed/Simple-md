"""Kill a private headless build after each successful store operation, including cleanup."""
import hashlib
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile

from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
app = root/"app"
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror = cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]


def install(stage):
    def patch(name, old, new):
        p = stage/name
        source = p.read_text()
        assert old in source,old
        p.write_text(source.replace(old,new,1))
    patch("app/native.blood","    fn start(", '    fn arm() = "sm_arm"\n    fn start(')
    patch("app/drive.blood",'        if what == "benchmark-picker"', '''        if what == "arm" { Mac.arm(); continue }
        if what == "benchmark-picker"''')
    # The only simulated UI decision is explicit discard or revert.
    patch("app/editor.blood"," || o.headless { continue }\n            if Mac.close_choice(s.path,1) != 2"," { continue }\n            if !o.headless && Mac.close_choice(s.path,1) != 2")
    answer = 'match o.close_word() { "save" => 1, "discard" => 2, _ => 0 }'
    patch("app/editor.blood",answer,"if o.headless_close_choices.is_empty() { return 2 }\n    "+answer)
    p = stage/"pkg/store/native/files.c"
    body = p.read_text()
    extra = r'''
#include <signal.h>
#include <stdatomic.h>
static atomic_int step;
static atomic_int armed;
void sm_arm(void) { armed=1; }
static void point(const char *name) {
    if (!armed && !getenv("ARM_RECOVERY")) return;
    int n = ++step;
    fprintf(stderr,"boundary %d %s\n",n,name);
    if (getenv("STOP_AT") && n == atoi(getenv("STOP_AT"))) raise(SIGKILL);
}
'''
    # Include the move and unlink inside the guarded removal itself.
    body = body.replace("else if (fstatat(dir,", 'else if ((point("detach"),0) || fstatat(dir,')
    body = body.replace('if (dir >= 0) close(dir);','if (!rc) point("unlink");\n    if (dir >= 0) close(dir);')
    for name,args in re.findall(r'^int smd_(\w+)\(([^)]*)\) \{',body,re.M):
        if name not in ("create","write","flush","metadata","publish","remove","sync","claim","verify_name","remove_version","lock_dir"):
            continue
        values = ",".join(re.findall(r'(\w+)(?:,|$)',args))
        body = body.replace(f"int smd_{name}(",f"static int test_{name}(",1)
        extra += f'''int smd_{name}({args}) {{
    int rc=test_{name}({values});
    if (rc>=0) point("{name}");
    return rc;
}}
'''
    p.write_text("static void point(const char *);\n"+body+extra)


def run(exe, action, stop):
    with tempfile.TemporaryDirectory(dir=exe.parent) as temp:
        cwd = Path(temp)/"session-proof"
        cwd.mkdir(mode=0o700)
        settings = Path(temp)/"home"
        settings.mkdir()
        (settings/"config").write_text("autosave = false\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(cwd), SIMPLEMD_BLOOD_HOME=str(settings))
        path = cwd/"note.md"
        path.write_text("base")
        script = cwd/"steps"
        edit = f"open {path}\nmenu 51\ntype mine\n"
        if action=="recover":
            script.write_text(edit)
            subprocess.run([exe,"--headless-drive",script],env=env,check=True,timeout=10)
            env["ARM_RECOVERY"]="1"
            script.write_text("say\n")
        else:
            command={"replace":"menu 52","revert":"menu 120","discard":"menu 7"}[action]
            script.write_text(edit+"arm\n"+command+"\n")
        result = subprocess.run([exe,"--headless-drive",script],env=dict(env,STOP_AT=str(stop)),
                                capture_output=True,text=True,timeout=10)
        points = re.findall(r'^boundary (\d+) (\w+)',result.stderr,re.M)
        assert result.returncode==(-signal.SIGKILL if stop else 0),(action,stop,result.stderr)
        disk = path.read_bytes()
        assert disk in ([b"base",b"minebase"] if action=="replace" else [b"base"])
        extras = [p for p in cwd.iterdir() if p.name not in ("note.md","steps",".drafts","log")]
        conflicts = [p for p in extras if p.is_file() and p.name.startswith("simplemd-conflict-")]
        cleanup_dirs = [p for p in extras if p.is_dir() and p.name.startswith(".simplemd-")]
        assert len(conflicts) <= 1 and len(cleanup_dirs) <= 1 and len(extras) == len(conflicts) + len(cleanup_dirs), (action,stop,extras)
        if not stop:
            assert not extras, (action,extras)
        logdir = cwd/"log"
        logdir.mkdir(mode=0o700,exist_ok=True)
        drafts=[]
        for item in (cwd/".drafts").glob("draft-*.smd"):
            log = logdir/item.name
            item.rename(log)
            data = subprocess.run([exe,"--journal-read"],env=env,capture_output=True,timeout=8)
            if data.returncode==0:
                drafts.append(data.stdout)
            else:
                assert action=="recover" and log.stat().st_size==0,(action,stop,log.stat().st_size)
            log.unlink()
        if action in ("recover","replace"):
            assert b"minebase" in drafts+[disk],(action,stop,drafts,disk)
        if action=="revert":
            assert drafts in ([b"minebase"],[b"base"]),(action,stop,drafts)
            if not stop: assert drafts==[b"base"]
        if action=="discard":
            assert drafts==([] if any(name=="remove" for _,name in points) else [b"minebase"])
        return points


subprocess.run([app/"alone","check","app"],check=True)
with candidate(mirror) as stage:
    install(stage)
    exe = stage/"probe"
    subprocess.run([root/"bloodw","build","app.main","--release","-o",exe],cwd=stage,check=True)
    print("load",os.getloadavg(),flush=True)
    for action in ("replace","recover","revert","discard"):
        trace=run(exe,action,0)
        assert trace,action
        print(action,trace,flush=True)
        for i,(n,name) in enumerate(trace,1):
            assert int(n)==i
            assert run(exe,action,i)==trace[:i],(action,i,name)
        print(action,len(trace),"kills passed",flush=True)
