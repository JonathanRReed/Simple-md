#include <sys/mount.h>

// Return -1 only for a target that is not there, -2 for one we did not look at.
// Walk below the open document only. No symlink, device, FIFO or mount crossing below its folder.
// The folder itself may be a link: the user opened it, not the document.
int64_t sm_local_target(const uint8_t *base, size_t n, const uint8_t *path, size_t m,
                        uint8_t *out, size_t cap) {
    if (n < 2 || n >= PATH_MAX || base[0] != '/' || !m || m >= PATH_MAX || path[0] == '/' ||
        memchr(base,0,n) || memchr(path,0,m)) return -2;
    char root[PATH_MAX], name[PATH_MAX];
    memcpy(root,base,n); root[n] = 0;
    memcpy(name,path,m); name[m] = 0;
    int flags = O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK;
    int fd = open(root,O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_DIRECTORY);
    if (fd < 0) return -2;
    int64_t result = -2;
    struct statfs fs;
    struct stat dir, st;
    if (fstatfs(fd,&fs) || !(fs.f_flags & MNT_LOCAL) || fstat(fd,&dir)) goto done;
    char *tail = name, *part;
    while ((part = strsep(&tail,"/"))) {
        if (!*part || !strcmp(part,"..")) goto done;
        if (!strcmp(part,".") && tail) continue;
        if (fstatat(fd,part,&st,AT_SYMLINK_NOFOLLOW)) {
            if (errno == ENOENT || errno == ENOTDIR) result = -1;
            goto done;
        }
        if (st.st_dev != dir.st_dev ||
            (tail ? !S_ISDIR(st.st_mode) : !S_ISREG(st.st_mode))) goto done;
        if (!tail && !cap) { result = 0; goto done; }
        int next = openat(fd,part,flags | (tail ? O_DIRECTORY : 0));
        if (next < 0) goto done;
        close(fd);
        fd = next;
        struct stat current;
        if (fstat(fd,&current) || current.st_dev != dir.st_dev || current.st_ino != st.st_ino) goto done;
    }
    if (st.st_size < 0 || (uint64_t)st.st_size >= cap || st.st_nlink != 1) goto done;
    size_t used = 0;
    while (used < cap) {
        ssize_t got = read(fd,out+used,cap-used);
        if (got < 0) goto done;
        if (!got) { if ((off_t)used == st.st_size) result = (int64_t)used; break; }
        used += (size_t)got;
    }
done:
    close(fd);
    return result;
}
