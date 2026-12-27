// Parse only our own escaped article. No HTML importer, URLs or web view.
@interface SmRich : NSObject <NSXMLParserDelegate>
@property NSMutableString *body, *colors;
@property NSMutableDictionary<NSString *,NSNumber *> *palette;
@property NSInteger number;
@end

@implementation SmRich
- (void)parser:(NSXMLParser *)parser foundCharacters:(NSString *)text {
    NSUInteger start=0;
    for (NSUInteger i=0; i<text.length; ++i) {
        unichar c = [text characterAtIndex:i];
        if (c>=32 && c<127 && c!='{' && c!='}' && c!='\\') continue;
        if (i>start) [_body appendString:[text substringWithRange:NSMakeRange(start,i-start)]];
        start=i+1;
        if (c=='\n') [_body appendString:@"\\line "];
        else if (c=='\t') [_body appendString:@"\\tab "];
        else if (c>=127) [_body appendFormat:@"\\u%d?", (int16_t)c];
        else if (c>=32) [_body appendFormat:@"%s%c", c=='{' || c=='}' || c=='\\' ? "\\" : "", c];
    }
    if (start<text.length) [_body appendString:[text substringFromIndex:start]];
}
- (void)parser:(NSXMLParser *)parser didStartElement:(NSString *)tag namespaceURI:(NSString *)uri
 qualifiedName:(NSString *)q attributes:(NSDictionary *)a {
    [_body appendString:@"{"];
    NSString *style = @{@"h1":@"\\b\\fs46\\sa240 ",@"h2":@"\\b\\fs34 ",@"h3":@"\\b\\fs30 ",
        @"h4":@"\\b ",@"h5":@"\\b ",@"h6":@"\\b ",@"strong":@"\\b ",@"th":@"\\b ",
        @"em":@"\\i ",@"s":@"\\strike ",@"small":@"\\fs20 ",@"code":@"\\f1\\fs22 ",
        @"kbd":@"\\f1\\b ",@"p":@"\\sa150 ",@"pre":@"\\sb100\\sa140 ",@"blockquote":@"\\li360\\sa120 ",@"aside":@"\\li360\\brdrl\\brdrs\\brdrw20 ",@"br":@"\\line "}[tag];
    if (style) [_body appendString:style];
    if ([tag isEqual:@"ol"]) _number = MAX(1,[a[@"start"] integerValue]);
    if ([tag isEqual:@"ul"]) _number = 0;
    if ([tag isEqual:@"li"]) {
        if (_number) [_body appendFormat:@"%ld. ",(long)_number++];
        else [_body appendString:@"\\bullet\\~ "];
    }
    if ([tag isEqual:@"a"]) {
        [_body appendString:@"\\field{\\*\\fldinst HYPERLINK \""];
        [self parser:parser foundCharacters:[a[@"href"] stringByReplacingOccurrencesOfString:@"\"" withString:@"%22"]];
        [_body appendString:@"\"}{\\fldrslt\\ul "];
    }
    NSString *color = a[@"style"];
    if ([color hasPrefix:@"color:rgb("]) {
        if (!_palette[color]) {
            int r,g,b;
            if (sscanf(color.UTF8String,"color:rgb(%d,%d,%d)",&r,&g,&b)==3) {
                [_colors appendFormat:@"\\red%d\\green%d\\blue%d;",r,g,b];
                _palette[color]=@(_palette.count+1);
            }
        }
        if (_palette[color]) [_body appendFormat:@"\\cf%@ ",_palette[color]];
    }
    NSString *src=a[@"src"];
    if ([tag isEqual:@"img"] && [src hasPrefix:@"data:image/png;base64,"]) {
        NSData *png=[[NSData alloc] initWithBase64EncodedString:[src substringFromIndex:22] options:0];
        if (png.length) {
            [_body appendString:@"\\pict\\pngblip "];
            const uint8_t *bytes=png.bytes;
            NSMutableData *hex=[NSMutableData dataWithLength:2*png.length];
            char *p=hex.mutableBytes;
            for (NSUInteger i=0;i<png.length;i++) {
                *p++="0123456789abcdef"[bytes[i]>>4];
                *p++="0123456789abcdef"[bytes[i]&15];
            }
            [_body appendString:[[NSString alloc] initWithData:hex encoding:NSASCIIStringEncoding]];
        } else [self parser:parser foundCharacters:a[@"alt"]];
    }
}
- (void)parser:(NSXMLParser *)parser didEndElement:(NSString *)tag namespaceURI:(NSString *)uri qualifiedName:(NSString *)q {
    if ([tag isEqual:@"a"]) [_body appendString:@"}"];
    if ([tag isEqual:@"td"] || [tag isEqual:@"th"]) [_body appendString:@"\\tab "];
    if ([@[@"p",@"li",@"tr",@"pre",@"h1",@"h2",@"h3",@"h4",@"h5",@"h6"] containsObject:tag]) [_body appendString:@"\\par "];
    [_body appendString:@"}"];
}
@end

