#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

static int64_t git_mono_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000LL + (int64_t)(t.tv_nsec / 1000000LL);
}

static int copy_cstr(char *dst, size_t cap, const char *s, size_t n) {
    if (!s || !n || n >= cap || memchr(s, 0, n)) return 0;
    memcpy(dst, s, n);
    dst[n] = 0;
    return 1;
}

int64_t smd_realpath(const char *s, size_t n, char *out, size_t cap) {
    char p[PATH_MAX], resolved[PATH_MAX];
    if (!copy_cstr(p, sizeof p, s, n)) return -8;
    if (!realpath(p, resolved)) return -1;
    size_t len = strlen(resolved);
    if (len > cap) return -8;
    memcpy(out, resolved, len);
    return (int64_t)len;
}

int64_t smd_stat_stamp(const char *s, size_t n, char *out, size_t cap) {
    char p[PATH_MAX];
    struct stat st;
    if (!copy_cstr(p, sizeof p, s, n)) return -8;
    if (stat(p, &st)) return errno == ENOENT || errno == ENOTDIR ? 0 : -1;
#ifdef __APPLE__
    int64_t mns = (int64_t)st.st_mtimespec.tv_sec * 1000000000LL + st.st_mtimespec.tv_nsec;
    int64_t cns = (int64_t)st.st_ctimespec.tv_sec * 1000000000LL + st.st_ctimespec.tv_nsec;
#else
    int64_t mns = (int64_t)st.st_mtim.tv_sec * 1000000000LL + st.st_mtim.tv_nsec;
    int64_t cns = (int64_t)st.st_ctim.tv_sec * 1000000000LL + st.st_ctim.tv_nsec;
#endif
    int written = snprintf(out, cap, "%llu:%llu:%u:%lld:%lld:%lld",
        (unsigned long long)st.st_dev, (unsigned long long)st.st_ino,
        (unsigned)st.st_uid, (long long)st.st_size, (long long)mns, (long long)cns);
    if (written < 0 || (size_t)written >= cap) return -8;
    return (int64_t)written;
}

// Resolve `"git"` strictly to trusted absolute system binaries (never PATH or cwd, never Apple's CLT GUI stub).
// Explicit absolute paths (e.g. test harnesses) are accepted as-is; any other relative name is refused.
static int resolve_git_bin(const char *prog, char *out, size_t cap) {
    if (prog[0] == '/') {
        size_t n = strlen(prog);
        if (n >= cap) return -8;
        memcpy(out, prog, n + 1);
        return 0;
    }
    if (strcmp(prog, "git") != 0) return -8;
#ifdef __APPLE__
    static const char *const candidates[] = {
        "/Library/Developer/CommandLineTools/usr/bin/git",
        "/Applications/Xcode.app/Contents/Developer/usr/bin/git",
    };
#else
    static const char *const candidates[] = {
        "/usr/bin/git",
        "/usr/local/bin/git",
    };
#endif
    for (size_t i = 0; i < sizeof(candidates) / sizeof(candidates[0]); ++i) {
        if (access(candidates[i], X_OK) == 0) {
            size_t n = strlen(candidates[i]);
            if (n >= cap) return -8;
            memcpy(out, candidates[i], n + 1);
            return 0;
        }
    }
    return -1;
}

