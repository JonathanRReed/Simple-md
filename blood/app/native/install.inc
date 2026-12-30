// The menu and terminal share destination, link checks and PATH detection.
static void installCommandDialog(void) {
    NSString *dest=nil,*line=nil;
    uint32_t status=linkCommand(NULL,0,&dest,&line);
    NSAlert *alert=[NSAlert new];
    alert.messageText=status ? @"Couldn't install simplemd-blood" : @"Installed simplemd-blood";
    if (status==2) alert.informativeText=@"Move SimpleMD Blood to Applications and try again.";
    else if (status==3) alert.informativeText=@"A different file already uses that name.";
    else if (status) alert.informativeText=@"Check that you can write to the command folder.";
    else alert.informativeText=line ? [NSString stringWithFormat:@"%@\n\n%@",dest,line] : dest;
    [alert addButtonWithTitle:@"OK"];
    if (line) [alert addButtonWithTitle:@"Copy PATH Line"];
    if (showSheet(alert,current(),nil)==NSAlertSecondButtonReturn && line) {
        NSPasteboard *board=NSPasteboard.generalPasteboard;
        [board clearContents];
        [board setString:line forType:NSPasteboardTypeString];
    }
}
