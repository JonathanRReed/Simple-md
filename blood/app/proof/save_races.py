"""Use tools/proofs APP save_races.py. In mac-slot, run this file with build,
then PANEL_PROBE=1 tools/proofs "$PWD/build/panel-race" save_races.py.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def install(stage):
    """Stub the panel in a private build. A foreign file appears as the free URL is returned."""
    disk = stage/"pkg/store/native/files.c"
    code = disk.read_text()
    end = code.index("    return rc;",code.index("int smd_metadata("))
    disk.write_text(code[:end]+"    if (rc >= 0 && getenv(\"WARN_TAGS\")) return rc | ATTR_LIST;\n"+code[end:])
    source = stage / 'app/native/app.m'
    code = source.read_text()
    start = code.index('static uint64_t savePanel(')
    end = code.index('uint64_t sm_save_panel(', start)
    fixture = r'''
@interface ProbePanel : NSObject
@property NSURL *directoryURL;
@property NSString *nameFieldStringValue;
@property NSArray *allowedContentTypes;
@end
@implementation ProbePanel
+ (instancetype)savePanel { return [ProbePanel new]; }
- (NSInteger)runModal {
    if (!panelPath || [NSFileManager.defaultManager fileExistsAtPath:panelPath]) abort();
    return NSModalResponseOK;
}
- (NSURL *)URL {
    NSURL *value = [NSURL fileURLWithPath:panelPath];
    if (![[@"foreign" dataUsingEncoding:NSUTF8StringEncoding] writeToURL:value
                options:NSDataWritingWithoutOverwriting error:NULL]) abort();
    fprintf(stderr,"claimed after OK\n");
    return value;
}
@end
#define NSSavePanel ProbePanel
#define testBoard nil
'''
    source.write_text(code[:start]+fixture+code[start:end]+'\n#undef testBoard\n#undef NSSavePanel\n'+code[end:])


def drive(root, commands):
    path = root/'original.md'
    path.write_bytes(b'original')
    steps = root/'steps'
    steps.write_text(commands.replace('@', str(root)))
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/'settings'), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    result = subprocess.run([sys.argv[1], '--window-drive', steps], env=env, timeout=12,
                            text=True, capture_output=True)
    print(result.stderr, flush=True)
    assert result.returncode == 0, result.stderr[-600:]
    return result.stderr


def panel_race(root):
    log = drive(root, '''open @/original.md
menu 51
commit mine
panel @/new.md
menu 53
state
''')
    assert 'claimed after OK' in log
    content = (root/'new.md').read_bytes()
    assert content == b'foreign', content


def metadata(root):
    os.environ["WARN_TAGS"]="1"
    log=drive(root,"open @/original.md\nmenu 51\ncommit new\ncmd s\nstate\ncmd q\nquit?\n")
    assert "tags or file details could not be copied" in log,log
    assert (root/"original.md").read_bytes()==b"neworiginal"


def duplicate(root):
    (root/'occupied.md').write_text('other')
    log = drive(root, '''open @/original.md
menu 51
commit twelveletters
panel @/occupied.md
menu 53
state
panel @/duplicate.md
menu 74
pause
pause
pause
pause
pause
pause
pause
pause
state
''')
    assert "name is taken" in log, log
    assert (root/'occupied.md').read_bytes() == b'other'
    assert (root/'duplicate.md').read_bytes() == b'twelvelettersoriginal'
    content = (root/'original.md').read_bytes()
    assert content == b'original', content


if __name__ == '__main__':
    assert os.environ['MAC_SLOT_HELD']
    if sys.argv[1]=="build":
        import hashlib
        from instrument import candidate
        app = Path(__file__).resolve().parents[1]
        cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
        subprocess.run([app/"alone","check","app"],check=True)
        with candidate(cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]) as stage:
            install(stage)
            subprocess.run([app.parent/"bloodw","build","app.main","--release","-o",app.parent/"build/panel-race"],
                           cwd=stage,check=True)
        sys.exit(0)
    with tempfile.TemporaryDirectory(dir=Path(sys.argv[1]).resolve().parent) as tmp:
        if os.getenv('PANEL_PROBE'):
            panel_race(Path(tmp))
            other = Path(tmp)/"metadata"
            other.mkdir()
            metadata(other)
        else:
            duplicate(Path(tmp))
