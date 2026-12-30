"""Observe what the app posts to AppKit on a detached accessibility element."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import time
from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root=Path.cwd()
project=Path(os.getenv("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))
mirror=project/"cache/alone"/hashlib.sha1(str(root/"app").encode()).hexdigest()[:12]

def run(before,after,commands):
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp).resolve()/"session-proof"
        home.mkdir()
        note=home/"Note.md"
        note.write_text(before)
        profile=home/"profile"
        profile.mkdir()
        (profile/"config").write_text("autosave = false\n")
        steps=home/"steps"
        marker=home/"ready.png"
        steps.write_text(f"open {note}\nreader-idle\n"+commands.replace("WAIT",
            f"shot {marker}\nwait-for-writer\nreader-idle\nreader-idle")+"\nreader-idle\n")
        env=dict(os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(profile),
                 SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu")
        with subprocess.Popen([stage/"spoken","--headless-drive",steps],env=env,
                              stderr=subprocess.PIPE,text=True) as child:
            end=time.monotonic()+10
            while not marker.exists():
                if time.monotonic()>=end:
                    child.kill()
                    raise AssertionError("timed out waiting for the writer")
                assert child.poll() is None, child.stderr.read()[-600:]
                time.sleep(.01)
            note.write_text(after)
            (home/".writer-done").touch()
            log=child.communicate(timeout=12)[1]
            assert child.returncode==0,log[-800:]
        events=[line for line in log.splitlines() if line.startswith("AppKit ")]
        print(events,flush=True)
        return events

subprocess.run([root/"app/alone","check","app"],check=True)
with candidate(mirror) as stage:
    desk=stage/"app/desk.blood"
    gate="visible && !d.office.headless && !d.office.testing"
    assert desk.read_text().count(gate)==1
    desk.write_text(desk.read_text().replace(gate,"visible"))
    bridge=stage/"app/native/app_menus.inc"
    source=bridge.read_text()
    start=source.index("void sm_announce(")
    a=source.index("        NSWindow *window=",start)
    b=source.index("NSAccessibilityPostNotificationWithUserInfo(",a)
    bridge.write_text(source[:start]+r'''
static void observePost(id target, NSString *name, NSDictionary *info) {
    NSAccessibilityPostNotificationWithUserInfo(target,name,info);
    if (![name isEqual:NSAccessibilityAnnouncementRequestedNotification]) abort();
    NSInteger priority=[info[NSAccessibilityPriorityKey] integerValue];
    fprintf(stderr,"AppKit %s %s\n",priority==NSAccessibilityPriorityHigh ? "urgent" :
        priority==NSAccessibilityPriorityLow ? "polite" : "unexpected",
        [info[NSAccessibilityAnnouncementKey] UTF8String]);
}
'''+source[start:a]+'''        (void)host; id window=[NSAccessibilityElement new];
        observePost'''+source[b+len("NSAccessibilityPostNotificationWithUserInfo"):])
    subprocess.run([root/"bloodw","build","app.main","--release","-o","spoken"],cwd=stage,check=True)
    marks=run("Alpha beta gamma.\n","Alpha gamma.\n","menu 94\nmenu 94\nWAIT\nkey 9 0")
    replaced=run("# Harbor\n\nNorth coast.","# Harbor\n\nNorth pier.","WAIT\nkey 9 0")
    conflict=run("base","incoming","menu 51\nwriting-select 0 4\ntype local\nWAIT")
    taken=run("# Plan\n\nfirst line\n\nlast line\n","# Plan\n\nfirst line\n\nlast line\n",
              "menu 51\nwriting-select 8 8\ntype My own words.\nmenu 52\nreader-idle\nedited 0\nWAIT")
    assert marks.count("AppKit polite Press Esc to exit Zen")==1
    assert marks.count("AppKit polite Deleted: beta")==1
    assert replaced.count("AppKit polite Deleted: coast")==1
    assert conflict.count("AppKit urgent Draft: local    Disk: incoming    File > Compare Versions")==1
    assert taken.count("AppKit urgent Another program removed words you typed.")==1
