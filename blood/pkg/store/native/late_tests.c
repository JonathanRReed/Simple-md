// C unit & sanitizer tests for late.h. Build with:
//   xcrun clang -O1 -g -fsanitize=thread blood/pkg/store/native/late_tests.c -o blood/build/tmp/late_tests
#define _GNU_SOURCE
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

static atomic_int g_hook_fd = -1;
static atomic_int g_hook_armed = 0;
static int g_hook_cmd = -1, g_hook_ack = -1;

static int hooked_fstat(int fd, struct stat *st) {
    int rc = fstat(fd, st);
    if (fd == atomic_load(&g_hook_fd) && atomic_load(&g_hook_armed) > 0) {
        if (atomic_fetch_sub(&g_hook_armed, 1) == 1) {
            char c = 'T';
            (void)write(g_hook_cmd, &c, 1);
            (void)read(g_hook_ack, &c, 1);
        }
    }
    return rc;
}

#define fstat(fd, st) hooked_fstat((fd), (st))
#ifdef __APPLE__
#include "files.c"
#else
#include "linux.c"
#define identity(st) identity(st, 0)
#endif
#undef fstat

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
        if (late_list && !late_list->busy) late_list->due = 0;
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

static void test_stale_less(void) {
    char dir[PATH_MAX], note[PATH_MAX], staged[PATH_MAX];
    make_temp_dir(dir, sizeof dir, "late-less");
    snprintf(note, sizeof note, "%s/note.md", dir);
    snprintf(staged, sizeof staged, "%s/simplemd-conflict-1", dir);

    const char *orig = "one\ntwo\nthree\nfour\nfive\n";
    int fd = open(note, O_CREAT | O_RDWR | O_TRUNC, 0600);
    assert(fd >= 0 && write(fd, orig, strlen(orig)) == (ssize_t)strlen(orig));
    close(fd);

    int p_cmd[2], p_ack[2];
    assert(pipe(p_cmd) == 0 && pipe(p_ack) == 0);
    pid_t child = fork();
    assert(child >= 0);
    if (child == 0) {
        close(p_cmd[1]); close(p_ack[0]);
        int wfd = open(note, O_RDWR);
        assert(wfd >= 0);
        char c;
        assert(read(p_cmd[0], &c, 1) == 1);
        assert(ftruncate(wfd, 0) == 0);
        assert(pwrite(wfd, "one\n", 4, 0) == 4);
        assert(write(p_ack[1], "K", 1) == 1);
        (void)read(p_cmd[0], &c, 1);
        close(wfd);
        _exit(0);
    }
    close(p_cmd[0]); close(p_ack[1]);
    usleep(50000);

    int sf = open(staged, O_CREAT | O_RDWR | O_TRUNC, 0600);
    assert(sf >= 0 && write(sf, "mine\none\ntwo\nthree\nfour\nfive\n", 29) == 29);
    close(sf);
    struct stat st;
    assert(lstat(note, &st) == 0);
    Identity exp = identity(st);
    assert(smd_publish(staged, strlen(staged), note, strlen(note), 1) == 0);
    assert(smd_remove_version(staged, strlen(staged), &exp) == 0);

    pthread_mutex_lock(&late_lock);
    assert(late_list != NULL);
    atomic_store(&g_hook_fd, late_list->fd);
    pthread_mutex_unlock(&late_lock);
    g_hook_cmd = p_cmd[1];
    g_hook_ack = p_ack[0];
    // On macOS, written() calls fstat once before late_look's fstat; on Linux written() does not.
    atomic_store(&g_hook_armed,
#ifdef __APPLE__
        2
#else
        1
#endif
    );

    char out_note[PATH_MAX];
    uint64_t sizes[3];
    uint64_t w = smd_late_next(1, out_note, sizeof out_note, sizes, 3);
    assert(w != 0);
    assert(sizes[0] == 24 && sizes[1] == 4);
    assert(sizes[2] == 1);
    smd_late_done(w, 1);

    atomic_store(&g_hook_fd, -1);
    (void)write(p_cmd[1], "Q", 1);
    close(p_cmd[1]); close(p_ack[0]);
    waitpid(child, NULL, 0);
    unlink(note);
    rmdir(dir);
}

static void test_move_conflict_name(void) {
    char dir[PATH_MAX], note[PATH_MAX], staged[PATH_MAX], moved[PATH_MAX];
    make_temp_dir(dir, sizeof dir, "late-move");
    snprintf(note, sizeof note, "%s/simplemd-conflict-user", dir);
    snprintf(staged, sizeof staged, "%s/simplemd-conflict-stage", dir);
    snprintf(moved, sizeof moved, "%s/renamed.md", dir);

    int fd = open(note, O_CREAT | O_RDWR | O_TRUNC, 0600);
    assert(fd >= 0 && write(fd, "hello\n", 6) == 6);
    close(fd);

    int pfd[2];
    assert(pipe(pfd) == 0);
    pid_t child = fork();
    assert(child >= 0);
    if (child == 0) {
        close(pfd[1]);
        int wfd = open(note, O_RDWR | O_APPEND);
        assert(wfd >= 0);
        char c;
        (void)read(pfd[0], &c, 1);
        assert(write(wfd, "late\n", 5) == 5);
        close(wfd);
        _exit(0);
    }
    close(pfd[0]);
    usleep(50000);

    int sf = open(staged, O_CREAT | O_RDWR | O_TRUNC, 0600);
    assert(sf >= 0 && write(sf, "mine\nhello\n", 11) == 11);
    close(sf);
    struct stat st;
    assert(lstat(note, &st) == 0);
    Identity exp = identity(st);
    assert(smd_publish(staged, strlen(staged), note, strlen(note), 1) == 0);
    assert(smd_remove_version(staged, strlen(staged), &exp) == 0);

    assert(smd_publish(note, strlen(note), moved, strlen(moved), 0) == 0);

    assert(write(pfd[1], "x", 1) == 1);
    close(pfd[1]);
    waitpid(child, NULL, 0);

    char out_note[PATH_MAX];
    uint64_t sizes[3];
    uint64_t w = smd_late_next(1, out_note, sizeof out_note, sizes, 3);
    assert(w != 0);
    assert(strcmp(out_note, moved) == 0);
    smd_late_done(w, 1);

    unlink(moved);
    rmdir(dir);
}

int main(void) {
    test_due_race();
    test_stale_less();
    test_move_conflict_name();
    printf("late_tests ok\n");
    return 0;
}
