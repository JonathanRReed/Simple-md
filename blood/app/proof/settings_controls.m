// No NSWindow. Exercise the action target and draw actual section buttons into memory.
#define main panelProof
#include "settings_panel.m"
#undef main

static NSBitmapImageRep *render(SmSections *sections, BOOL outline) {
    sections.highContrast=outline;
    NSBitmapImageRep *image=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
        pixelsWide:800 pixelsHigh:56 bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES
        isPlanar:NO colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    image.size=sections.bounds.size;
    [sections.appearance performAsCurrentDrawingAppearance:^{
        [NSGraphicsContext saveGraphicsState];
        NSGraphicsContext.currentContext=[NSGraphicsContext graphicsContextWithBitmapImageRep:image];
        [NSColor.windowBackgroundColor setFill];
        NSRectFill(sections.bounds);
        [sections displayRectIgnoringOpacity:sections.bounds inContext:NSGraphicsContext.currentContext];
        [NSGraphicsContext restoreGraphicsState];
    }];
    return image;
}

int main(void) {
    @autoreleasepool {
        [NSApplication.sharedApplication setActivationPolicy:NSApplicationActivationPolicyProhibited];
        // alloc alone avoids the window constructor. These actions need only their senders.
        SmPreferences *receiver=[SmPreferences alloc];
        for (NSNumber *index in @[@4,@10,@11,@12]) {
            NSControl *control=index.intValue==10 ? (id)[NSPopUpButton new] : [NSStepper new];
            control.tag=index.intValue;
            control.target=receiver;
            control.action=@selector(change:);
            int before=eventCount;
            control.enabled=NO;
            [control sendAction:control.action to:control.target];
            assert(eventCount==before);
            control.enabled=YES;
            [control sendAction:control.action to:control.target];
            assert(eventCount==before+1 && events[before].tag==index.intValue);
        }
        SmSections *sections=[[SmSections alloc] initWithFrame:NSMakeRect(0,0,400,28)];
        sections.segmentCount=4;
        for (int i=0;i<4;i++) [sections setLabel:@[@"General",@"Appearance",@"Text",@"Editing"][i] forSegment:i];
        for (NSString *name in @[NSAppearanceNameAqua,NSAppearanceNameDarkAqua]) {
            sections.appearance=[NSAppearance appearanceNamed:name];
            for (int i=0;i<4;i++) {
                sections.selectedSegment=i;
                NSBitmapImageRep *plain=render(sections,NO), *outlined=render(sections,YES);
                int changed=0;
                for (int y=0;y<56;y++) for (int x=0;x<800;x++) {
                    NSUInteger a[4],b[4];
                    [plain getPixel:a atX:x y:y];
                    [outlined getPixel:b atX:x y:y];
                    if (abs((int)a[0]-(int)b[0])<80) continue;
                    assert(x/200==i && (y<12 || y>=44 || x%200<12 || x%200>=188));
                    changed++;
                }
                assert(changed>160);
            }
        }
        puts("Disabled targets ignore actions and each selected section has a light and dark outline.");
    }
}
