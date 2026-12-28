"""Check the native buffer metadata and row order without a screen or an app."""
import os
from pathlib import Path
import subprocess

assert os.environ["MAC_SLOT_HELD"]
src=Path("pkg/ui/mac/paint.inc").read_text()
start=src.index("static IOSurfaceRef ")
end=src.index("static PageBuffer *acquire_buffer",start)
read=src[src.index("static void read_page"):src.index("static void close_paint")]
test=r'''
#import <Foundation/Foundation.h>
#import <CoreGraphics/CoreGraphics.h>
#import <IOSurface/IOSurface.h>
#include <assert.h>
static int pw=32,ph=5;
static uint8_t data[5*128],*pixels=data;
static int offscreen_start;
static struct {int w;} offscreen={32};
''' + src[start:end] + read + r'''
int main(void) {
    @autoreleasepool {
        IOSurfaceRef surface=new_surface(128);
        assert(surface);
        CFTypeRef info=IOSurfaceCopyValue(surface,kIOSurfaceColorSpace);
        assert(info);
        CGColorSpaceRef actual=CGColorSpaceCreateWithPropertyList(info);
        CGColorSpaceRef expected=CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        assert(actual && CFEqual(actual,expected));
        CGColorSpaceRelease(expected);
        CGColorSpaceRelease(actual);
        CFRelease(info);
        CFRelease(surface);
        for (int j=0;j<5;j++) memset(data+j*128,j,128);
        for (int i=0;i<5;i++) {
            uint8_t out[sizeof(data)];
            offscreen_start=i;
            read_page(out,sizeof(out));
            for (int j=0;j<640;j++) assert(out[j]==(j/128+i)%5);
        }
        puts("sRGB and all five row origins passed");
    }
}
'''
subprocess.run(["clang","-Wall","-Wextra","-Werror","-fobjc-arc","-framework","Foundation",
                "-framework","CoreGraphics","-framework","IOSurface","-x","objective-c","-",
                "-o","build/surface"],input=test,text=True,check=True)
subprocess.run(["build/surface"],check=True)
