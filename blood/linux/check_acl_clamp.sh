#!/bin/bash
# Verify Linux smd_metadata clamps mode to 0700 (never widens access) when copying a POSIX ACL fails.
set -euo pipefail

cd "$(dirname "$0")/.."
tmp="$(mktemp -d /tmp/smd-acl-clamp-XXXXXX)"
trap 'rm -rf "$tmp"' EXIT

cat > "$tmp/fail_acl.c" <<'EOF'
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <string.h>
#include <sys/xattr.h>

int fsetxattr(int fd, const char *name, const void *value, size_t size, int flags) {
    static int (*real_fsetxattr)(int, const char *, const void *, size_t, int);
    if (!real_fsetxattr) real_fsetxattr = dlsym(RTLD_NEXT, "fsetxattr");
    if (name && !strcmp(name, "system.posix_acl_access")) {
        errno = ENOTSUP;
        return -1;
    }
    return real_fsetxattr(fd, name, value, size, flags);
}
EOF

cat > "$tmp/driver.c" <<'EOF'
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

typedef struct {
    uint64_t device, inode, size;
    int64_t modified, changed, created;
    uint64_t mode, links, writable;
} Identity;

extern int smd_reader(const char *s, size_t n, int follow, Identity *id, char *target, size_t cap);
extern int smd_create(const char *s, size_t n);
extern int smd_metadata(int fd, const char *s, size_t n, const Identity *expected, char *names, size_t cap);
extern int smd_close(int fd);

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    Identity id;
    char target[4096];
    int rfd = smd_reader(argv[1], strlen(argv[1]), 1, &id, target, sizeof target);
    if (rfd < 0) { fprintf(stderr, "reader failed %d\n", rfd); return 1; }
    smd_close(rfd);
    int dfd = smd_create(argv[2], strlen(argv[2]));
    if (dfd < 0) { fprintf(stderr, "create failed %d\n", dfd); return 1; }
    char names[4096] = {0};
    int flags = smd_metadata(dfd, argv[1], strlen(argv[1]), &id, names, sizeof names);
    struct stat st;
    int sr = fstat(dfd, &st);
    smd_close(dfd);
    if (sr != 0 || flags < 0) { fprintf(stderr, "metadata failed flags=%d\n", flags); return 1; }
    mode_t mode = st.st_mode & 0777;
    if (!(flags & 8) || !(flags & 4) || (mode & 077) != 0) {
        fprintf(stderr, "FAIL acl clamp: flags=0x%x mode=0%o (want ACL|MODE and mode&077==0)\n", flags, mode);
        return 1;
    }
    printf("PASS Linux smd_metadata clamps mode to 0%o when ACL copy fails\n", mode);
    return 0;
}
EOF

clang -shared -fPIC -O2 "$tmp/fail_acl.c" -ldl -o "$tmp/fail_acl.so"
clang -O2 "$tmp/driver.c" pkg/store/native/linux.c -lpthread -o "$tmp/driver"

printf 'hello\n' > "$tmp/src.md"
chmod 644 "$tmp/src.md"
setfacl -m u:nobody:r "$tmp/src.md"

LD_PRELOAD="$tmp/fail_acl.so" "$tmp/driver" "$tmp/src.md" "$tmp/dst.md"
