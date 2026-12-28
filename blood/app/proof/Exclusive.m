// Force the three filesystem refusals after the destination preflight.
#import <Foundation/Foundation.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
static NSString *text_of(const uint8_t *s, size_t n) {
    return [[NSString alloc] initWithBytes:s length:n encoding:NSUTF8StringEncoding];
}
static int refusal;
static bool race;
static int refuse(const char *file, const char *path, unsigned flags) {
    (void)file;
    assert(flags == RENAME_EXCL);
    if (race) {
        int fd = open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
        assert(fd >= 0 && write(fd,"winner",6)==6 && !close(fd));
    }
    errno = refusal;
    return -1;
}
#define renamex_np refuse
#include "../native/cli.inc"
#undef renamex_np

int main(void) {
    @autoreleasepool {
        NSString *dir = [NSTemporaryDirectory() stringByAppendingPathComponent:NSUUID.UUID.UUIDString];
        assert(!mkdir(dir.fileSystemRepresentation,0700) && !chdir(dir.fileSystemRepresentation));
        NSData *data = [@"complete" dataUsingEncoding:NSUTF8StringEncoding];
        NSData *winner = [@"winner" dataUsingEncoding:NSUTF8StringEncoding];
        assert([data writeToFile:@"in" atomically:NO]);
        for (NSNumber *code in @[@EPERM,@ENOTSUP,@EXDEV]) {
            refusal = code.intValue;
            for (int i=0; i<2; i++) {
                race = i != 0;
                assert([data writeToFile:@"staged" atomically:NO]);
                uint32_t result = sm_publish_export((uint8_t *)"in",2,(uint8_t *)"./out",5,(uint8_t *)"staged",6,0);
                if (result != (race ? 2 : 0)) {
                    fprintf(stderr,"errno %d, race %d, got %u\n",refusal,race,result);
                    return 1;
                }
                assert([[NSData dataWithContentsOfFile:@"out"] isEqual:race ? winner : data]);
                unlink("out");
            }
        }
        unlink("staged");
        unlink("in");
        assert(!chdir("/") && !rmdir(dir.fileSystemRepresentation));
        puts("Exclusive publication preserved all three competing files");
    }
}
