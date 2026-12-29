"""Headless. Hold Git while changing the query and closing Open Quickly."""
import hashlib
import os
from pathlib import Path
import subprocess
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root=Path(__file__).resolve().parents[2]
app=root/"app"
cache=Path(os.getenv("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
subprocess.run([app/"alone","check","app"],check=True)
with candidate(mirror) as stage:
    def patch(name, before, after):
        path=stage/"app"/name
        s=path.read_text()
        assert s.count(before)==1
        path.write_text(s.replace(before,after))

    # The worker sees the real command, timeout, output cap and cancellation token.
    # No child process runs. The first read returns candidates for both queries.
    patch("native/index.inc","static NSData *indexOutput(",'''static dispatch_semaphore_t atGit,releaseGit;
static NSProgress *pending;
static int calls;
void sm_barrier(uint32_t step) {
    switch (step) {
        case 0:
            atGit=dispatch_semaphore_create(0);
            releaseGit=dispatch_semaphore_create(0);
            break;
        case 1:
            if (dispatch_semaphore_wait(atGit,dispatch_time(DISPATCH_TIME_NOW,5*NSEC_PER_SEC))) abort();
            if (pending.cancelled) abort();
            break;
        case 2:
            if (!pending.cancelled) abort();
            dispatch_semaphore_signal(releaseGit);
            dispatch_sync(folderQueue(),^{});
            break;
        case 3:
            dispatch_semaphore_signal(releaseGit);
            dispatch_sync(folderQueue(),^{});
            break;
    }
}
static NSData *indexOutput(''')
    patch("native/index.inc","    NSPipe *pipe=[NSPipe pipe];",r'''    if (![task.arguments containsObject:@"ls-files"] || limit!=8388608 || seconds!=10) abort();
    pending=scan;
    fprintf(stderr,"Git %d cap %lu seconds %.0f\n",++calls,(unsigned long)limit,seconds);
    dispatch_semaphore_signal(atGit);
    if (dispatch_semaphore_wait(releaseGit,dispatch_time(DISPATCH_TIME_NOW,8*NSEC_PER_SEC))) abort();
    if (calls==3) return nil;
    return [NSData dataWithBytes:"East.md\0West.md\0" length:16];
    NSPipe *pipe=[NSPipe pipe];''')
    patch("native.blood","    fn start(testing:",'    fn barrier(step:u32) = "sm_barrier"\n    fn start(testing:')
    patch("drive.blood",'        if what=="first-shot" {','''        if what=="pending-git" {
            let d=std.hot.box_take<Desk>(id)
            Mac.barrier(0)
            assert d.play(mut at,mut papers,"type","East",jobs)
            Mac.barrier(1)
            if rest=="close" {
                assert d.play(mut at,mut papers,"key","27 0",jobs)
                Mac.barrier(2)
            } else {
                assert d.play(mut at,mut papers,"menu","13",jobs)
                assert d.play(mut at,mut papers,"type","West",jobs)
                Mac.barrier(3)
            }
            std.hot.box_put<Desk>(id,move d)
            settle(id,mut papers,jobs,news,io)
            continue
        }
        if what=="first-shot" {''')
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    home=stage/"session-proof"
    repo=home/"Notes"
    (repo/".git").mkdir(parents=True)
    for name in ["Start","East","West"]:
        (repo/(name+".md")).write_text(name)
    steps=home/"steps"
    steps.write_text("\n".join([f"open {repo/'Start.md'}","menu 35","pending-git change","picker-query West",
        "choices West.md","key 27 0","menu 35","pending-git close","choices","source-bytes Start",
        "menu 35","pending-git change","choices West.md","picker-row West.md","click","source-bytes West"]))
    proc=subprocess.run([stage/"probe","--headless-drive",steps],cwd=stage,capture_output=True,text=True,timeout=30,
        env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_HOME=str(home/"settings")))
    print(proc.stderr)
    assert not proc.returncode and proc.stderr.count("cap 8388608 seconds 10")==3
    print("Latest query during Git, cancellation on Escape and fallback on failure passed")
