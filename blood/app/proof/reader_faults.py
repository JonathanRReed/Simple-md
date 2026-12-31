"""In mac-slot, after app/build-app. Build one disposable copy, never launch the bundle.
The window controls run separately through tools/proofs build/reader-faults NAME.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root=Path(__file__).resolve().parents[2]
cache=Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(root/"app").encode()).hexdigest()[:12]
exe=root/"build/reader-faults"


def build(stage):
    def patch(path,before,after):
        file=stage/path
        data=file.read_bytes()
        assert data.count(before.encode())==1, (path,before)
        file.write_bytes(data.replace(before.encode(),after.encode()))
    # Fix the random suffix so we can put a real file in the way before paste.
    patch("app/assets.blood","asset_name(s.path,store.Disk.nonce(),ext)","asset_name(s.path,17u64,ext)")
    # Delay only the generated link targets. Check the actual worker, clock and picker.
    patch("app/native/links.inc","    if (n < 2 || n >= PATH_MAX",'''    if (m==9 && !memcmp(path,"slow-",5)) {
        fprintf(stderr,"checked %.*s\\n",(int)m,path);
        [NSThread sleepForTimeInterval:0.8];
    }
    if (n < 2 || n >= PATH_MAX''')
    patch("app/native/assets.inc","O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC",
          'O_WRONLY|O_CREAT|(getenv("BREAK_EXCLUSIVE") ? 0 : O_EXCL)|O_CLOEXEC')
    patch("app/links.blood","    check_until(source,folder,std.perf.now_ns()+LINK_WORK_NS)",
          '    check_until(source,folder,std.perf.now_ns()+if folder.ends_with("/early") { 400_000_000u64 } else { LINK_WORK_NS })')
    patch("app/links.blood","ui.WindowHost.now_ns()+LINK_WAIT_NS",'ui.WindowHost.now_ns()+if folder.ends_with("/normal") || folder.ends_with("/early") { LINK_WAIT_NS } else { 400_000_000u64 }')
    patch("app/viewer.blood",'title:"$w × $h    ${c.caption}"','title:"$h × $w    ${c.caption}"')
    patch("app/input.blood","std.f32.abs(y-start)>3.0","std.f32.abs(y-start)>=3.0")
    patch("app/frame.blood","selection_count(p.selected_count.words,p.selected_count.characters)} / $label",
          "selection_count(p.selected_count.words+1,p.selected_count.characters)} / $label")
    patch("app/outline.blood","p.motion && !reduce","!reduce")
    patch("app/menus.blood",'"Strikethrough", "X", CMD | SHIFT','"Strikethrough", "Y", CMD | SHIFT')
    patch("app/menus.blood",'"Side by Side", "2", CMD | ALT','"Side by Side", "6", CMD | ALT')
    patch("app/menus.blood",'"Find and Replace…", "f", CMD | ALT','"Find and Replace…", "9", CMD | ALT')
    patch("app/voices.blood","flags: ui.SELECTED, reserved: 0","flags: 0, reserved: 0")
    patch("app/native/toolbar.inc","case 124: case 125: i=(i+1)%4; break;","case 124: case 125: return;")
    subprocess.run([root/"bloodw","build","app.main","--release","-o",exe],cwd=stage,check=True)


def drive(base,actions,broken=False):
    steps=base/"steps"
    steps.write_text("\n".join([f"open {base/'Pier.md'}",*actions]))
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/"home"),SIMPLEMD_BLOOD_EDIT_ONLY=str(base),
             SIMPLEMD_BLOOD_DRAW="cpu")
    if broken: env["BREAK_EXCLUSIVE"]="1"
    return subprocess.run([exe,"--headless-drive",steps],capture_output=True,timeout=12,env=env,text=True)


def boundaries():
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp).resolve()
        (base/"home").mkdir()
        (base/"home/config").write_text("autosave=false\n")
        note=base/"Pier.md"
        note.write_text("Keep")
        existing=base/"assets/Pier-17.png"
        existing.parent.mkdir()
        existing.write_bytes(b"Original")
        picture=base/"Moon.png"
        picture.write_bytes((root/"spikes/page/moon.png").read_bytes())
        for broken in (False,True):
            out=drive(base,["menu 51",f"image-board {picture}","menu 12","source-bytes Keep",
                           "notice-is Could not import assets/Pier-17.png."],broken)
            if broken:
                assert out.returncode==1 and "FAILED source-bytes Keep" in out.stderr and existing.read_bytes()!=b"Original",out.stderr
            else:
                assert out.returncode==0 and existing.read_bytes()==b"Original",out.stderr
            assert note.read_text()=="Keep"
        print("Pre-existing PNG protected, exclusive-write omission caught",flush=True)
        for name in ("normal","early"):
            folder=base/name
            folder.mkdir()
            (folder/"Pier.md").write_text(" ".join(f"[bad](slow-{i}.md)" for i in range(3)))
            result=drive(folder,["menu 98","link-state incomplete","choices slow-0.md|slow-1.md"])
            visits=[s for s in result.stderr.splitlines() if s.startswith("checked ")]
            if name=="normal":
                assert result.returncode==0 and visits==["checked slow-0.md","checked slow-1.md"],result.stderr
            else:
                assert result.returncode==1 and "FAILED choices" in result.stderr and visits==["checked slow-0.md"],result.stderr
            print(name,visits,flush=True)


def negative(case):
    script,reason=case
    cmd=([sys.executable,"-B"] if script.endswith(".py") else [])+[root/"app/proof"/script,exe]
    result=subprocess.run(cmd,timeout=45,text=True,capture_output=True)
    output=result.stdout+result.stderr
    assert result.returncode and reason in output,(script,output[-550:])
    print(script,"caught",reason,flush=True)


if __name__=="__main__":
    if "--reuse" not in sys.argv:
        with candidate(mirror) as stage: build(stage)
    with ThreadPoolExecutor(max_workers=2) as pool:
        runs=[pool.submit(boundaries)]
        for case in [("chart","FAILED info-has"),("reader_edits.py","FAILED info-has"),
                     ("daily_link_worker.py","FAILED link-worker stall"),("nav_controls.py","FAILED rail-threshold"),
                     ("night_motion.py","AssertionError")]:
            runs.append(pool.submit(negative,case))
        for run in runs: run.result()
