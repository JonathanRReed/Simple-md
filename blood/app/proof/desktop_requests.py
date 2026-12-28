"""Exercise the Mac handoff against private receivers. Run in mac-slot after app/build-app."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import tempfile
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root=Path(__file__).resolve().parents[2]
cache=Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(root/"app").encode()).hexdigest()[:12]


def build(stage):
    # Substitute only the final Objective-C receivers. No workspace, window
    # or definition service is available to the two functions in this copy.
    native=stage/"app/native/app.m"
    data=native.read_bytes()
    start=data.index(b"void sm_reveal(")
    end=data.index(b"static dispatch_source_t source_of(",start)
    body=data[start:end]
    assert body.count(b"NSWorkspace.sharedWorkspace")==1
    assert body.count(b"blood_ui_editor_view(host)")==1
    # This copy has its own receiver, so it goes past the guard that keeps Finder closed in tests.
    guard=b"        if (privateFind) {"
    assert body.count(guard)==1
    body=body.replace(guard,b"        if (0) {")
    body=body.replace(b"NSWorkspace.sharedWorkspace",b"[RecordedWorkspace new]")
    body=body.replace(b"blood_ui_editor_view(host)",b"((void)host, [[RecordedView alloc] initWithFrame:NSMakeRect(0,0,500,600)])")
    fake=rb"""
@interface RecordedWorkspace : NSObject
@end
@implementation RecordedWorkspace
- (void)activateFileViewerSelectingURLs:(NSArray<NSURL *> *)urls {
    if (urls.count==1 && urls.firstObject.isFileURL && !getenv("OMIT_REVEAL"))
        fprintf(stderr,"reveal request %s\n",urls.firstObject.path.UTF8String);
}
@end
@interface RecordedView : NSView
@end
@implementation RecordedView
- (void)showDefinitionForAttributedString:(NSAttributedString *)s atPoint:(NSPoint)point {
    if (!getenv("OMIT_LOOKUP"))
        fprintf(stderr,"definition request %s\n",s.string.UTF8String);
}
@end
"""
    native.write_bytes(data[:start]+fake+body+data[end:])
    context=stage/"app/context.blood"
    data=context.read_bytes()
    for label in (b"lookup $word",b"reveal $path"):
        branch=b'if o.testing || o.headless { o.copied="'+label+b'" }'
        assert data.count(branch)==1
        data=data.replace(branch,b"if false {}")
    context.write_bytes(data)
    exe=stage/"desktop-test"
    subprocess.run([root/"bloodw","build","app.main","--release","-o",exe],cwd=stage,check=True)
    return exe


with candidate(mirror) as stage, tempfile.TemporaryDirectory() as tmp:
    exe=build(stage)
    base=Path(tmp).resolve()
    image=base/"Moon & tide.png"
    shutil.copy(root/"spikes/page/moon.png",image)
    note=base/"Pier.md"
    raw="North coast\n\n![Tide](Moon%20%26%20tide.png)"
    note.write_text(raw)
    steps=base/"steps"
    steps.write_text("\n".join([f"open {note}","reader-idle","inside-image",f"image-menu {image}","menu 201",
        "read-select 0 5","context-service 19","menu 51","writing-select 6 11","context-service 19"]))
    expected=[f"reveal request {image}","definition request North","definition request coast"]
    for omit in ("","OMIT_REVEAL","OMIT_LOOKUP"):
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/("home"+omit)),SIMPLEMD_BLOOD_EDIT_ONLY=str(base),
                 SIMPLEMD_BLOOD_DRAW="cpu")
        if omit: env[omit]="1"
        run=subprocess.run([exe,"--headless-drive",steps],env=env,timeout=12,text=True,capture_output=True)
        assert not run.returncode,run.stderr[-400:]
        actual=[line for line in run.stderr.splitlines() if " request " in line]
        assert actual==(expected[1:] if omit=="OMIT_REVEAL" else expected[:1] if omit else expected),actual
        assert note.read_text()==raw
    print("File URL, Read and Source definition requests and both omissions passed")
