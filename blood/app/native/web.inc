#import <ImageIO/ImageIO.h>
// All mutable download state lives on one serial queue. Decoders only get immutable bytes.
#import <arpa/inet.h>
#import <ifaddrs.h>
#import <netdb.h>
#import <Security/Security.h>
#define SM_PICTURE_MAX 20000000u
#define SM_PICTURE_POOL (64u*1024*1024)

@interface SmDownload : NSObject
@property NSURL *url;
@property NSURLSessionDataTask *task;
@property NSMutableData *buffer;
@property NSData *data;
@property BOOL svg, test;
@property NSUInteger redirects;
@property uint32_t state;
@property uint64_t token;
@end
@implementation SmDownload
@end

@interface SmTransport : NSObject <NSURLSessionDataDelegate>
@end
static dispatch_queue_t pictures;
static NSURLSession *transport;
static NSMutableDictionary<NSNumber *,SmDownload *> *downloads;
static NSUInteger heldBytes;
static uint64_t sequence;

// Use a numeric destination so a second DNS answer cannot change the peer.
static BOOL publicAddress(const struct sockaddr *sa) {
    if (sa->sa_family==AF_INET) {
        uint32_t a=ntohl(((const struct sockaddr_in *)sa)->sin_addr.s_addr);
        return a>>24 && a>>24!=10 && a>>24!=127 && a>>22!=0x191 &&
            a>>16!=0xa9fe && a>>20!=0xac1 && a>>16!=0xc0a8 && a>>16!=0xc000 &&
            a>>15!=0x18c24 && a>>24<224;
    }
    if (sa->sa_family!=AF_INET6) return NO;
    const uint8_t *a=((const struct sockaddr_in6 *)sa)->sin6_addr.s6_addr;
    return (a[0]&0xe0)==0x20 && !(a[0]==0x20 && (a[1]==2 || (a[1]==1 && !a[2])));
}
static NSString *numericHost(const struct sockaddr *sa) {
    char host[NI_MAXHOST];
    if (getnameinfo(sa,sa->sa_len,host,sizeof host,NULL,0,NI_NUMERICHOST)) return nil;
    return @(host);
}
// Public addresses can also belong to the Mac or another host on its subnet.
static BOOL onLink(const struct sockaddr *peer,const struct ifaddrs *list) {
    size_t offset=peer->sa_family==AF_INET ? offsetof(struct sockaddr_in,sin_addr) : offsetof(struct sockaddr_in6,sin6_addr);
    size_t length=peer->sa_family==AF_INET ? 4 : 16;
    for (const struct ifaddrs *i=list;i;i=i->ifa_next) {
        if (!i->ifa_addr || i->ifa_addr->sa_family!=peer->sa_family) continue;
        const uint8_t *a=(const uint8_t *)peer+offset,*b=(const uint8_t *)i->ifa_addr+offset;
        if (!memcmp(a,b,length)) return YES;
        if (!i->ifa_netmask || i->ifa_netmask->sa_len<offset+length) continue;
        const uint8_t *mask=(const uint8_t *)i->ifa_netmask+offset;
        unsigned diff=0,bits=0;
        for (size_t j=0;j<length;j++) { diff|=(a[j]^b[j])&mask[j]; bits|=mask[j]; }
        if (!diff && bits) return YES;
    }
    return NO;
}
static NSString *destination(NSString *host) {
    if ([host hasSuffix:@".local"] || [host hasSuffix:@".local."] || [host isEqual:@"localhost"] ||
        (![host containsString:@"."] && ![host containsString:@":"])) return nil;
    struct addrinfo hints={.ai_socktype=SOCK_STREAM}, *list;
    if (getaddrinfo(host.UTF8String,NULL,&hints,&list)) return nil;
    struct ifaddrs *interfaces;
    if (getifaddrs(&interfaces)) { freeaddrinfo(list); return nil; }
    NSString *result=nil;
    for (struct addrinfo *i=list;i;i=i->ai_next) {
        NSString *ip=numericHost(i->ai_addr);
        if (!ip || !publicAddress(i->ai_addr) || onLink(i->ai_addr,interfaces)) { result=nil; break; }
        if (!result || i->ai_family==AF_INET) result=ip;
    }
    freeifaddrs(interfaces);
    freeaddrinfo(list);
    return result;
}
static void finishPicture(SmDownload *d,uint32_t status) {
    [d.task cancel];
    d.task=nil;
    if (status!=1) {
        heldBytes-=d.buffer.length+d.data.length;
        d.data=nil;
    }
    d.buffer=nil;
    d.state=status;
}
static void requestPicture(SmDownload *d) {
    NSURL *url=d.url;
    NSString *host=url.host.lowercaseString;
    if (![url.scheme.lowercaseString isEqual:@"https"] || !host.length || url.user || url.password ||
        url.absoluteString.length>8192 || [host containsString:@"%"]) return finishPicture(d,2);
    const char *port=getenv("SIMPLEMD_BLOOD_TEST_PICTURE_PORT");
    const char *root=getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
    d.test=root && root[0]=='/' && root[1] && port && [host isEqual:@"127.0.0.1"] && [url.port.stringValue isEqual:@(port)];
    BOOL test=d.test;
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_UTILITY,0),^{
        NSString *ip=test ? host : destination(host);
        dispatch_async(pictures,^{
            if (d.state) return;
            if (!ip) return finishPicture(d,2);
            NSURLComponents *parts=[NSURLComponents componentsWithURL:url resolvingAgainstBaseURL:YES];
            parts.host=[ip containsString:@":"] ? [NSString stringWithFormat:@"[%@]",ip] : ip;
            parts.fragment=nil;
            if (!parts.URL) return finishPicture(d,2);
            NSMutableURLRequest *r=[NSMutableURLRequest requestWithURL:parts.URL];
            NSString *authority=[host containsString:@":"] ? [NSString stringWithFormat:@"[%@]",host] : host;
            if (url.port) authority=[authority stringByAppendingFormat:@":%@",url.port];
            [r setValue:authority forHTTPHeaderField:@"Host"];
            [r setValue:@"ImageReader/1" forHTTPHeaderField:@"User-Agent"];
            [r setValue:@"*" forHTTPHeaderField:@"Accept-Language"];
            [r setValue:@"close" forHTTPHeaderField:@"Connection"];
            d.task=[transport dataTaskWithRequest:r];
            d.task.taskDescription=@(d.token).stringValue;
            [d.task resume];
        });
    });
}
static SmDownload *currentPicture(NSURLSessionTask *task) {
    SmDownload *d=downloads[@(task.taskDescription.longLongValue)];
    return d.task==task ? d : nil;
}
@implementation SmTransport
- (void)URLSession:(NSURLSession *)s task:(NSURLSessionTask *)task didReceiveChallenge:(NSURLAuthenticationChallenge *)challenge
 completionHandler:(void (^)(NSURLSessionAuthChallengeDisposition,NSURLCredential *))done {
    SmDownload *d=currentPicture(task);
    SecTrustRef trust=challenge.protectionSpace.serverTrust;
    if (d && trust && [challenge.protectionSpace.authenticationMethod isEqual:NSURLAuthenticationMethodServerTrust]) {
        SecPolicyRef policy=SecPolicyCreateSSL(true,(__bridge CFStringRef)d.url.host);
        OSStatus result=SecTrustSetPolicies(trust,policy);
        CFRelease(policy);
        SecTrustSetNetworkFetchAllowed(trust,false);
        BOOL trusted=NO;
        if (d.test) {
            const char *pin=getenv("SIMPLEMD_BLOOD_TEST_PICTURE_CERT");
            NSArray *chain=CFBridgingRelease(SecTrustCopyCertificateChain(trust));
            if (pin && chain.count) {
                NSData *leaf=CFBridgingRelease(SecCertificateCopyData((__bridge SecCertificateRef)chain.firstObject));
                trusted=[[leaf base64EncodedStringWithOptions:0] isEqual:@(pin)];
            }
        } else trusted=!result && SecTrustEvaluateWithError(trust,NULL);
        if (trusted) {
            done(NSURLSessionAuthChallengeUseCredential,[NSURLCredential credentialForTrust:trust]);
            return;
        }
    }
    done(NSURLSessionAuthChallengeCancelAuthenticationChallenge,nil);
}
- (void)URLSession:(NSURLSession *)s task:(NSURLSessionTask *)task willPerformHTTPRedirection:(NSHTTPURLResponse *)response
 newRequest:(NSURLRequest *)request completionHandler:(void (^)(NSURLRequest *))done {
    SmDownload *d=currentPicture(task);
    done(nil);
    if (!d) return;
    if (++d.redirects>5) return finishPicture(d,3);
    d.task=nil;
    NSString *location=[response valueForHTTPHeaderField:@"Location"];
    if (!location.length) return finishPicture(d,2);
    d.url=[NSURL URLWithString:location relativeToURL:d.url].absoluteURL;
    requestPicture(d);
}
- (void)URLSession:(NSURLSession *)s dataTask:(NSURLSessionDataTask *)task didReceiveResponse:(NSHTTPURLResponse *)response
 completionHandler:(void (^)(NSURLSessionResponseDisposition))done {
    SmDownload *d=currentPicture(task);
    if (!d) { done(NSURLSessionResponseCancel); return; }
    if (response.statusCode!=200 || response.expectedContentLength>SM_PICTURE_MAX) {
        done(NSURLSessionResponseCancel);
        return finishPicture(d,response.statusCode==200 ? 4 : 5);
    }
    d.svg=[response.MIMEType isEqual:@"image/svg+xml"];
    done(NSURLSessionResponseAllow);
}
- (void)URLSession:(NSURLSession *)s dataTask:(NSURLSessionDataTask *)task didReceiveData:(NSData *)data {
    SmDownload *d=currentPicture(task);
    if (!d) return;
    if (d.buffer.length+data.length>SM_PICTURE_MAX || heldBytes+data.length>SM_PICTURE_POOL ||
        (d.svg && d.buffer.length+data.length>=8u<<20)) return finishPicture(d,4);
    heldBytes+=data.length;
    [d.buffer appendData:data];
}
- (void)URLSession:(NSURLSession *)s task:(NSURLSessionTask *)task didCompleteWithError:(NSError *)error {
    SmDownload *d=currentPicture(task);
    if (!d) return;
    if (error || !d.buffer.length) return finishPicture(d,error.code==NSURLErrorTimedOut ? 6 : 5);
    CGImageSourceRef src=CGImageSourceCreateWithData((__bridge CFDataRef)d.buffer,NULL);
    NSString *type=src ? (__bridge NSString *)CGImageSourceGetType(src) : nil;
    BOOL valid=type && [@[@"public.jpeg",@"public.png",@"com.compuserve.gif",@"org.webmproject.webp",@"public.heic",@"public.tiff"] containsObject:type];
    if (src) CFRelease(src);
    if (d.svg) {
        NSXMLParser *xml=[[NSXMLParser alloc] initWithData:d.buffer];
        xml.shouldResolveExternalEntities=NO;
        NSString *source=[[NSString alloc] initWithData:d.buffer encoding:NSUTF8StringEncoding];
        valid=source && [source containsString:@"<svg"] && ![source containsString:@"<!ENTITY"] && [xml parse];
    }
    if (!valid) return finishPicture(d,7);
    d.data=[d.buffer copy];
    finishPicture(d,1);
}
@end

