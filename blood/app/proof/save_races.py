"""Run with tools/proofs APP lossprobe.py. Pass PANEL_PROBE=1 only to the instrumented copy."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def install(stage):
    """Stub the panel in a private build. A foreign file appears as the free URL is returned."""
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
    if not os.getenv("BASELINE"):
        assert "name is taken" in log, log
    assert (root/'occupied.md').read_bytes() == b'other'
    assert (root/'duplicate.md').read_bytes() == b'twelvelettersoriginal'
    content = (root/'original.md').read_bytes()
    assert content == b'original', content


if __name__ == '__main__':
    assert os.environ['MAC_SLOT_HELD']
    with tempfile.TemporaryDirectory(dir=Path(sys.argv[1]).resolve().parent) as tmp:
        (panel_race if os.getenv('PANEL_PROBE') else duplicate)(Path(tmp))
