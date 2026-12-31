"""Time the guarded app loop in a private instrumented build."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from instrument import candidate
import sys

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
app = root/"app"
subprocess.run([app/"alone","check","app"], check=True)
mirror = cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
with candidate(mirror) as stage:
    def patch(name,old,new):
        p = stage/"app"/name
        s = p.read_text()
        assert old in s, old
        p.write_text(s.replace(old,new,1))
    if sys.argv[1:2]==["life"]:
        import life
        patch("native/app.m","#include <fcntl.h>",'#include <fcntl.h>\n#include "measure.inc"')
        life.install(app,stage,patch)
        subprocess.run([root/"bloodw","build","app.main","--release","-o","life"],cwd=stage,check=True)
        shutil.copy(stage/"life",root/"build/life")
        sys.exit(0)
    shutil.copy(app/"proof/editor_measure.in",stage/"app/editor_measure.blood")
    patch("native/app.m","#include <fcntl.h>",'#include <fcntl.h>\n#include "measure.inc"')
    patch("native.blood","fn start(", 'fn mark(stage: u32) = "sm_mark"\n    fn start(')
    patch("drive.blood","let ok = d.play",'''if what == "measure" {
            std.hot.box_put<Desk>(id, move d)
            measure_editor(id,mut papers,jobs,news,io,rest)
            continue
        }
        let ok = d.play''')
    patch("../pkg/session/session.blood","pub linear struct Session {",
          "pub linear struct Session {\n    pub parse_ns: u64 = 0")
    patch("../pkg/session/session.blood","    let (next, changes) = s.tree.edited(s.doc.text(), delta)",
          "    let parse_start = std.perf.now_ns()\n    let (next, changes) = s.tree.edited(s.doc.text(), delta)\n    s.parse_ns = std.perf.now_ns()-parse_start")
    patch("editor.blood","struct Editor {","struct Editor {\n    profile: [u64; 4] = [0; 4]")
    patch("editor.blood","    let commands =", "    p.editor.profile[0] = std.perf.now_ns()\n    let commands =")
    patch("source.blood","    p.editor.reveal = false", "    p.editor.profile[1] = std.perf.now_ns()\n    p.editor.reveal = false")
    patch("source.blood","    ui.MacClient.put(id, move c)\n    let _", "    p.editor.profile[2] = std.perf.now_ns()\n    ui.MacClient.put(id, move c)\n    let _")
    patch("pane.blood","    let shown = p.stage.show(p.host, flags) != 0", "    p.editor.profile[3] = std.perf.now_ns()\n    let shown = p.stage.show(p.host, flags) != 0")
    patch("native.blood","fn start(", 'fn waited() -> u64 = "sm_waited"\n    fn start(')
    metal = stage/"pkg/ui/mac/metal_mac.m"
    text = metal.read_text()
    assert text.count("atomic_store(&m->offscreen_fresh, completed);") >= 1
    metal.write_text("static unsigned long long waited; unsigned long long sm_waited(void) { return waited; }\n"+
        text.replace("atomic_store(&m->offscreen_fresh, completed);", "waited = now_ns(m) - t_sub1; atomic_store(&m->offscreen_fresh, completed);", 1))
    mix = len(sys.argv)>1 and sys.argv[1] in ("mixed","kills")
    if mix:
        if sys.argv[1] == "kills":
            # Stop at a known boundary inside the real transition. The parent
            # checks all three journals against the same durable acknowledgements.
            patch("native.blood","fn start(", 'fn boundary(phase: u32) = "sm_boundary"\n    fn start(')
            with (stage/"app/native/app.m").open("a") as f:
                f.write(r"""
