// Exercise the same prompt recognition as the runner, without opening a window.
#define main measure_main
#include "measure.m"
#undef main
#include <assert.h>

int main(void) { @autoreleasepool {
    assert(!question(@"Sunflower by the water"));
    assert(question(@"Sign in"));
    assert(question(@"Sunflower by the water\nAccept the license agreement"));
    assert(question(@"Start 15 Days Trial"));
    assert(question(@"Do you want to load this vault?"));
    assert(question(@"A question"));
    assert(question(@"Trust the authors of this folder"));
    assert(hasWord(@"# Sunflower by the water"));
    assert(!hasWord(@"Sunflowering"));
    puts("Window text checks passed");
} }
