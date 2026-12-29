#import <Foundation/Foundation.h>
#include "editor_buffer.inc"

int main(void) {
    @autoreleasepool {
        UiEditorBuffer *buffer = [[UiEditorBuffer alloc] initWithCapacity:0];
        NSMutableString *model = [NSMutableString string];
        NSArray *values = @[@"a",@"", @"猫", @"🐈", @"\r\n", @"e\u0301", @"🍏🥝"];
        uint32_t seed = 72;
        for (NSUInteger i=0; i<100000; i++) @autoreleasepool {
            seed = seed*1664525u+1013904223u;
            NSUInteger pos = seed % (model.length+1);
            if (pos < model.length) pos = [model rangeOfComposedCharacterSequenceAtIndex:pos].location;
            NSUInteger len = pos < model.length && i%2 ? [model rangeOfComposedCharacterSequenceAtIndex:pos].length : 0;
            NSRange r = NSMakeRange(pos,len);
            NSString *s = i%2033 ? values[seed%values.count] : [@"a" stringByPaddingToLength:9357 withString:@"b" startingAtIndex:0];
            [model replaceCharactersInRange:r withString:s];
            [buffer replaceCharactersInRange:r withString:s];
            if (model.length != buffer.length || ![[buffer copy] isEqualToString:model]) return 1;
            if (![[buffer substringWithRange:NSMakeRange(pos,s.length)] isEqual:s]) return 2;
            if (model.length>10000) {
                [model deleteCharactersInRange:NSMakeRange(0,model.length)];
                [buffer deleteCharactersInRange:NSMakeRange(0,buffer.length)];
            }
        }
        // Direct UTF-8 init: empty, ASCII, multi-byte, surrogate pairs, invalid sequences, and editing at 0.
        for (NSString *sample in @[@"", @"The cabin stands beside the lake.\n", @"café 猫 🐈 👩🏽‍💻 e\u0301 🍏🥝"]) {
            NSData *utf8 = [sample dataUsingEncoding:NSUTF8StringEncoding];
            UiEditorBuffer *direct = [[UiEditorBuffer alloc] initWithUTF8Bytes:utf8.bytes length:utf8.length];
            if (!direct || direct.length != sample.length || ![[direct copy] isEqualToString:sample]) return 3;
            [direct replaceCharactersInRange:NSMakeRange(0, 0) withString:@"a"];
            if (![[direct copy] isEqualToString:[@"a" stringByAppendingString:sample]]) return 4;
        }
        const uint8_t bad1[] = {0xFF};
        const uint8_t bad2[] = {0xC0, 0xAF};
        const uint8_t bad3[] = {0xED, 0xA0, 0x80};
        const uint8_t bad4[] = {0xF4, 0x90, 0x80, 0x80};
        const uint8_t bad5[] = {0xE2, 0x82};
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad1 length:sizeof(bad1)]) return 5;
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad2 length:sizeof(bad2)]) return 6;
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad3 length:sizeof(bad3)]) return 7;
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad4 length:sizeof(bad4)]) return 8;
        if ([[UiEditorBuffer alloc] initWithUTF8Bytes:bad5 length:sizeof(bad5)]) return 9;
    }
    return 0;
}