uint64_t sm_picture_start(const uint8_t *raw,size_t n) {
    static dispatch_once_t once;
    dispatch_once(&once,^{
        pictures=dispatch_queue_create("pictures",DISPATCH_QUEUE_SERIAL);
        downloads=[NSMutableDictionary new];
        NSURLSessionConfiguration *c=NSURLSessionConfiguration.ephemeralSessionConfiguration;
        c.URLCache=nil;
        c.HTTPCookieStorage=nil;
        c.HTTPShouldSetCookies=NO;
        c.URLCredentialStorage=nil;
        c.connectionProxyDictionary=@{};
        c.timeoutIntervalForResource=15;
        NSOperationQueue *q=[NSOperationQueue new];
        q.maxConcurrentOperationCount=1;
        q.underlyingQueue=pictures;
        transport=[NSURLSession sessionWithConfiguration:c delegate:[SmTransport new] delegateQueue:q];
    });
    SmDownload *d=[SmDownload new];
    d.url=[NSURL URLWithString:text_of(raw,n)];
    d.token=++sequence;
    dispatch_sync(pictures,^{
        NSUInteger active=0;
        for (SmDownload *other in downloads.allValues) if (!other.state) active++;
        if (active>=6) { d.token=0; return; }
        downloads[@(d.token)]=d;
        d.buffer=[NSMutableData data];
        requestPicture(d);
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW,15*NSEC_PER_SEC),pictures,^{
            if (!d.state) finishPicture(d,6);
        });
    });
    return d.token;
}
uint32_t sm_picture_state(uint64_t token,uint32_t remove) {
    __block uint32_t state;
    dispatch_sync(pictures,^{
        SmDownload *d=downloads[@(token)];
        state=d.state;
        if (remove && d) { finishPicture(d,8); [downloads removeObjectForKey:@(token)]; }
    });
    return state;
}
NSData *sm_picture_data(NSString *key,BOOL *svg) {
    if (!pictures) return nil;
    __block NSData *data;
    dispatch_sync(pictures,^{
        SmDownload *d=downloads[@([key substringFromIndex:4].longLongValue)];
        *svg=d.svg;
        data=d.data;
    });
    return data;
}
