#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <Metal/Metal.h>
#import <mach/mach.h>
static double foot(void){task_vm_info_data_t i;mach_msg_type_number_t n=TASK_VM_INFO_COUNT;task_info(mach_task_self(),TASK_VM_INFO,(task_info_t)&i,&n);return i.phys_footprint/1048576.0;}
static void spin(double s){NSDate*e=[NSDate dateWithTimeIntervalSinceNow:s];NSEvent*v;while((v=[NSApp nextEventMatchingMask:NSEventMaskAny untilDate:e inMode:NSDefaultRunLoopMode dequeue:YES]))[NSApp sendEvent:v];}
static int cmp(const void*a,const void*b){double x=*(double*)a,y=*(double*)b;return x<y?-1:x>y;}
int main(int c,char**a){BOOL sync=!strstr(a[1],"nosync"),txn=strstr(a[1],"txn")!=0;int dr=strstr(a[1],"two")?2:3;@autoreleasepool{
[NSApplication sharedApplication];[NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
NSWindow*w=[[NSWindow alloc]initWithContentRect:NSMakeRect(100,100,880,600) styleMask:15 backing:NSBackingStoreBuffered defer:NO];
id<MTLDevice>d=MTLCreateSystemDefaultDevice();id<MTLCommandQueue>q=[d newCommandQueue];NSView*v=[[NSView alloc]initWithFrame:NSMakeRect(0,0,880,600)];
CAMetalLayer*l=[CAMetalLayer layer];l.device=d;l.opaque=YES;l.maximumDrawableCount=dr;l.displaySyncEnabled=sync;l.presentsWithTransaction=txn;l.drawableSize=CGSizeMake(1760,1200);v.layer=l;v.wantsLayer=YES;w.contentView=v;[w orderFrontRegardless];spin(0.6);
static double t[200];__block int n=0,zero=0;double peak=0;srand(7);
for(int k=0;k<110;k++){spin(0.028+(rand()%8300)/1e6);double s=CACurrentMediaTime();@autoreleasepool{id<CAMetalDrawable>x=[l nextDrawable];MTLRenderPassDescriptor*p=[MTLRenderPassDescriptor new];p.colorAttachments[0].texture=x.texture;p.colorAttachments[0].loadAction=MTLLoadActionClear;p.colorAttachments[0].clearColor=MTLClearColorMake(1,1,k%2?1:.97,1);id<MTLCommandBuffer>b=[q commandBuffer];[[b renderCommandEncoderWithDescriptor:p]endEncoding];
[x addPresentedHandler:^(id<MTLDrawable>y){double z=y.presentedTime;dispatch_async(dispatch_get_main_queue(),^{if(z>0){if(k>=10)t[n++]=(z-s)*1000;}else zero++;});}];
if(txn){[b commit];[b waitUntilScheduled];[x present];[CATransaction flush];}else{[b presentDrawable:x];[b commit];}}double f=foot();if(f>peak)peak=f;}
double act=foot();spin(1.5);qsort(t,n,8,cmp);printf("%-18s n=%d missing=%d  min %.1f  median %.1f  p95 %.1f ms | memory while typing %.0f, peak %.0f, 1.5 s later %.0f MB\n",a[1],n,zero,t[0],t[n/2],t[n*95/100],act,peak,foot());}return 0;}