// Run git (no shell, minimal env, mandatory no-fetch/no-hook/no-ext-diff flags, strict timeout and output cap).
// `args_nul` is NUL-delimited caller arguments (total `args_len` bytes).
// Returns: >=0 stdout length on exit 0; -1 exec ENOENT; -6 timeout; -12 overflow; -20 nonzero exit (stderr in err_out).
int64_t smd_git_run(
    const char *prog, size_t prog_n,
    const char *cwd, size_t cwd_n,
    const char *args_nul, size_t args_len,
    uint64_t timeout_ms, uint64_t max_bytes,
    char *out, size_t out_cap,
    char *err_out, size_t err_cap, uint64_t *err_len_out
) {
    char prog_buf[PATH_MAX], exec_buf[PATH_MAX], cwd_buf[PATH_MAX];
    if (err_len_out) *err_len_out = 0;
    if ((!out && out_cap) || (!err_out && err_cap) || (!args_nul && args_len)) return -8;
    if (!copy_cstr(prog_buf, sizeof prog_buf, prog, prog_n)) return -8;
    if (!copy_cstr(cwd_buf, sizeof cwd_buf, cwd, cwd_n)) return -8;
    int bin_rc = resolve_git_bin(prog_buf, exec_buf, sizeof exec_buf);
    if (bin_rc < 0) return bin_rc;
    if (max_bytes > out_cap) max_bytes = out_cap;

    // Parse NUL-delimited caller args (up to 32; refuse truncation).
    const char *extra[32];
    size_t extra_n = 0;
    char *args_copy = NULL;
    if (args_len > 0) {
        args_copy = malloc(args_len + 1);
        if (!args_copy) return -9;
        memcpy(args_copy, args_nul, args_len);
        args_copy[args_len] = 0;
        size_t i = 0;
        while (i < args_len) {
            if (extra_n >= 32) { free(args_copy); return -8; }
            extra[extra_n++] = args_copy + i;
            size_t step = strnlen(args_copy + i, args_len - i);
            i += step + 1;
        }
    }

    const char *fixed[] = {
        exec_buf,
        "--no-pager",
        "--no-lazy-fetch",
        "-c", "safe.bareRepository=explicit",
        "-c", "core.fsmonitor=false",
        "-c", "core.hooksPath=/dev/null",
        "-c", "protocol.allow=never",
        "-c", "core.attributesFile=/dev/null",
        "-c", "diff.external=",
        "-c", "core.pager=cat",
        "-c", "core.sshCommand=/usr/bin/false",
        "-c", "core.gitProxy=none",
        "-c", "credential.helper=",
        "-c", "core.editor=/usr/bin/false",
        "-c", "core.askPass=/usr/bin/false",
        "-c", "gc.auto=0",
        "-c", "maintenance.auto=false",
    };
    size_t fixed_n = sizeof(fixed) / sizeof(fixed[0]);
    char *argv[64];
    size_t argc = 0;
    for (size_t i = 0; i < fixed_n; ++i) argv[argc++] = (char *)fixed[i];
    for (size_t i = 0; i < extra_n; ++i) argv[argc++] = (char *)extra[i];
    argv[argc] = NULL;

    // Build minimal sanitized environment (fixed PATH & HOME, optional LANG/LC_* + mandatory hardening).
    char *envp[64];
    size_t envc = 0;
    if (environ) {
        for (char **e = environ; *e && envc < 32; ++e) {
            if (!strncmp(*e, "LANG=", 5) || !strncmp(*e, "LC_", 3)) {
                envp[envc++] = *e;
            }
        }
    }
    envp[envc++] = "PATH=/usr/bin:/bin";
    envp[envc++] = "HOME=/var/empty";
    envp[envc++] = "GIT_NO_LAZY_FETCH=1";
    envp[envc++] = "GIT_ALLOW_PROTOCOL=";
    envp[envc++] = "GIT_NO_REPLACE_OBJECTS=1";
    envp[envc++] = "GIT_TERMINAL_PROMPT=0";
    envp[envc++] = "GIT_OPTIONAL_LOCKS=0";
    envp[envc++] = "GIT_CONFIG_NOSYSTEM=1";
    envp[envc++] = "GIT_CONFIG_GLOBAL=/dev/null";
    envp[envc++] = "GIT_ATTR_NOSYSTEM=1";
    envp[envc] = NULL;

    int out_p[2] = {-1, -1}, err_p[2] = {-1, -1}, exec_p[2] = {-1, -1};
    if (pipe(out_p) || pipe(err_p) || pipe(exec_p)) {
        if (out_p[0] >= 0) { close(out_p[0]); close(out_p[1]); }
        if (err_p[0] >= 0) { close(err_p[0]); close(err_p[1]); }
        if (exec_p[0] >= 0) { close(exec_p[0]); close(exec_p[1]); }
        free(args_copy);
        return -9;
    }
    fcntl(exec_p[1], F_SETFD, FD_CLOEXEC);
    fcntl(out_p[0], F_SETFD, FD_CLOEXEC);
    fcntl(out_p[1], F_SETFD, FD_CLOEXEC);
    fcntl(err_p[0], F_SETFD, FD_CLOEXEC);
    fcntl(err_p[1], F_SETFD, FD_CLOEXEC);
    fcntl(exec_p[0], F_SETFD, FD_CLOEXEC);

    pid_t pid = fork();
    if (pid < 0) {
        close(out_p[0]); close(out_p[1]);
        close(err_p[0]); close(err_p[1]);
        close(exec_p[0]); close(exec_p[1]);
        free(args_copy);
        return -9;
    }
    if (pid == 0) {
        setpgid(0, 0);
        int devnull = open("/dev/null", O_RDONLY);
        if (devnull >= 0) { dup2(devnull, STDIN_FILENO); close(devnull); }
        dup2(out_p[1], STDOUT_FILENO);
        dup2(err_p[1], STDERR_FILENO);
        close(out_p[0]); close(out_p[1]);
        close(err_p[0]); close(err_p[1]);
        close(exec_p[0]);
        if (chdir(cwd_buf) != 0) {
            int e = errno;
            ssize_t ignored = write(exec_p[1], &e, sizeof e);
            (void)ignored;
            _exit(127);
        }
        // Apply sanitized environment directly via environ before execv (absolute path, no PATH search, no shell).
        environ = envp;
        execv(exec_buf, argv);
        int e = errno;
        ssize_t ignored = write(exec_p[1], &e, sizeof e);
        (void)ignored;
        _exit(127);
    }

    close(out_p[1]);
    close(err_p[1]);
    close(exec_p[1]);

    int exec_err = 0;
    ssize_t en = read(exec_p[0], &exec_err, sizeof exec_err);
    close(exec_p[0]);
    if (en == (ssize_t)sizeof exec_err) {
        close(out_p[0]);
        close(err_p[0]);
        int st = 0;
        waitpid(pid, &st, 0);
        free(args_copy);
        return exec_err == ENOENT ? -1 : -9;
    }

    fcntl(out_p[0], F_SETFL, O_NONBLOCK);
    fcntl(err_p[0], F_SETFL, O_NONBLOCK);

    int64_t deadline = git_mono_ms() + (int64_t)(timeout_ms ? timeout_ms : 2000);
    size_t out_n = 0, err_n = 0;
    int out_open = 1, err_open = 1;
    int timed_out = 0, overflow = 0;
    char discard[1024];

    while (out_open || err_open) {
        int64_t rem = deadline - git_mono_ms();
        if (rem <= 0) { timed_out = 1; break; }
        struct pollfd fds[2];
        nfds_t nfds = 0;
        int out_idx = -1, err_idx = -1;
        if (out_open) { out_idx = (int)nfds; fds[nfds].fd = out_p[0]; fds[nfds].events = POLLIN; nfds++; }
        if (err_open) { err_idx = (int)nfds; fds[nfds].fd = err_p[0]; fds[nfds].events = POLLIN; nfds++; }
        int pr = poll(fds, nfds, rem > 50 ? 50 : (int)rem);
        if (pr < 0 && errno == EINTR) continue;
        if (pr < 0) break;
        if (out_idx >= 0 && (fds[out_idx].revents & (POLLIN | POLLHUP | POLLERR))) {
            for (;;) {
                char *dst = out_n < max_bytes ? out + out_n : discard;
                size_t want = out_n < max_bytes ? max_bytes - out_n : sizeof discard;
                ssize_t nr = read(out_p[0], dst, want);
                if (nr > 0) {
                    if (out_n + (size_t)nr > max_bytes || dst == discard) {
                        overflow = 1;
                        out_open = 0;
                        break;
                    }
                    out_n += (size_t)nr;
                } else if (nr == 0) { out_open = 0; break; }
                else if (errno == EINTR) continue;
                else break;
            }
            if (overflow) break;
        }
        if (err_idx >= 0 && (fds[err_idx].revents & (POLLIN | POLLHUP | POLLERR))) {
            for (;;) {
                char *dst = err_n < err_cap ? err_out + err_n : discard;
                size_t want = err_n < err_cap ? err_cap - err_n : sizeof discard;
                ssize_t nr = read(err_p[0], dst, want);
                if (nr > 0) {
                    if (dst != discard) err_n += (size_t)nr;
                } else if (nr == 0) { err_open = 0; break; }
                else if (errno == EINTR) continue;
                else break;
            }
        }
    }

    close(out_p[0]);
    close(err_p[0]);
    int status = 0;
    int reaped = 0;
    if (!timed_out && !overflow) {
        for (;;) {
            pid_t w = waitpid(pid, &status, WNOHANG);
            if (w == pid) { reaped = 1; break; }
            if (w < 0 && errno != EINTR) { reaped = 1; break; }
            int64_t rem = deadline - git_mono_ms();
            if (rem <= 0) { timed_out = 1; break; }
            struct timespec ts = { 0, (long)((rem < 5 ? rem : 5) * 1000000LL) };
            nanosleep(&ts, NULL);
        }
    }
    if (timed_out || overflow) {
        kill(-pid, SIGKILL);
        kill(pid, SIGKILL);
    }
    if (!reaped) {
        while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {}
    }
    free(args_copy);
    if (err_len_out) *err_len_out = (uint64_t)err_n;
    if (timed_out) return -6;
    if (overflow) return -12;
    if (WIFEXITED(status) && WEXITSTATUS(status) == 0) return (int64_t)out_n;
    return -20;
}
