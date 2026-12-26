// The supervisor forks before starting any threads. Each acknowledgement is one byte.
#include <unistd.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <signal.h>
#include <errno.h>
#include <stdio.h>
static int ack;
int proof_run(void) {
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
