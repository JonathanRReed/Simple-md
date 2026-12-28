#define _GNU_SOURCE
#include <assert.h>
#include <glib.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "../app/linux/index.inc"
static gpointer cancel(gpointer flag) {
    g_usleep(100000);
    g_atomic_int_set((gint *)flag, 1);
    return NULL;
}
int main(void) {
    gint stopped = 0;
    char *read_file[] = {"/bin/cat", "full", NULL};
    GByteArray *bytes = index_output(".", read_file, &stopped);
    assert(bytes && bytes->len == (8u << 20));
    g_byte_array_unref(bytes);
    read_file[1] = "over";
    assert(!index_output(".", read_file, &stopped));
    char *slow[] = {"/bin/sleep", "20", NULL};
    gint64 start = g_get_monotonic_time();
    assert(!index_output(".", slow, &stopped));
    gint64 elapsed = g_get_monotonic_time() - start;
    assert(elapsed >= 9900000 && elapsed < 12000000);
    GThread *thread = g_thread_new("cancel", cancel, &stopped);
    assert(!index_output(".", slow, &stopped));
    g_thread_join(thread);
    assert(g_get_monotonic_time() - start - elapsed < 2000000);
    assert(waitpid(-1, NULL, WNOHANG) == -1 && errno == ECHILD);
}
