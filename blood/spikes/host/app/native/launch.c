#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
extern double CACurrentMediaTime(void);

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    char stamp[64];
    snprintf(stamp, sizeof stamp, "%.9f", CACurrentMediaTime());
    setenv("START", stamp, 1);
    execl(argv[1], argv[1], NULL);
    return 3;
}
