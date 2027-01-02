"""Mac only, no window: Save As starts in the given folder with the given name and allows md, markdown and mdx. SAVE-239.

Compiles the app's own savePanel function against a panel that only records what it is told.
"""
from pathlib import Path
import subprocess
import tempfile

app = Path(__file__).resolve().parents[1] / "native/app.m"
code = app.read_text(encoding="utf-8")
start = code.index("static uint64_t savePanel(")
body = code[start:code.index("uint64_t sm_save_panel(", start)]
HOST = r'''
#import <AppKit/AppKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
static NSString *panelPath;
static BOOL panelApproved, replacementConfirmed;
static BOOL testBoard;
static NSModalResponse keepKeys(NSModalResponse (^dialog)(void)) { return dialog(); }
static NSString *text_of(const uint8_t *p, size_t n) { return [[NSString alloc] initWithBytes:p length:n encoding:NSUTF8StringEncoding]; }
@interface ProbePanel : NSObject
@property NSURL *directoryURL;
@property NSString *nameFieldStringValue;
@property NSArray<UTType *> *allowedContentTypes;
@end
static ProbePanel *last;
@implementation ProbePanel
+ (instancetype)savePanel { return last = [ProbePanel new]; }
- (NSInteger)runModal { return NSModalResponseOK; }
- (NSURL *)URL { return [self.directoryURL URLByAppendingPathComponent:self.nameFieldStringValue]; }
@end
#define NSSavePanel ProbePanel
''' + body + r'''
static NSString *ask(const char *folder, NSString *name) {
    uint8_t out[1024];
    uint64_t n = savePanel((const uint8_t *)folder,strlen(folder),name,out,sizeof out);
    return text_of(out,n%1024);
}
int main(void) { @autoreleasepool {
    for (NSString *name in @[@"Walk.md",@"Walk.MARKDOWN",@"Walk.mdx",@"Untitled.md"]) {
        if (![ask("/usr/share",name) isEqual:[@"/usr/share" stringByAppendingPathComponent:name]]) return 1;
        if (![last.directoryURL.path isEqual:@"/usr/share"] || ![last.nameFieldStringValue isEqual:name]) return 2;
        for (NSString *ext in @[@"md",@"markdown",@"mdx"])
            if (![last.allowedContentTypes containsObject:[UTType typeWithFilenameExtension:ext]]) return 3;
        for (UTType *type in last.allowedContentTypes)
            if ([[UTType typeWithFilenameExtension:@"png"] conformsToType:type] || [[UTType typeWithFilenameExtension:@"txt"] conformsToType:type]) return 4;
    }
    // A text file keeps its own ending.
    if (![ask("/usr/share",@"Walk.txt") isEqual:@"/usr/share/Walk.txt"] || last.allowedContentTypes) return 5;
    return 0;
} }
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "host.m"
    source.write_text(HOST, encoding="utf-8")
    subprocess.run(["xcrun", "clang", "-std=c23", "-fobjc-arc", "-framework", "Cocoa", "-framework", "UniformTypeIdentifiers",
                    source, "-o", Path(tmp) / "host"], check=True)
    done = subprocess.run([Path(tmp) / "host"])
    assert done.returncode == 0, done.returncode
print("Save As: folder, name and Markdown endings passed.")
