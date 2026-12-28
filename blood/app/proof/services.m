// Compile the production selectors with inert receivers. No NSApplication, no OS calls.
#import <AppKit/AppKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#import <ServiceManagement/ServiceManagement.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <assert.h>
static BOOL privateFind=YES;
static NSMutableArray *calls;
static NSString *text_of(const uint8_t *s,size_t n) { (void)s; (void)n; abort(); }
static void add(uint32_t kind,int tag,uint64_t ticket,NSString *result) {
    assert(ticket==99);
    [calls addObject:@[@(kind),@(tag),result ?: @""]];
}
#include "../native/services.inc"

@interface Recorder : NSObject <NSCopying>
@property SMAppServiceStatus status;
@property BOOL refuse;
@property NSString *identifier;
@property NSURL *owner;
@end
@implementation Recorder
- (id)copyWithZone:(NSZone *)zone { (void)zone; return self; }
- (BOOL)registerAndReturnError:(NSError **)error {
    assert(error); [calls addObject:@"register"];
    if (!self.refuse) self.status=SMAppServiceStatusRequiresApproval;
    return !self.refuse;
}
- (BOOL)unregisterAndReturnError:(NSError **)error {
    assert(error); [calls addObject:@"unregister"];
    if (!self.refuse) self.status=SMAppServiceStatusNotRegistered;
    return !self.refuse;
}
+ (id)typeWithFilenameExtension:(NSString *)ext {
    [calls addObject:ext];
    static Recorder *md,*mdx;
    if (!md) {
        md=[Recorder new]; md.identifier=@"net.daringfireball.markdown";
        mdx=[Recorder new]; mdx.identifier=@"com.jonathanreed.simplemd.mdx";
    }
    if ([ext isEqual:@"mkd"]) return nil;
    return [ext isEqual:@"mdx"] ? mdx : md;
}
- (NSURL *)URLForApplicationToOpenContentType:(Recorder *)type {
    [calls addObject:[@"query " stringByAppendingString:type.identifier]];
    return self.owner;
}
- (void)setDefaultApplicationAtURL:(NSURL *)url toOpenContentType:(Recorder *)type completionHandler:(void (^)(NSError *))done {
    assert([url.path isEqual:@"/Generated/Blood.app"]);
    [calls addObject:[@"set " stringByAppendingString:type.identifier]];
    self.owner=url;
    done([type.identifier hasSuffix:@".mdx"] ? [NSError errorWithDomain:@"Test" code:1 userInfo:nil] : nil);
}
@end
int main(void) {
    @autoreleasepool {
        calls=[NSMutableArray new];
        Recorder *host=[Recorder new];
        SMAppService *login=(id)host;
        assert(loginItem(login,0)==1 && calls.count==0);
        assert(loginItem(login,2)==3);
        host.status=SMAppServiceStatusEnabled;
        host.refuse=YES;
        assert(loginItem(login,1)==10);
        host.refuse=NO;
        assert(loginItem(login,1)==1);
        assert(([calls isEqual:@[@"register",@"unregister",@"unregister"]]));
        [calls removeAllObjects];
        NSURL *app=[NSURL fileURLWithPath:@"/Generated/Blood.app" isDirectory:YES];
        host.owner=[NSURL fileURLWithPath:@"/Generated/Other.app" isDirectory:YES];
        association((id)host,Recorder.class,app,0,99);
        assert(([calls isEqual:@[@"md",@"query net.daringfireball.markdown",@[@24,@1,@""]]]));
        [calls removeAllObjects];
        association((id)host,Recorder.class,app,1,99);
        assert(([calls isEqual:@[@"md",@"markdown",@"mdown",@"mkd",@"mdx",
            @"set net.daringfireball.markdown",@"query net.daringfireball.markdown",
            @"set com.jonathanreed.simplemd.mdx",@[@25,@0,@"mkd=unregistered md=ok markdown=ok mdown=ok mdx=refused"]]]));
        puts("Recorded content types, bundle, status, register, unregister, refusal and approval.");
    }
}