#include <unistd.h>
void sm_boundary(uint32_t phase) {
    static int armed;
    if (!phase) {
        const char *point = getenv("SMD_STOP_PHASE");
        armed = point ? atoi(point) : 0;
    } else if ((int)phase == armed) {
        if (write(STDOUT_FILENO,"boundary\n",9)!=9) abort();
        for (;;) pause();
    }
}
""")
            patch("tabs.blood","    p.selected = false","    p.selected = false\n    Mac.boundary(1)")
            patch("tabs.blood","        d.panes[k].host = d.panes[j].host","        d.panes[k].host = d.panes[j].host\n        Mac.boundary(2)")
            patch("journal_probe.blood","        if logs.len() != 1 { return 3 }",'''        for name in logs {
            let .Ok(item) = try store.recover(name) else { continue }
            defer item.close()?
            let body = source_string(item.doc.text(),0,item.doc.text().len())
            write_ack("${item.path} $body")
        }
        return 0
        if logs.len() != 1 { return 3 }''')
        patch("native.blood","fn start(", 'fn compose(host: u64) = "sm_compose"\n    fn start(')
        with (stage/"app/native/app.m").open("a") as f:
            f.write('''
extern NSView *blood_ui_editor_view(uint64_t);
void sm_compose(uint64_t host) {
    @autoreleasepool {
        id<NSTextInputClient> view = (id)blood_ui_editor_view(host);
        [view setMarkedText:@"日" selectedRange:NSMakeRange(1,0) replacementRange:NSMakeRange(NSNotFound,0)];
        [view insertText:@"日本" replacementRange:NSMakeRange(NSNotFound,0)];
    }
}
''')
        shutil.copy(app/"proof/mixed.in",stage/"app/mixed.blood")
        if sys.argv[1]=="kills":
            patch("mixed.blood","            d.move_tab(k,0,0)", "            Mac.boundary(0)\n            d.move_tab(k,0,0)")
        patch("editor_measure.blood", '    if mode == "documents"', '''    if mode.starts_with("mixed ") {
            mixed(id,mut papers,jobs,news,io,mode[6..mode.len()])
            return
        }
        if mode == "documents"''')
        patch("main.blood","    let guard = ",'''    let log_fault = std.sync.Shared.new_mutex(0u64)
    let save_fault = std.sync.Shared.new_mutex(0u64)
    defer std.sync.Shared.release_mutex(move log_fault)
    defer std.sync.Shared.release_mutex(move save_fault)
    let guard = ''')
        patch("main.blood","    if (try io.close())",'''    let attempts = std.sync.Shared.with_mutex(log_fault) { mut n => n }
    let saves = std.sync.Shared.with_mutex(save_fault) { mut n => n }
    std.sys.Stdio.eprintln("journal writes $attempts, file writes $saves")
    assert attempts > 6 && saves > 2
    if (try io.close())''')
        for method, fault, at in [("journal","log",5),("save_files","save",1)]:
            name = stage/"app/main.blood"
            name.write_text(name.read_text().replace("fork { try io."+method+"() }",
                "fork { provide { Interrupted("+fault+"_fault,"+str(at)+") } { try io."+method+"() } }"))
    faults = sys.argv[1:2]==["faults"]
    if faults:
        import paint_faults
        paint_faults.install(stage)
    soaking = sys.argv[1:2]==["soak"]
    if soaking:
        import soak
        soak.install(app,stage,patch)
    exe = stage/"probe"
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    if sys.argv[1:2] == ["prepare"]:
        shutil.copy(exe,root/"build/typing")
        sys.exit(0)
    if faults:
        paint_faults.run(exe)
        sys.exit(0)
    if soaking:
        shutil.copy(exe,root/"build/soak")
        sys.exit(0)
    if mix:
        subprocess.run([sys.executable,app/"proof"/("mixed.py" if sys.argv[1]=="mixed" else "transfer_kills.py"),exe,*sys.argv[2:]],check=True)
        sys.exit(0)
    if len(sys.argv)>1 and sys.argv[1] == "paint":
        import paint
        paint.typing(root,stage,exe)
        sys.exit(0)
    if len(sys.argv)>1 and sys.argv[1] == "many":
        subprocess.run([sys.executable,app/"proof/many.py",exe,"measure"],check=True)
        sys.exit(0)
    if len(sys.argv)>1 and sys.argv[1] == "calm":
        for name in ["live","first","second","complex"]:
            path = stage/name
            path.mkdir()
            shutil.copy(app/"proof"/f"{name}.md",path/"note.md")
            (path/"steps").write_text(f"open {path}/note.md\nmenu 51\nmeasure calm\n")
            print(name,os.getloadavg(),flush=True)
            subprocess.run([exe,"--headless-drive",path/"steps"],check=True,
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(path/"settings"),SIMPLEMD_BLOOD_EDIT_ONLY=str(path)))
        sys.exit(0)
    writing = sys.argv[1:2] == ["writing"]
    if len(sys.argv) > 1 and not writing:
        for seed in (list(map(int,sys.argv[2:])) or [17,51,227,1229]):
            path = stage/str(seed)
            path.mkdir()
            (path/"steps").write_text(f"menu 51\nmeasure random {seed} {int(sys.argv[1])}\n")
            print("seed",seed,"load",os.getloadavg(),flush=True)
            subprocess.run([exe,"--headless-drive",path/"steps"],check=True,
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(path/"settings"),SIMPLEMD_BLOOD_EDIT_ONLY=str(path)))
        sys.exit(0)
    for size in ([10_000,10_485_760] if writing else [5,50,4]):
        path = stage/str(size)
        path.mkdir()
        para = (b"needle " + b"The cabin stood at the far side of the lake. "*30)[:998]+b"\n\n"
        length = size if writing else size*1_000_000
        (path/"note.md").write_bytes((para * ((length+999)//1000))[:length])
        steps = ["open "+str(path/"note.md"),"menu 51","measure fresh","measure switch"]
        if size == 5:
            steps.append("measure idle")
        steps += ["measure age","measure edited","measure paste"]
        if writing:
            steps = steps[:3]
        if size == 4:
            (path/"note.md").write_bytes(b"needle in a line.\n\n"*50_000)
            steps = [steps[0], steps[1], "measure replace"]
        (path/"steps").write_text("\n".join(steps))
        print("size", (path/"note.md").stat().st_size, "bytes load",os.getloadavg(),flush=True)
        subprocess.run([exe,"--headless-drive",path/"steps"],check=True,
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(path/"settings"),SIMPLEMD_BLOOD_EDIT_ONLY=str(path)))