static NSData *sm_rtf(NSData *article) {
    NSXMLParser *parser=[[NSXMLParser alloc] initWithData:article];
    SmRich *rich=[SmRich new];
    rich.body=[NSMutableString string];
    rich.colors=[NSMutableString string];
    rich.palette=[NSMutableDictionary dictionary];
    parser.delegate=rich;
    parser.shouldResolveExternalEntities=NO;
    if (![parser parse]) return nil;
    NSString *rtf=[NSString stringWithFormat:@"{\\rtf1\\ansi\\uc1{\\fonttbl{\\f0 Georgia;}{\\f1 Menlo;}}{\\colortbl ;%@}\\f0\\fs28\\sa80 %@}",rich.colors,rich.body];
    return [rtf dataUsingEncoding:NSASCIIStringEncoding];
}

uint32_t sm_rich(const uint8_t *s,size_t n,const uint8_t *a,size_t m,uint32_t testing) {
    @autoreleasepool {
        NSPasteboard *board=testing ? testBoard : NSPasteboard.generalPasteboard;
        if (!board) return 0;
        NSPasteboardItem *item=[NSPasteboardItem new];
        NSData *article=[NSData dataWithBytes:a length:m];
        NSData *rtf=sm_rtf(article);
        [item setString:text_of(s,n) forType:NSPasteboardTypeString];
        [item setString:[@"<meta charset=\"utf-8\">" stringByAppendingString:text_of(a,m)] forType:NSPasteboardTypeHTML];
        if (rtf) [item setData:rtf forType:NSPasteboardTypeRTF];
        [board clearContents];
        return [board writeObjects:@[item]];
    }
}

uint32_t sm_copy_chart(const uint8_t *svg,size_t n,const uint8_t *rgba,size_t len,
                       uint32_t w,uint32_t h,uint32_t testing) {
    @autoreleasepool {
        NSPasteboard *board=testing ? testBoard : NSPasteboard.generalPasteboard;
        if (!board) return 0;
        NSPasteboardItem *item=[NSPasteboardItem new];
        if (n) {
            if (![item setData:[NSData dataWithBytes:svg length:n] forType:@"public.svg-image"] ||
                ![item setString:text_of(svg,n) forType:NSPasteboardTypeString]) return 0;
        } else {
            if (!w || !h || w>4096 || h>4096 || len!=(size_t)w*h*4) return 0;
            unsigned char *planes[5]={(unsigned char *)rgba};
            NSBitmapImageRep *rep=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:planes
                pixelsWide:w pixelsHigh:h bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES
                isPlanar:NO colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:w*4 bitsPerPixel:32];
            NSData *png=[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
            if (!png || ![item setData:png forType:NSPasteboardTypePNG]) return 0;
        }
        [board clearContents];
        return [board writeObjects:@[item]];
    }
}
