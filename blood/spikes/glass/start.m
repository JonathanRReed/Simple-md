#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <Metal/Metal.h>
#import <mach/mach.h>
static double t0; static double ms(void){return clock_gettime_nsec_np(CLOCK_UPTIME_RAW)/1e6-t0;}
static void say(const char*w){task_vm_info_data_t i;mach_msg_type_number_t n=TASK_VM_INFO_COUNT;task_info(mach_task_self(),TASK_VM_INFO,(task_info_t)&i,&n);printf("%-34s %7.1f ms  footprint %6.1f MB  resident %6.1f  graphics %6.1f  unmapped %6.1f\n",w,ms(),i.phys_footprint/1048576.0,i.resident_size/1048576.0,i.ledger_tag_graphics_footprint/1048576.0,i.ledger_tag_graphics_nofootprint/1048576.0);fflush(stdout);}
static void spin(double s){NSDate*e=[NSDate dateWithTimeIntervalSinceNow:s];NSEvent*v;while((v=[NSApp nextEventMatchingMask:NSEventMaskAny untilDate:e inMode:NSDefaultRunLoopMode dequeue:YES]))[NSApp sendEvent:v];}
@interface V:NSView @end @implementation V -(void)drawRect:(NSRect)r{[[NSColor whiteColor]setFill];NSRectFill(r);[@"One line of text in a window" drawAtPoint:NSMakePoint(40,300) withAttributes:@{NSFontAttributeName:[NSFont systemFontOfSize:18]}];} @end
int main(int c,char**a){t0=clock_gettime_nsec_np(CLOCK_UPTIME_RAW)/1e6;BOOL metal=c>1&&a[1][0]=='m';@autoreleasepool{
[NSApplication sharedApplication];[NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];say("app");
NSWindow*w=[[NSWindow alloc]initWithContentRect:NSMakeRect(100,100,880,600) styleMask:15 backing:NSBackingStoreBuffered defer:NO];say("window object");
if(metal){id<MTLDevice>d=MTLCreateSystemDefaultDevice();say("metal device");id<MTLCommandQueue>q=[d newCommandQueue];say("command queue");
NSView*v=[[NSView alloc]initWithFrame:NSMakeRect(0,0,880,600)];CAMetalLayer*l=[CAMetalLayer layer];l.device=d;l.pixelFormat=MTLPixelFormatBGRA8Unorm;l.maximumDrawableCount=c>2?2:3;l.drawableSize=CGSizeMake(1760,1200);v.layer=l;v.wantsLayer=YES;w.contentView=v;[w orderFrontRegardless];say("window shown");
for(int k=0;k<4;k++){id<CAMetalDrawable>x=[l nextDrawable];if(k==0)say("first drawable");MTLRenderPassDescriptor*p=[MTLRenderPassDescriptor new];p.colorAttachments[0].texture=x.texture;p.colorAttachments[0].loadAction=MTLLoadActionClear;p.colorAttachments[0].clearColor=MTLClearColorMake(1,1,1,1);id<MTLCommandBuffer>b=[q commandBuffer];if(k==0)say("command buffer");id e=[b renderCommandEncoderWithDescriptor:p];if(k==0)say("encoder");[e endEncoding];[b presentDrawable:x];[b commit];if(k==0)say("committed");[b waitUntilCompleted];if(k==0)say("GPU finished");}
say("4 frames");}else{w.contentView=[[V alloc]initWithFrame:NSMakeRect(0,0,880,600)];if(c>1&&a[1][0]=='l')w.contentView.wantsLayer=YES;[w orderFrontRegardless];say("window shown");[w displayIfNeeded];[CATransaction flush];say("drawn and flushed");}
spin(1.0);say("after 1 s");}return 0;}
