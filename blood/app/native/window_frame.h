// The document view remains the coordinate system for drawing, mouse events,
// text input and accessibility. Resize its one backing surface, never copy it.
static NSRect documentRect(NSRect bounds, CGFloat top, BOOL flipped) {
    if (top<=0) return bounds;
    return NSMakeRect(8, flipped?top:8, MAX(1,NSWidth(bounds)-16), MAX(1,NSHeight(bounds)-top-8));
}

static void layoutDocument(NSView *view, CGFloat top) {
    NSView *parent=view.superview;
    if (!parent) return;
    NSRect frame=documentRect(parent.bounds,top,parent.isFlipped);
    CGFloat radius=top>0?13:0;
    if (!NSEqualRects(view.frame,frame)) view.frame=frame;
    if (view.layer.cornerRadius!=radius || view.layer.masksToBounds!=(radius>0)) {
        view.layer.cornerRadius=radius;
        view.layer.masksToBounds=radius>0;
    }
}
