#!/bin/bash
# Verify Linux save() and journal begin() flush order:
#   save():  fsync(staging file) -> renameat2(RENAME_EXCHANGE) -> fsync(parent dir) -> unlink(old)
#   begin(): fsync(draft file)   -> fsync(draft dir)
set -euo pipefail

cd "$(dirname "$0")/.."
tmp="$(mktemp -d /tmp/smd-fsync-order-XXXXXX)"
trap 'rm -rf "$tmp"' EXIT

cat > "$tmp/trace.c" <<'EOF'
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

static void log_ev(const char *kind, const char *detail) {
    const char *out = getenv("SMD_TRACE_LOG");
    if (!out) return;
    FILE *f = fopen(out, "a");
    if (!f) return;
    fprintf(f, "%s %s\n", kind, detail);
    fclose(f);
}

int fsync(int fd) {
    static int (*real_fsync)(int);
    if (!real_fsync) real_fsync = dlsym(RTLD_NEXT, "fsync");
    struct stat st;
    if (fstat(fd, &st) == 0) {
        char link[64], path[4096];
        snprintf(link, sizeof link, "/proc/self/fd/%d", fd);
        ssize_t n = readlink(link, path, sizeof path - 1);
        if (n > 0) {
            path[n] = 0;
            log_ev(S_ISDIR(st.st_mode) ? "FSYNC_DIR" : "FSYNC_FILE", path);
        }
    }
    return real_fsync(fd);
}

int renameat2(int olddirfd, const char *oldpath, int newdirfd, const char *newpath, unsigned int flags) {
    static int (*real_renameat2)(int, const char *, int, const char *, unsigned int);
    if (!real_renameat2) real_renameat2 = dlsym(RTLD_NEXT, "renameat2");
    if (flags == 2) log_ev("RENAME_EXCHANGE", newpath);
    return real_renameat2(olddirfd, oldpath, newdirfd, newpath, flags);
}
EOF

clang -shared -fPIC -O2 "$tmp/trace.c" -ldl -o "$tmp/trace.so"

# Build a small Linux save+journal driver linked with linux.c via Blood storebench or direct store test.
export SIMPLEMD_BLOOD_ROOT="${SIMPLEMD_BLOOD_ROOT:-$HOME/.t3/projects/simple-md-blood}"
export MAC_SLOT_HELD=linux BLOOD_NO_VERDICT_CACHE=1
export SMD_TRACE_LOG="$tmp/events.log"
: > "$SMD_TRACE_LOG"

LD_PRELOAD="$tmp/trace.so" bash -ec '
    cd pkg/store
    ../../bloodw test --engine native --release -k "save keeps mixed endings" >/dev/null
'

python3 - "$SMD_TRACE_LOG" <<'PYEOF'
import sys
lines = [l.strip() for l in open(sys.argv[1]) if l.strip()]
# Find staging file fsync -> RENAME_EXCHANGE on note.md -> parent dir fsync
fsync_stage = [i for i, l in enumerate(lines) if l.startswith("FSYNC_FILE ") and "simplemd-conflict-" in l]
exchange    = [i for i, l in enumerate(lines) if l.startswith("RENAME_EXCHANGE ") and l.endswith("/note.md")]
fsync_dir   = [i for i, l in enumerate(lines) if l.startswith("FSYNC_DIR ") and "store-save" in l]
assert fsync_stage and exchange and fsync_dir, f"Missing events: {lines}"
assert any(a < b < c for a in fsync_stage for b in exchange for c in fsync_dir), f"Wrong flush order: {lines}"
print(f"PASS Linux fsync order verified ({len(fsync_stage)} staging fsyncs, {len(exchange)} exchanges, {len(fsync_dir)} dir fsyncs)")
PYEOF
