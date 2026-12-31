// Exercise the same prompt recognition as the runner, without opening a window.
#define main measure_main
#include "measure.m"
#undef main
#include <assert.h>
#define HEADLESS
#include "standin.m"

int main(int argc, char **argv) { @autoreleasepool {
    assert(!question(@"Sunflower by the water"));
    assert(question(@"Sign in"));
    assert(question(@"Accept the Terms of Service"));
    assert(question(@"I agree to the terms and conditions"));
    assert(question(@"Review our Terms of Use"));
    assert(question(@"Accept the EULA"));
    assert(question(@"Sunflower by the water\nAccept the license agreement"));
    assert(question(@"Start 15 Days Trial"));
    assert(question(@"Do you want to load this vault?"));
    assert(question(@"A question"));
    assert(question(@"Trust the authors of this folder"));
    assert(hasWord(@"# Sunflower by the water"));
    assert(!hasWord(@"Sunflowering"));
    assert(argc == 4);
    for (int i = 1; i < argc; i++) {
        NSString *body = contents(argv[i]);
        assert(hasWord(standinText(@"text", body)));
        assert(!hasWord(standinText(@"never", body)));
        assert(question(standinText(@"licence", body)));
        assert(question(standinText(@"dialog", body)));
        assert(!question(body));
    }
    puts("Stand-in text checks passed on all three notes");
} }
