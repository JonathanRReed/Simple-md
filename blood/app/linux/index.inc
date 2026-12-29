#include <stdint.h>
#include <poll.h>
#include <signal.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <linux/openat2.h>

// Run one fixed program without a shell. A new picker query can cancel
// a slow index before the regular ten-second deadline.
static GByteArray *index_output(const char *cwd, char **argv, gint *cancelled) {
    char *env[] = {"PATH=/usr/bin:/bin",          "HOME=/var/empty",      "GIT_CONFIG_NOSYSTEM=1",
                   "GIT_CONFIG_GLOBAL=/dev/null", "GIT_OPTIONAL_LOCKS=0", "GIT_TERMINAL_PROMPT=0",
                   "GIT_NO_LAZY_FETCH=1",         "GIT_ALLOW_PROTOCOL=",  "GIT_NO_REPLACE_OBJECTS=1",
                   "GIT_ATTR_NOSYSTEM=1",         NULL};
    GPid pid;
    int fd;
    if (!g_spawn_async_with_pipes(cwd, argv, env, G_SPAWN_DO_NOT_REAP_CHILD | G_SPAWN_STDERR_TO_DEV_NULL,
                                  NULL, NULL, &pid, NULL, &fd, NULL, NULL))
        return NULL;
    gint64 end = g_get_monotonic_time() + 10000000;
    GByteArray *data = g_byte_array_new();
    int status;
    gboolean eof = FALSE;
    while (!g_atomic_int_get(cancelled) && g_get_monotonic_time() < end) {
        if (eof) {
            if (waitpid(pid, &status, WNOHANG) == pid) {
                close(fd);
                if (WIFEXITED(status) && WEXITSTATUS(status) == 0)
                    return data;
                g_byte_array_unref(data);
                return NULL;
            }
            g_usleep(1000);
            continue;
        }
        struct pollfd p = {fd, POLLIN, 0};
        int result = poll(&p, 1, 25);
        if (!result || (result < 0 && errno == EINTR))
            continue;
        if (result < 0)
            break;
        uint8_t buf[16384];
        ssize_t n = read(fd, buf, sizeof buf);
        if (!n) {
            eof = TRUE;
            continue;
        }
        if (n < 0 || data->len + n > (8u << 20))
            break;
        g_byte_array_append(data, buf, n);
    }
    close(fd);
    kill(pid, SIGKILL);
    while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {
    }
    g_byte_array_unref(data);
    return NULL;
}
static gboolean git_files(int dir, const char *folder, GPtrArray *files, unsigned *left, gint *cancelled) {
    struct stat st;
    if (fstatat(dir, ".git", &st, AT_SYMLINK_NOFOLLOW) || !S_ISDIR(st.st_mode))
        return FALSE;
    char *args[] = {"/usr/bin/git",
                    "--no-pager",
                    "-c",
                    "safe.bareRepository=explicit",
                    "-c",
                    "core.fsmonitor=false",
                    "-c",
                    "core.hooksPath=/dev/null",
                    "-c",
                    "core.attributesFile=/dev/null",
                    "-c",
                    "gc.auto=0",
                    "-c",
                    "maintenance.auto=false",
                    "ls-files",
                    "-z",
                    "--cached",
                    "--others",
                    "--exclude-standard",
                    "--",
                    ":(icase)*.md",
                    ":(icase)*.mdx",
                    ":(icase)*.markdown",
                    ":(icase)*.mdown",
                    ":(icase)*.mkd",
                    NULL};
    g_autoptr(GByteArray) data = index_output(folder, args, cancelled);
    if (!data)
        return FALSE;
    for (unsigned i = 0; i < data->len && *left && !g_atomic_int_get(cancelled);) {
        char *file = (char *)data->data + i;
        size_t len = strnlen(file, data->len - i);
        i += len + 1;
        if (i > data->len || !len || *file == '/' || strpbrk(file, "\r\n") ||
            !g_utf8_validate(file, len, NULL))
            continue;
        struct open_how how = {.flags = O_PATH | O_CLOEXEC, .resolve = RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS};
        int fd = syscall(SYS_openat2, dir, file, &how, sizeof how);
        if (fd < 0)
            continue;
        if (!fstat(fd, &st) && S_ISREG(st.st_mode)) {
            g_ptr_array_add(files, g_build_filename(folder, file, NULL));
            --*left;
        }
        close(fd);
    }
    return TRUE;
}
