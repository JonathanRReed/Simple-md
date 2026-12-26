#include <sys/resource.h>
#include <stdint.h>

uint64_t typing_peak(void) {
    struct rusage usage;
    return getrusage(RUSAGE_SELF, &usage) == 0 ? usage.ru_maxrss : 0;
}
