// Pictures from files: how large they are, and their pixels in the size that is needed. ImageIO reads
// PNG, JPEG, GIF, WebP, HEIC and TIFF, AppKit reads SVG. Neither runs scripts or fetches anything.
// `smt_picture_pixels` may be called on any thread.
#import <AppKit/AppKit.h>
#import <ImageIO/ImageIO.h>
#include <stdint.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>

// More pixels than this are not decoded: a small file can claim billions.
static NSData *(*webData)(NSString *,BOOL *);
static uint64_t (*projectRoot)(const uint8_t *,size_t,uint8_t *,size_t);
void smt_image_sources(NSData *(*read)(NSString *,BOOL *),
                       uint64_t (*project)(const uint8_t *,size_t,uint8_t *,size_t)) {
    webData=read;
    projectRoot=project;
}
#define MOST_PIXELS 150e6
#define MOST_SVG_BYTES (8u << 20)

uint64_t smt_picture_root(const uint8_t *folder,uint64_t n,uint8_t *out,uint64_t cap) {
    return projectRoot ? projectRoot(folder,n,out,cap) : 0;
}

// The user may have opened a note through a linked folder. That link is theirs. A link below
// the folder is the document's, and pictureData refuses it.
uint64_t smt_real_folder(const uint8_t *folder, uint64_t len, uint8_t *out, uint64_t cap) {
    char name[PATH_MAX], real[PATH_MAX];
    if (len >= sizeof name || memchr(folder,0,len)) return 0;
    memcpy(name,folder,len);
    name[len] = 0;
    if (!realpath(name,real) || strlen(real) > cap) return 0;
    memcpy(out,real,strlen(real));
    return strlen(real);
}

// Keep the checked descriptor for the read. A rename cannot redirect it
// into a different folder. Negative width tells the reader access was denied.
static NSData *pictureData(const uint8_t *path, uint64_t len, float *out, BOOL *svg) {
    NSString *file = [[NSString alloc] initWithBytes:path length:len encoding:NSUTF8StringEncoding];
    if (!file.length || memchr(path,0,len)) return nil;
    if ([file hasPrefix:@"web:"]) return webData ? webData(file,svg) : nil;
    *svg = [file.pathExtension.lowercaseString isEqual:@"svg"];
    int fd = open(file.fileSystemRepresentation,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW_ANY|O_NOCTTY);
    if (fd < 0) {
        if (errno!=ENOENT && errno!=ENOTDIR) out[0] = -1;
        return nil;
    }
    struct stat st;
    if (fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_size<=0 || st.st_size>25*1024*1024 ||
        (*svg && st.st_size>=MOST_SVG_BYTES)) {
        close(fd);
        out[0] = -1;
        return nil;
    }
    NSFileHandle *handle = [[NSFileHandle alloc] initWithFileDescriptor:fd closeOnDealloc:YES];
    NSData *data = [handle readDataUpToLength:(NSUInteger)st.st_size error:nil];
    [handle closeAndReturnError:nil];
    return data.length==(NSUInteger)st.st_size ? data : nil;
}

static bool dimensions(NSData *data, BOOL svg, float *out) {
    if (!data) return false;
    float w = 0, h = 0;
    if (svg) {
        NSSize s = [[NSImage alloc] initWithData:data].size;
        w = (float)s.width;
        h = (float)s.height;
    } else {
        CGImageSourceRef s = CGImageSourceCreateWithData((__bridge CFDataRef)data, NULL);
        if (!s) return 0;
        NSDictionary *d = CFBridgingRelease(CGImageSourceCopyPropertiesAtIndex(s, 0, NULL));
        CFRelease(s);
        w = [d[(id)kCGImagePropertyPixelWidth] floatValue];
        h = [d[(id)kCGImagePropertyPixelHeight] floatValue];
        if ([d[(id)kCGImagePropertyOrientation] intValue] >= 5) { float t = w; w = h; h = t; }
    }
    if (!(w > 0) || !(h > 0) || (double)w * h > MOST_PIXELS) return 0;
    out[0] = w;
    out[1] = h;
    return true;
}

uint32_t smt_picture_size(const uint8_t *path, uint64_t len, float *out) {
    @autoreleasepool {
        BOOL svg = NO;
        out[0] = out[1] = 0;
        NSData *data = pictureData(path,len,out,&svg);
        return dimensions(data,svg,out);
    }
}

// Share the same static AppKit rasterizer with PDF and HTML export.
bool smt_draw_svg(NSData *data, CGContextRef c, uint32_t w, uint32_t h) {
    if (!data.length || data.length>=MOST_SVG_BYTES) return false;
    NSImage *image = [[NSImage alloc] initWithData:data];
    if (!image || !(image.size.width>0 && image.size.height>0) ||
        image.size.width*image.size.height>MOST_PIXELS) return false;
    [NSGraphicsContext saveGraphicsState];
    NSGraphicsContext.currentContext = [NSGraphicsContext graphicsContextWithCGContext:c flipped:NO];
    [image drawInRect:NSMakeRect(0, 0, w, h)];
    [NSGraphicsContext restoreGraphicsState];
    return true;
}

// Fills `out` with w x h pixels, RGBA, not premultiplied when `straight` is set.
uint32_t smt_picture_pixels(const uint8_t *path, uint64_t len, uint32_t w, uint32_t h, uint8_t *out, uint64_t cap) {
    if (!w || !h || (uint64_t)w * h * 4 > cap) return 0;
    float size[2];
    @autoreleasepool {
        BOOL svg = NO;
        NSData *data = pictureData(path,len,size,&svg);
        if (!dimensions(data,svg,size)) return 0;
        memset(out, 0, (size_t)w * h * 4);
        CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        CGContextRef c = CGBitmapContextCreate(out, w, h, 8, (size_t)w * 4, space, (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
        CGColorSpaceRelease(space);
        if (!c) return 0;
        CGContextSetInterpolationQuality(c, kCGInterpolationHigh);
        bool done = false;
        if (svg) {
            done = smt_draw_svg(data,c,w,h);
        } else {
            CGImageSourceRef s = CGImageSourceCreateWithData((__bridge CFDataRef)data, NULL);
            NSDictionary *how = @{(id)kCGImageSourceCreateThumbnailFromImageAlways: @YES, (id)kCGImageSourceCreateThumbnailWithTransform: @YES,
                                  (id)kCGImageSourceThumbnailMaxPixelSize: @(MAX(w, h)), (id)kCGImageSourceShouldCache: @NO};
            CGImageRef image = s ? CGImageSourceCreateThumbnailAtIndex(s, 0, (__bridge CFDictionaryRef)how) : NULL;
            if (image) {
                CGContextDrawImage(c, CGRectMake(0, 0, w, h), image);
                CGImageRelease(image);
                done = true;
            }
            if (s) CFRelease(s);
        }
        CGContextRelease(c);
        return done;
    }
}
