// C unit & sanitizer tests for late.h. Build with:
//   xcrun clang -O1 -g -fsanitize=thread blood/pkg/store/native/late_tests.c -o blood/build/tmp/late_tests
#include <assert.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#ifdef __APPLE__
#include "files.c"
#else
#include "linux.c"
#endif

static atomic_int g_stop = 0;

static void *poll_due(void *arg) {
    (void)arg;
    while (!atomic_load(&g_stop)) {
        (void)smd_late_due();
        usleep(100);
    }
    return NULL;
}

static void make_temp_dir(char *buf, size_t cap, const char *prefix) {
    const char *tmp = getenv("TMPDIR");
    if (!tmp || !*tmp) tmp = "/tmp";
    size_t n = strlen(tmp);
    while (n > 1 && tmp[n - 1] == '/') n--;
    assert(snprintf(buf, cap, "%.*s/%s-XXXXXX", (int)n, tmp, prefix) < (int)cap);
    assert(mkdtemp(buf) != NULL);
}

static void test_due_race(void) {
    char dir[PATH_MAX], note[PATH_MAX], staged[PATH_MAX];
    make_temp_dir(dir, sizeof dir, "late-race");
    snprintf(note, sizeof note, "%s/note.md", dir);
    snprintf(staged, sizeof staged, "%s/simplemd-conflict-1", dir);

    int fd = open(note, O_CREAT | O_RDWR | O_TRUNC, 0600);
    assert(fd >= 0 && write(fd, "one\ntwo\nthree\n", 14) == 14);
    close(fd);

    int pfd[2];
    assert(pipe(pfd) == 0);
    pid_t child = fork();
    assert(child >= 0);
    if (child == 0) {
        close(pfd[1]);
        int wfd = open(note, O_RDWR | O_APPEND);
        assert(wfd >= 0);
        char b;
        (void)read(pfd[0], &b, 1);
        close(wfd);
        _exit(0);
    }
    close(pfd[0]);
    usleep(50000);

    int sf = open(staged, O_CREAT | O_RDWR | O_TRUNC, 0600);
    assert(sf >= 0 && write(sf, "mine\none\ntwo\nthree\n", 19) == 19);
    close(sf);

    struct stat st;
    assert(lstat(note, &st) == 0);
    Identity exp = identity(st);
    assert(smd_publish(staged, strlen(staged), note, strlen(note), 1) == 0);
    assert(smd_remove_version(staged, strlen(staged), &exp) == 0);

    atomic_store(&g_stop, 0);
    pthread_t t;
    assert(pthread_create(&t, NULL, poll_due, NULL) == 0);

    char out_note[PATH_MAX];
    uint64_t sizes[3];
    for (int i = 0; i < 12; i++) {
        usleep(15000);
        pthread_mutex_lock(&late_lock);
        if (late && !late->busy) late->due = 0;
        pthread_mutex_unlock(&late_lock);
        uint64_t w = smd_late_next(0, out_note, sizeof out_note, sizes, 3);
        if (w) smd_late_done(w, 1);
    }

    assert(write(pfd[1], "x", 1) == 1);
    close(pfd[1]);
    waitpid(child, NULL, 0);
    assert(smd_late_next(1, out_note, sizeof out_note, sizes, 3) == 0);

    atomic_store(&g_stop, 1);
    pthread_join(t, NULL);

    unlink(note);
    rmdir(dir);
}

int main(void) {
    test_due_race();
    printf("late_tests ok\n");
    return 0;
}
