"""Run the panel checks on real controls attached only to a detached NSView."""
from pathlib import Path
import os
import subprocess
import tempfile

assert os.environ["MAC_SLOT_HELD"]
proof = Path(__file__).resolve().parent
receivers = (proof/"menu_receivers.inc").read_text()
receiver = receivers[receivers.index("@interface TestWindow"):receivers.index("@interface TestDesktop")]
receiver = receiver.replace("@property NSSize contentMinSize;", """@property NSSize contentMinSize;
@property NSUInteger styleMask;
@property (readonly) NSSize minSize;""").replace("_frame=rect;", """_frame=rect;
    _frame.size.height+=32;
    _styleMask=mask;
    _zoom=[NSButton new];""").replace("- (void)center {}", """- (void)center {}
- (NSSize)minSize { return NSMakeSize(_contentMinSize.width,_contentMinSize.height+32); }""")
receiver = receiver.replace("NSHeight(frame));", "NSHeight(frame)-32);")
target = (proof.parent/"native/settings.inc").read_text()
target = target.replace("@interface SmSettingsWindow : NSWindow","@interface SmSettingsWindow : TestWindow")
target = target.replace("_window = [[SmSettingsWindow alloc]", "_window = (id)[[SmSettingsWindow alloc]")
test = (proof/"settings_panel.m").read_text().replace("[[NSWindow alloc]", "(id)[[TestWindow alloc]")
source = test.replace('#include "../native/settings.inc"', receiver+target)
assert "[[NSWindow alloc]" not in source and "@interface SmSettingsWindow : TestWindow" in source
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/"receiver"
    subprocess.run(["clang", "-x", "objective-c", "-fobjc-arc", "-framework", "Cocoa",
                    "-framework", "CoreText", "-", "-o", exe], input=source.encode(), check=True)
    subprocess.run([exe], timeout=12, check=True)
