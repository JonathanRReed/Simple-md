#include <sys/socket.h>
#include <sys/file.h>
#include <sys/wait.h>
#include <spawn.h>
#include <signal.h>
#include <poll.h>

// --install-command is the only way to install. In a disposable profile
// the default is always relative to that profile, never the real home.
uint32_t sm_install_cli(const uint8_t *raw, size_t n) {
    g_autofree char *binary = g_file_read_link("/proc/self/exe", NULL);
    const char *test_bin = getenv("SIMPLEMD_BLOOD_TEST_INSTALL_PATH");
    if (getenv("SIMPLEMD_BLOOD_HOME") && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && test_bin && *test_bin) {
        g_free(binary);
        binary = g_strdup(test_bin);
    } else if (!binary || access(binary, X_OK))
        return 1;
    if (strstr(binary, "/.mount_"))
        return 2;
    const char *profile = getenv("SIMPLEMD_BLOOD_HOME");
    g_autofree char *dir = n ? g_strndup((char *)raw, n)
                             : g_build_filename(profile ? profile : g_get_home_dir(), ".local", "bin", NULL);
    if (*dir != '/' || g_mkdir_with_parents(dir, 0755))
        return 1;
    g_autofree char *dest = g_build_filename(dir, "simplemd-blood", NULL);
    if (symlink(binary, dest)) {
        if (errno != EEXIST)
            return 1;
        g_autofree char *old = g_file_read_link(dest, NULL);
        if (!old)
            return 3;
        if (strcmp(old, binary)) {
            if (!g_str_has_suffix(old, "/simplemd-blood/bin/simplemd-blood") || !access(old, F_OK))
                return 3;
            g_autofree char *tmp = g_strdup_printf("%s/.simplemd-%08x", dir, arc4random());
            if (symlink(binary, tmp))
                return 1;
            g_autofree char *check = g_file_read_link(dest, NULL);
            if (!check || strcmp(old, check) || rename(tmp, dest)) {
                unlink(tmp);
                return 1;
            }
        }
    }
    puts(dest);
    g_auto(GStrv) paths = g_strsplit(g_getenv("PATH") ?: "", ":", -1);
    if (!n && !g_strv_contains((const char *const *)paths, dir))
        puts("export PATH=\"$HOME/.local/bin:$PATH\"");
    return 0;
}
static int lease(const char *name) {
    const char *base = getenv("SIMPLEMD_BLOOD_HOME");
    g_autofree char *folder =
        g_build_filename(base ? base : g_get_user_runtime_dir(), "simplemd-blood-wait", NULL);
    if (g_mkdir_with_parents(folder, 0700))
        return -1;
    int dir = open(folder, O_DIRECTORY | O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    if (dir < 0)
        return -1;
    struct stat st;
    int fd = -1;
    if (!fstat(dir, &st) && st.st_uid == geteuid() && !(st.st_mode & 077))
        fd = openat(dir, name, O_RDWR | O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC | O_CREAT, 0600);
    close(dir);
    if (fd >= 0 && (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_uid != geteuid() || st.st_nlink != 1 ||
                    (st.st_mode & 077))) {
        close(fd);
        return -1;
    }
    return fd;
}
static int reply = -1, stream_slot = -1;
static unsigned waiting_tabs;
static GArray *observed;
static bool reader_child(void) {
    int type;
    socklen_t size = sizeof type;
    const char *marker = getenv("SIMPLEMD_BLOOD_READER_PID");
    return marker && (atoi(marker) == getppid() || getppid() == 1) &&
           !getsockopt(3, SOL_SOCKET, SO_TYPE, &type, &size) && type == SOCK_STREAM;
}
int32_t sm_wait_ticket(const uint8_t *path, size_t n) {
    struct stat st;
    g_autofree char *file = g_strndup((char *)path, n);
    g_autofree char *key = NULL;
    if (!stat(file, &st)) {
        key = g_strdup_printf("%lu-%lu", (unsigned long)st.st_dev, (unsigned long)st.st_ino);
    } else if (errno == ENOENT) {
        if (!lstat(file, &st))
            return -1;
        g_autofree char *dir = g_path_get_dirname(file);
        g_autofree char *base = g_path_get_basename(file);
        if (!dir || !*dir || !base || !*base || stat(dir, &st) || !S_ISDIR(st.st_mode))
            return -1;
        uint64_t h = 14695981039346656037ULL;
        for (const unsigned char *q = (const unsigned char *)base; *q; ++q) {
            h ^= *q;
            h *= 1099511628211ULL;
        }
        key = g_strdup_printf("draft-%lu-%lu-%016llx", (unsigned long)st.st_dev, (unsigned long)st.st_ino,
                              (unsigned long long)h);
    } else {
        return -1;
    }
    int fd = lease(key);
    if (fd < 0)
        return -1;
    if (!reader_child()) {
        if (!observed)
            observed = g_array_new(FALSE, FALSE, sizeof(int));
        g_array_append_val(observed, fd);
        return 1;
    }
    if (flock(fd, LOCK_EX | LOCK_NB)) {
        int error = errno;
        close(fd);
        return error == EWOULDBLOCK ? 0 : -1;
    }
    waiting_tabs++;
    return fd + 1;
}
static void answer(uint8_t status) {
    if (reply < 0)
        return;
    send(reply, &status, 1, MSG_NOSIGNAL);
    close(reply);
    reply = -1;
}
void sm_wait_closed(int32_t ticket) {
    if (ticket == -1) { answer(0); return; } // --wait on stdin has no file lock.
    if (ticket <= 0)
        return;
    close(ticket - 1);
    if (!--waiting_tabs)
        answer(0);
}
void sm_stream_done(uint32_t failed) {
    if (stream_slot < 0)
        return;
    close(stream_slot);
    stream_slot = -1;
    int empty = open("/dev/null", O_RDONLY);
    if (empty > 0) {
        dup2(empty, 0);
        close(empty);
    }
    answer(failed ? 1 : 0);
}
static void stop_caller(int sig) {
    _exit(1);
}
static int spawn_reader(int pair[2], pid_t *pid) {
    g_autofree char *cmd = NULL;
    size_t n;
    if (!g_file_get_contents("/proc/self/cmdline", &cmd, &n, NULL) || !n || cmd[n - 1])
        return 1;
    g_autoptr(GPtrArray) args = g_ptr_array_new();
    for (size_t i = 0; i < n; i += strlen(cmd + i) + 1)
        g_ptr_array_add(args, cmd + i);
    g_ptr_array_add(args, NULL);
    posix_spawn_file_actions_t actions;
    posix_spawnattr_t attr;
    posix_spawn_file_actions_init(&actions);
    posix_spawnattr_init(&attr);
    posix_spawn_file_actions_addclose(&actions, pair[0]);
    posix_spawn_file_actions_adddup2(&actions, pair[1], 3);
    if (pair[1] != 3)
        posix_spawn_file_actions_addclose(&actions, pair[1]);
    if (!getenv("SIMPLEMD_BLOOD_CALLER_TEST")) {
        posix_spawn_file_actions_addopen(&actions, 1, "/dev/null", O_WRONLY, 0);
        posix_spawn_file_actions_addopen(&actions, 2, "/dev/null", O_WRONLY, 0);
    }
    posix_spawnattr_setflags(&attr, POSIX_SPAWN_SETPGROUP);
    posix_spawnattr_setpgroup(&attr, 0);
    g_autofree char *marker = g_strdup_printf("%d", getpid());
    g_auto(GStrv) env = g_environ_setenv(g_get_environ(), "SIMPLEMD_BLOOD_READER_PID", marker, TRUE);
    int error = posix_spawn(pid, "/proc/self/exe", &actions, &attr, (char **)args->pdata, env);
    posix_spawn_file_actions_destroy(&actions);
    posix_spawnattr_destroy(&attr);
    return error;
}
static const int CLI_CONNECT_MS = 15000;
uint32_t sm_cli_client(uint32_t stream, uint32_t partial) {
    if (reader_child()) {
        if (getenv("SIMPLEMD_BLOOD_CALLER_TEST") && getenv("SIMPLEMD_BLOOD_TEST_STALL_READY")) {
            usleep(600000);
            _exit(1);
        }
        reply = 3;
        fcntl(reply, F_SETFD, FD_CLOEXEC);
        if (stream == 1) {
            for (int i = 0; i < 4; i++) {
                char name[16];
                snprintf(name, sizeof name, "stdin-%d", i);
                int fd = lease(name);
                if (fd < 0)
                    break;
                if (!flock(fd, LOCK_EX | LOCK_NB)) {
                    stream_slot = fd;
                    break;
                }
                close(fd);
            }
            if (stream_slot < 0) {
                answer(3);
                return 1;
            }
        }
        uint8_t ready = 2;
        send(reply, &ready, 1, MSG_NOSIGNAL);
        if (partial)
            answer(1);
        return 2;
    }
    int pair[2];
    if (socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, pair))
        return 1;
    signal(SIGINT, stop_caller);
    pid_t pid;
    int error = spawn_reader(pair, &pid);
    close(pair[1]);
    if (error) {
        close(pair[0]);
        return 1;
    }
    struct pollfd poller = {pair[0], POLLIN, 0};
    int timeout_ms = CLI_CONNECT_MS;
    if (getenv("SIMPLEMD_BLOOD_CALLER_TEST") && getenv("SIMPLEMD_BLOOD_TEST_CONNECT_MS")) {
        int v = atoi(getenv("SIMPLEMD_BLOOD_TEST_CONNECT_MS"));
        if (v > 0 && v < CLI_CONNECT_MS) timeout_ms = v;
    }
    uint8_t status = 1;
    if (poll(&poller, 1, timeout_ms) > 0 && read(pair[0], &status, 1) == 1 && status == 2) {
        if (read(pair[0], &status, 1) != 1) {
            int result;
            status = waitpid(pid, &result, 0) == pid && WIFEXITED(result) && !WEXITSTATUS(result) ? 0 : 1;
        }
    }
    close(pair[0]);
    if (!status && observed)
        for (unsigned i = 0; i < observed->len; i++) {
            int fd = g_array_index(observed, int, i);
            if (flock(fd, LOCK_SH))
                return 1;
            close(fd);
        }
    return status;
}
