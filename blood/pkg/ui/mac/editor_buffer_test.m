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
    }
    return 0;
}
