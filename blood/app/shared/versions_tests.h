#include <assert.h>
#include "versions.h"

static void check_versions(void) {
    // One side has 100 extra lines at 50. The other side waits there and goes on after them.
    const double mine[] = {50, 50}, disk[] = {50, 150};
    assert(versions_follow(0, mine, disk, 2, 180, 280) == 0);
    assert(versions_follow(20, mine, disk, 2, 180, 280) == 20);
    assert(versions_follow(100, mine, disk, 2, 180, 280) == 200);
    assert(versions_follow(180, mine, disk, 2, 180, 280) == 280);
    assert(versions_follow(20, disk, mine, 2, 280, 180) == 20);
    assert(versions_follow(100, disk, mine, 2, 280, 180) == 50);
    assert(versions_follow(200, disk, mine, 2, 280, 180) == 100);
    // No differences and equal lengths move the same. A side that fits its box stays.
    assert(versions_follow(33, mine, disk, 0, 90, 90) == 33);
    assert(versions_follow(33, mine, disk, 2, 90, 0) == 0);
    assert(versions_follow(5, mine, disk, 2, 0, 90) == 90);
    // Any set of places: always in bounds, never backwards, both ends reached.
    uint32_t seed = 7;
    for (int round = 0; round < 2000; round++) {
        double from[12], to[12], a = 0, b = 0;
        size_t n = (seed = seed * 1103515245 + 12345) / 65536 % 7 * 2;
        for (size_t i = 0; i < n; i++) {
            from[i] = a += (seed = seed * 1103515245 + 12345) / 65536 % 40;
            to[i] = b += (seed = seed * 1103515245 + 12345) / 65536 % 40;
        }
        double x = (seed = seed * 1103515245 + 12345) / 65536 % 300, y = (seed = seed * 1103515245 + 12345) / 65536 % 300;
        double last = 0;
        for (double at = 0; at <= x; at++) {
            double next = versions_follow(at, from, to, n, x, y);
            assert(next >= last - 1e-9 && next <= y + 1e-9);
            last = next;
        }
        assert(versions_follow(x, from, to, n, x, y) == (x > 0 ? y : 0));
    }
}
