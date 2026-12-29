"""Search a temporary Git index, untracked paths and nested ignores through the driver."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    repo=root/"UniqueParentName"/"notes"
    nested=repo/"chapters"
    nested.mkdir(parents=True)
    env=dict(os.environ,HOME=str(root),GIT_CONFIG_GLOBAL="/dev/null",GIT_CONFIG_NOSYSTEM="1",
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_DRAW="cpu")
    def git(*args):
        subprocess.run(["git",*args],cwd=repo,env=env,capture_output=True,check=True)
    git("init","--quiet","--template=")
    note=nested/"Home.md"
    note.write_text("Open")
    (repo/"River 2.md").write_text("Tracked")
    git("add","River 2.md","chapters/Home.md")
    (repo/".gitignore").write_text("River*.md\n")
    (nested/".gitignore").write_text("*.mdx\n!River 3.mdx\n")
    for file in [repo/"River 1.md",nested/"River 3.mdx",nested/"River 4.mdx",repo/"River 5.MARKDOWN",
                 nested/"River 6.mdown",nested/"River 7.mkd",repo/"River 8.txt"]:
        file.write_text("Note")
    (repo/"River 9.mkd").symlink_to(note)
    steps=root/"steps"
    steps.write_text(f"""open {note}
menu 35
type River
choices River 3.mdx|River 6.mdown|River 7.mkd|River 2.md|River 5.MARKDOWN
key 63233 0
key 63233 0
key 63233 0
key 13 0
source-bytes Tracked
menu 35
type UniqueParentName
choices
key 27 0
menu 35
type chapters/River
choices River 3.mdx|River 6.mdown|River 7.mkd
key 27 0
menu 35
type Home
choices Home.md
key 13 0
source-bytes Open
""")
    result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=12)
    assert result.returncode==0,result.stderr[-500:]
    print("Tracked paths, untracked files, nested exclusions, extension filters and relative matches passed")
    if sys.platform == "win32":
        # The Windows walker reads the index itself and starts no git process.
        index = repo/".git/index"
        for extra in (0,1):
            with index.open("r+b") as data:
                data.truncate((8<<20)+extra)
            choices = "River 3.mdx|River 6.mdown|River 7.mkd|"
            if not extra: choices += "River 2.md|"
            steps.write_text(f"open {note}\nmenu 35\nkey 27 0\nmenu 35\ntype River\nchoices {choices}River 5.MARKDOWN")
            # The earlier search opened River 2. Keep that recent out of both searches.
            fresh = dict(env, SIMPLEMD_BLOOD_HOME=str(root/f"limit-{extra}"))
            result=subprocess.run([sys.argv[1],"--headless-drive",steps],env=fresh,capture_output=True,text=True,timeout=10)
            assert result.returncode==0,result.stderr[-500:]
        print("Index search after cancellation at 8 MiB and one byte over passed")
        sys.exit(0)
    harness=root/"limit.m"
    harness.write_text(r'''
#import <Foundation/Foundation.h>
#include <fcntl.h>
#include <unistd.h>
#include "index.inc"
static NSTask *command(NSString *path,NSString *arg) {
    NSTask *t=[NSTask new];
    t.executableURL=[NSURL fileURLWithPath:path];
    t.arguments=@[arg];
    return t;
}
int main(void) {
    @autoreleasepool {
        assert(indexOutput(command(@"/bin/cat",@"full"),8u<<20,10,nil).length==(8u<<20));
        assert(indexOutput(command(@"/bin/cat",@"over"),8u<<20,10,nil)==nil);
        double start=NSProcessInfo.processInfo.systemUptime;
        NSTask *slow=command(@"/bin/sleep",@"20");
        assert(indexOutput(slow,8u<<20,10,nil)==nil);
        [slow waitUntilExit];
        double elapsed=NSProcessInfo.processInfo.systemUptime-start;
        assert(elapsed>=9.9 && elapsed<12);
        NSTask *cancelled=command(@"/bin/sleep",@"20");
        NSProgress *scan=[NSProgress discreteProgressWithTotalUnitCount:1];
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,100*NSEC_PER_MSEC),dispatch_get_global_queue(0,0),^{ [scan cancel]; });
        assert(indexOutput(cancelled,8u<<20,10,scan)==nil);
        [cancelled waitUntilExit];
        assert(cancelled.terminationReason==NSTaskTerminationReasonUncaughtSignal);
        assert(NSProcessInfo.processInfo.systemUptime-start-elapsed<2);
    }
}
''')
    for extra,name in enumerate(["full","over"]):
        with (root/name).open("wb") as file: file.truncate((8<<20)+extra)
    if sys.platform == "linux":
        flags=subprocess.check_output(["pkg-config","--cflags","--libs","glib-2.0"],text=True).split()
        subprocess.run(["clang",Path(__file__).resolve().parents[2]/"linux/index-test.c",*flags,"-o",root/"limit"],check=True)
    else:
        subprocess.run(["clang","-fobjc-arc","-framework","Foundation","-I",Path(__file__).resolve().parents[1]/"native",
                        harness,"-o",root/"limit"],check=True)
    subprocess.run([root/"limit"],cwd=root,timeout=14,check=True)
    print("8 MiB and 10 second process limits passed")
