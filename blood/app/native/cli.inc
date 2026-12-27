#include <crt_externs.h>
#include <unistd.h>

uint32_t sm_launch(void) {
    for (int i = 1; i < *_NSGetArgc(); ++i)
        if (![NSString stringWithUTF8String:(*_NSGetArgv())[i]]) return 2;
    return getppid() == 1 && [NSBundle.mainBundle.bundlePath hasSuffix:@".app"];
}

uint64_t sm_cwd(uint8_t *out, size_t cap) {
    return getcwd((char *)out, cap) ? strlen((char *)out) : 0;
}
