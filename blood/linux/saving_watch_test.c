#define _GNU_SOURCE
#include <glib.h>
#include <gtk/gtk.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <limits.h>

static int posted_events;
static void post(int kind, int32_t id, uint64_t arg, const char *s) {
    (void)kind; (void)id; (void)arg; (void)s;
    __atomic_fetch_add(&posted_events, 1, __ATOMIC_RELAXED);
}
static int dialogs(void) { return 0; }
void sm_frame(uint64_t host, float *out, size_t n) {}
// The folders here are local, so their disk always answers.
int smd_answers(const char *path, size_t n, int whole) { (void)path; (void)n; (void)whole; return 1; }
void smd_let_go(int fd) { close(fd); }
int smd_silent(const char *path, size_t n) { (void)path; (void)n; return 0; }
uint64_t smd_look(int32_t id, const char *path, size_t n, const void *known, void (*changed)(int32_t)) { (void)id; (void)path; (void)n; (void)known; (void)changed; return 4000; }
void smd_look_away(int32_t id) { (void)id; }

#include "../app/linux/saving.inc"

int main(void) {
    char dir[] = "/tmp/smd-watch-test-XXXXXX";
    if (!mkdtemp(dir)) return 1;
    char fileA[PATH_MAX], fileB[PATH_MAX];
    snprintf(fileA, sizeof fileA, "%s/a.md", dir);
    snprintf(fileB, sizeof fileB, "%s/b.md", dir);
    FILE *fa = fopen(fileA, "wb");
    if (!fa) return 1;
    fwrite("alpha", 1, 5, fa);
    fclose(fa);

    sm_watch(1, (const uint8_t *)fileA, strlen(fileA));
    // Close our watch fd? No: inotify sends IN_DELETE_SELF + IN_IGNORED when the last link AND last fd close.
    // Simulate a file replaced/deleted after watch_entry's fd wasn't held (e.g., symlink or created after watch)
    // OR remove the watched directory's file after releasing e->fd.
    // Even simpler: watch a symlink to fileA (so e->fd == -1, file_wd watches target), then unlink target!
    char sym[PATH_MAX];
    snprintf(sym, sizeof sym, "%s/link.md", dir);
    if (symlink(fileA, sym) != 0) return 1;
    sm_watch(2, (const uint8_t *)sym, strlen(sym));
    sm_unwatch(1);

    // Unlink fileA: target's nlink drops to 0 with no open fds -> kernel immediately sends IN_DELETE_SELF + IN_IGNORED!
    unlink(fileA);
    usleep(80000);

    g_mutex_lock(&watch_lock);
    WatchEntry *e2 = g_hash_table_lookup(watches, GINT_TO_POINTER(2));
    int stale_wd = e2 ? e2->file_wd : -2;
    g_mutex_unlock(&watch_lock);

    sm_unwatch(2);
    unlink(sym);
    rmdir(dir);

    if (stale_wd != -1) {
        fprintf(stderr, "FAIL linux IN_IGNORED: file_wd=%d was not cleared to -1\n", stale_wd);
        return 1;
    }
    printf("PASS linux IN_IGNORED clears file_wd\n");

    // Verify sm_watch watches a symlink's target folder when the target lives in another directory.
    char dir1[] = "/tmp/smd-sym-a-XXXXXX";
    char dir2[] = "/tmp/smd-sym-b-XXXXXX";
    if (!mkdtemp(dir1) || !mkdtemp(dir2)) return 1;
    char target[PATH_MAX], tmpf[PATH_MAX], slink[PATH_MAX];
    snprintf(target, sizeof target, "%s/real.md", dir2);
    snprintf(tmpf, sizeof tmpf, "%s/real.tmp", dir2);
    snprintf(slink, sizeof slink, "%s/link.md", dir1);
    FILE *ft = fopen(target, "wb");
    if (!ft) return 1;
    fwrite("v1", 1, 2, ft);
    fclose(ft);
    if (symlink(target, slink) != 0) return 1;
    __atomic_store_n(&posted_events, 0, __ATOMIC_RELAXED);
    sm_watch(3, (const uint8_t *)slink, strlen(slink));
    usleep(30000);
    // Atomic rename replacement in dir2 (never touches dir1!) must trigger a watch event.
    FILE *fr = fopen(tmpf, "wb");
    if (!fr) return 1;
    fwrite("v2", 1, 2, fr);
    fclose(fr);
    if (rename(tmpf, target) != 0) return 1;
    for (int i = 0; i < 40 && __atomic_load_n(&posted_events, __ATOMIC_RELAXED) == 0; i++) usleep(25000);
    int got_sym = __atomic_load_n(&posted_events, __ATOMIC_RELAXED);
    sm_unwatch(3);
    unlink(slink);
    unlink(target);
    rmdir(dir1);
    rmdir(dir2);
    if (got_sym == 0) {
        fprintf(stderr, "FAIL linux symlink target folder atomic replace did not notify\n");
        return 1;
    }
    printf("PASS linux symlink target folder watch notified (%d events)\n", got_sym);

    // Same-directory symlink (dir/link.md -> dir/real.md): atomic replace of real.md must notify!
    char dir3[] = "/tmp/smd-sym-same-XXXXXX";
    if (!mkdtemp(dir3)) return 1;
    char same_target[PATH_MAX], same_tmp[PATH_MAX], same_link[PATH_MAX];
    snprintf(same_target, sizeof same_target, "%s/real.md", dir3);
    snprintf(same_tmp, sizeof same_tmp, "%s/real.tmp", dir3);
    snprintf(same_link, sizeof same_link, "%s/link.md", dir3);
    FILE *fs1 = fopen(same_target, "wb");
    if (!fs1) return 1;
    fwrite("s1", 1, 2, fs1);
    fclose(fs1);
    if (symlink(same_target, same_link) != 0) return 1;
    __atomic_store_n(&posted_events, 0, __ATOMIC_RELAXED);
    sm_watch(4, (const uint8_t *)same_link, strlen(same_link));
    usleep(30000);
    FILE *fs2 = fopen(same_tmp, "wb");
    if (!fs2) return 1;
    fwrite("s2", 1, 2, fs2);
    fclose(fs2);
    if (rename(same_tmp, same_target) != 0) return 1;
    for (int i = 0; i < 40 && __atomic_load_n(&posted_events, __ATOMIC_RELAXED) == 0; i++) usleep(25000);
    int got_same = __atomic_load_n(&posted_events, __ATOMIC_RELAXED);
    if (got_same == 0) {
        fprintf(stderr, "FAIL linux same-dir symlink atomic replace did not notify\n");
        return 1;
    }
    // Second atomic replace (after file_wd got IN_IGNORED) must still notify via dir_wd + target_leaf.
    usleep(80000);
    __atomic_store_n(&posted_events, 0, __ATOMIC_RELAXED);
    FILE *fs3 = fopen(same_tmp, "wb");
    if (!fs3) return 1;
    fwrite("s3", 1, 2, fs3);
    fclose(fs3);
    if (rename(same_tmp, same_target) != 0) return 1;
    for (int i = 0; i < 40 && __atomic_load_n(&posted_events, __ATOMIC_RELAXED) == 0; i++) usleep(25000);
    int got_same2 = __atomic_load_n(&posted_events, __ATOMIC_RELAXED);
    sm_unwatch(4);
    unlink(same_link);
    unlink(same_target);
    rmdir(dir3);
    if (got_same2 == 0) {
        fprintf(stderr, "FAIL linux same-dir symlink second atomic replace did not notify\n");
        return 1;
    }
    printf("PASS linux same-dir symlink watch notified (%d + %d events)\n", got_same, got_same2);
    return 0;
}
