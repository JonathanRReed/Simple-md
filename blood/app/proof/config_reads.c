// Pause a selected config read with its inode open while the parent
// replaces the path. Count watches and reads in the same process.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static int matches(const char *path) {
    const char *config=getenv("WATCH_CONFIG");
    return config && !strcmp(path,config);
}
static void record(const char *event) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    fprintf(stderr,"config %s %lld\n",event,(long long)t.tv_sec*1000+t.tv_nsec/1000000);
}
static int refuse(void) {
    record("watch");
    const char *flag=getenv("REFUSE_CONFIG");
    if (!flag || access(flag,F_OK)) return 0;
    errno=ENOSPC;
    return 1;
}
#ifdef __APPLE__
static int watch_open(const char *path,int flags,...) {
    va_list args;
    va_start(args,flags);
    int mode=flags&O_CREAT?va_arg(args,int):0;
    va_end(args);
    if ((flags&O_EVTONLY) && matches(path) && refuse()) return -1;
    return open(path,flags,mode);
}
#define WATCH_READ config_read
#define REAL_READ pread
#else
#include <dlfcn.h>
#include <sys/inotify.h>
#define WATCH_READ pread
#define REAL_READ ((ssize_t (*)(int,void *,size_t,off_t))dlsym(RTLD_NEXT,"pread"))
int inotify_add_watch(int fd,const char *path,uint32_t mask) {
    if (matches(path) && refuse()) return -1;
    return ((int (*)(int,const char *,uint32_t))dlsym(RTLD_NEXT,"inotify_add_watch"))(fd,path,mask);
}
#endif

ssize_t WATCH_READ(int fd,void *buf,size_t n,off_t offset) {
    ssize_t got=REAL_READ(fd,buf,n,offset);
    if (offset || got<=0) return got;
    char path[4096];
#ifdef __APPLE__
    if (fcntl(fd,F_GETPATH,path)) return got;
#else
    char link[64];
    snprintf(link,sizeof link,"/proc/self/fd/%d",fd);
    ssize_t length=readlink(link,path,sizeof path-1);
    if (length<0) return got;
    path[length]=0;
#endif
    if (matches(path)) {
        static int reads;
        record("read");
        const char *hold=getenv("HOLD_CONFIG");
        if (hold && ++reads==atoi(hold)) {
            char go;
            if (read(STDIN_FILENO,&go,1)!=1) _exit(91);
        }
    }
    return got;
}
#ifdef __APPLE__
__attribute__((used,section("__DATA,__interpose"))) static const struct {const void *with,*old;} swaps[]={
    {watch_open,open},{config_read,pread}
};
#endif
