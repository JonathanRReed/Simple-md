// The supervisor forks before starting any threads. Each acknowledgement is one byte.
#include <unistd.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <signal.h>
#include <errno.h>
#include <stdio.h>
static int ack;
int proof_run(const char *root, size_t len) {
    (void)root; (void)len;
    int p[2], status;
    if (pipe(p)) abort();
    pid_t pid = fork();
    if (pid < 0) abort();
    if (!pid) {
        close(p[0]);
        ack = p[1];
        return -1;
    }
    close(p[1]);
    char b[128];
    int count = 0;
    unsigned stop = 1 + arc4random_uniform(32);
    while (count < stop) {
        ssize_t n = read(p[0], b, sizeof b);
        if (n <= 0) abort();
        count += n;
    }
    usleep(arc4random_uniform(1800));
    if (kill(pid, SIGKILL) || waitpid(pid,&status,0)!=pid ||
        !WIFSIGNALED(status) || WTERMSIG(status)!=SIGKILL) abort();
    ssize_t n;
    while ((n=read(p[0],b,sizeof b))>0) count += n;
    close(p[0]);
    return count;
}
void proof_ack(void) { if (write(ack,".",1)!=1) _exit(42); }
void proof_done(void) { pause(); _exit(43); }

#include <fcntl.h>
#include <string.h>
#include <limits.h>
int proof_plain(const char *a,size_t n,const char *b,size_t m,const char *data,size_t len) {
    char x[PATH_MAX], y[PATH_MAX];
    if (n>=PATH_MAX || m>=PATH_MAX) abort();
    memcpy(x,a,n); x[n]=0;
    memcpy(y,b,m); y[m]=0;
    int fd=open(x,O_WRONLY|O_CREAT|O_EXCL,0600);
    if (fd<0 || write(fd,data,len)!=(ssize_t)len || fcntl(fd,F_FULLFSYNC) ||
        close(fd) || rename(x,y)) return -1;
    return 0;
}

void proof_step(void) { if (getchar() != '.') _exit(44); }
void proof_signal(void) { if (write(STDOUT_FILENO, ".", 1) != 1) _exit(45); }

// An open file never stops a save here.
int proof_hold(const char *path, size_t n, int doomed) { (void)path; (void)n; (void)doomed; return -1; }
