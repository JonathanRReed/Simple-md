// Keep the alert's button order, key equivalents and response numbers.
// Only the layout changes. The caller still waits for a single answer.
@interface SmSheet : NSPanel
@end
@implementation SmSheet
- (void)choose:(NSButton *)button { [NSApp stopModalWithCode:button.tag]; }
- (BOOL)canBecomeKeyWindow { return YES; }
@end

static NSModalResponse showSheet(NSAlert *alert, NSWindow *parent, NSString *picture) {
    if (!parent || parent.attachedSheet) return keepKeys(^{ return [alert runModal]; });
    [alert layout];
    SmTabs *tabs=tabsFor(parent);
    NSView *accessory=alert.accessoryView;
    CGFloat w=MAX(456,NSWidth(accessory.frame));
    CGFloat y=64;
    NSView *body=[[NSView alloc] initWithFrame:NSZeroRect];
    for (NSUInteger i=0;i<alert.buttons.count;i++) {
        NSButton *original=alert.buttons[i];
        NSButton *button=[NSButton buttonWithTitle:original.title target:nil action:@selector(choose:)];
        button.tag=NSAlertFirstButtonReturn+i;
        button.keyEquivalent=original.keyEquivalent;
        button.keyEquivalentModifierMask=original.keyEquivalentModifierMask;
        button.bordered=YES;
        button.font=[NSFont systemFontOfSize:13 weight:i==0 ? NSFontWeightMedium : NSFontWeightRegular];
        [button sizeToFit];
        CGFloat width=MAX(80,NSWidth(button.frame)+12);
        CGFloat x=i==1 ? 24 : w+24-width;
        if (i>1) x=NSMinX(body.subviews[i==2 ? 0 : i-1].frame)-width-8;
        button.frame=NSMakeRect(x,18,width,30);
        [body addSubview:button];
    }
    if (accessory) {
        [accessory removeFromSuperview];
        accessory.translatesAutoresizingMaskIntoConstraints=YES;
        [accessory setFrameOrigin:NSMakePoint(24,y)];
        [body addSubview:accessory];
        y+=NSHeight(accessory.frame)+16;
    }
    for (NSString *message in @[alert.informativeText,alert.messageText]) {
        if (!message.length) continue;
        BOOL title=message==alert.messageText;
        NSTextField *label=[NSTextField wrappingLabelWithString:message];
        label.font=[NSFont systemFontOfSize:title ? 17 : 13 weight:title ? NSFontWeightSemibold : NSFontWeightRegular];
        label.textColor=tabs.ink ?: NSColor.labelColor;
        label.preferredMaxLayoutWidth=w;
        label.frame=NSMakeRect(24,y,w,ceil(label.intrinsicContentSize.height)+2);
        [body addSubview:label];
        y+=NSHeight(label.frame)+8;
    }
    SmSheet *sheet=[[SmSheet alloc] initWithContentRect:NSMakeRect(0,0,w+48,y+16)
        styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
    sheet.appearance=parent.appearance;
    sheet.backgroundColor=tabs.paper ?: NSColor.windowBackgroundColor;
    sheet.contentView=body;
    sheet.title=alert.messageText;
    sheet.releasedWhenClosed=NO;
    for (NSView *view in body.subviews) if ([view isKindOfClass:NSButton.class]) {
        NSButton *button=(NSButton *)view;
        button.target=sheet;
        if ([button.keyEquivalent isEqual:@"\r"]) sheet.defaultButtonCell=button.cell;
    }
    if ([accessory isKindOfClass:NSTextField.class]) sheet.initialFirstResponder=accessory;
    if (picture) {
        framePicture(sheet,picture,NO);
        return NSModalResponseCancel;
    }
    return keepKeys(^{
        [parent beginSheet:sheet completionHandler:nil];
        NSModalResponse result=[NSApp runModalForWindow:sheet];
        [parent endSheet:sheet];
        [sheet orderOut:nil];
        return result;
    });
}
