#include <glib.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <dirent.h>
#include "index.inc"
#include "../shared/search.h"
#include <errno.h>

typedef struct {
    SmOrder order;
    char text[];
} Message;
static GAsyncQueue *orders;
void sm_wake(void);
static void post(unsigned kind, int tag, uint64_t host, const char *path) {
    size_t n = path ? strlen(path) : 0;
    if (n > 8192) return;
    Message *m = g_malloc(sizeof(*m) + n);
    m->order = (SmOrder){kind, tag, host, n};
    if (n) memcpy(m->text, path, n);
    g_async_queue_push(orders, m);
    sm_wake();
}
extern uint64_t sml_xid(uint64_t host);
static void open_local(uint64_t host);
uint32_t sm_take(SmOrder *o, uint8_t *out, size_t cap) {
    Message *m = g_async_queue_try_pop(orders);
    if (!m) return 0;
    if (m->order.kind == UINT32_MAX) {
        // A host slot can be reused while the portal is deciding.
        if (sml_xid(m->order.host) == (uint32_t)m->order.tag)
            open_local(m->order.host);
        g_free(m);
        return 0;
    }
    *o = m->order;
    memcpy(out, m->text, MIN(cap, o->len));
    g_free(m);
    return 1;
}
void sm_probe_pin(uint64_t host, int32_t index, const uint8_t *raw, size_t n) {
    char *p = g_strndup((char *)raw, n);
    struct stat st;
    post(16, index, host,
         !access(p, R_OK) && !stat(p, &st) && S_ISREG(st.st_mode) && st.st_size <= 64 * 1024 * 1024 ? p : NULL);
    g_free(p);
}
static gboolean below(const char *path, const char *root) {
    size_t n = strlen(root);
    return !strncmp(path, root, n) && (!path[n] || path[n] == '/');
}
static gboolean leads_below(const char *path, const char *folder) {
    if (!path || *path != '/') return FALSE;
    if (below(path, folder)) return TRUE;
    // The last folders may be missing. Then the nearest one that exists decides.
    g_autofree char *known = g_strdup(path);
    char real[PATH_MAX];
    while (!realpath(known, real)) {
        if (!known[1]) return FALSE;
        char *parent = g_path_get_dirname(known);
        g_free(known);
        known = parent;
    }
    return below(real, folder);
}
// A marker in the home folder, or above it, must not grant a project root. HOME can be a
// link, and a command can set a HOME other than the account's own folder.
static gboolean holds_home(const char *folder) {
    struct passwd entry, *account = NULL;
    char text[16384];
    return leads_below(g_get_home_dir(), folder) ||
           (!getpwuid_r(getuid(), &entry, text, sizeof text, &account) && account && leads_below(account->pw_dir, folder));
}
uint64_t sm_project(const uint8_t *path, size_t n, uint8_t *out, size_t cap) {
    if (!n || n >= PATH_MAX || *path != '/' || memchr(path, 0, n)) return 0;
    char folder[PATH_MAX];
    memcpy(folder, path, n);
    folder[n] = 0;
    const char *guard = getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
    const char *home = getenv("SIMPLEMD_BLOOD_HOME");
    g_autofree char *parent = home ? g_path_get_dirname(home) : NULL;
    if (!guard) guard = parent;
    dev_t device = 0;
    for (unsigned depth = 0; depth < 32 && strlen(folder) > 1; depth++) {
        struct stat st;
        char real[PATH_MAX];
        if (!realpath(folder, real) || (guard && !below(real, guard)) || holds_home(real) ||
            lstat(folder, &st) || !S_ISDIR(st.st_mode) || (depth && st.st_dev != device))
            break;
        device = st.st_dev;
        for (unsigned i = 0; i < G_N_ELEMENTS(markers); i++) {
            g_autofree char *p = g_build_filename(folder, markers[i], NULL);
            if (lstat(p, &st) || st.st_dev != device || (!S_ISREG(st.st_mode) && !(i == 6 && S_ISDIR(st.st_mode))))
                continue;
            size_t size = strlen(folder);
            if (size + 1 > cap) return 0;
            out[0] = i < 6;
            memcpy(out + 1, folder, size);
            return size + 1;
        }
        *strrchr(folder, '/') = 0;
    }
    return 0;
}
static int sort_names(const void *a, const void *b) {
    g_autofree char *x = g_utf8_casefold(*(char *const *)a, -1);
    g_autofree char *y = g_utf8_casefold(*(char *const *)b, -1);
    int order = strverscmp(x, y);
    return order ? order : strcmp(*(char *const *)a, *(char *const *)b);
}
// Directory walks never block the window. Turn numbers in the Blood
// picker reject late replies. A newer scan stops the previous walk too.
typedef struct {
    uint64_t host;
    int32_t turn, direction;
    gint cancelled;
    char *paths;
} Walk;
static GMutex walk_lock;
static GHashTable *current;
static GThreadPool *walks;

static char *rules_file(int dir, const char *name, size_t max, size_t *len) {
    struct open_how how={.flags=O_NONBLOCK|O_RDONLY|O_CLOEXEC,.resolve=RESOLVE_BENEATH|RESOLVE_NO_SYMLINKS};
    int fd=syscall(SYS_openat2,dir,name,&how,sizeof how);
    if (fd<0) return NULL;
    struct stat st;
    char *data=NULL;
    if (!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_size>0 && (uint64_t)st.st_size<=max) {
        data=malloc(st.st_size+1);
        if (data && read(fd,data,st.st_size)==st.st_size) {
            data[st.st_size]=0;
            *len=st.st_size;
        } else {
            free(data);
            data=NULL;
        }
    }
    close(fd);
    return data;
}
static void gather(GPtrArray *paths, int fd, const char *dir, int depth, int folders, unsigned *left, Walk *walk, ProjectFiles *files, const Ignore *parent, size_t prefix) {
    DIR *d = fdopendir(fd);
    if (!d) {
        close(fd);
        return;
    }
    struct dirent *e;
    struct stat base;
    if (fstat(fd, &base)) {
        closedir(d);
        return;
    }
    size_t len=0;
    Ignore rules={parent, parent ? strlen(dir)+1-prefix : 0, files ? rules_file(fd,".gitignore",65536,&len) : NULL};
    while (*left && !g_atomic_int_get(&walk->cancelled) && (e = readdir(d))) {
        const char *name = e->d_name;
        if (*name == '.' || strchr(name, '\n') || !g_utf8_validate(name, -1, NULL)) continue;
        (*left)--;
        struct stat st;
        if (fstatat(fd, name, &st, AT_SYMLINK_NOFOLLOW) || st.st_dev != base.st_dev) continue;
        g_autofree char *file = g_build_filename(dir, name, NULL);
        if (S_ISDIR(st.st_mode)) {
            if (folders == 1 && strcmp(name, "node_modules") && !g_str_has_suffix(name, ".app"))
                g_ptr_array_add(paths, g_strconcat(file, "/", NULL));
            if (depth && !g_str_has_suffix(name, ".app") && strcmp(name, "node_modules") && strcmp(name, "build") &&
                strcmp(name, "dist") && strcmp(name, "vendor")) {
                int child = openat(fd, name, O_DIRECTORY | O_NOFOLLOW | O_RDONLY | O_CLOEXEC);
                if (child >= 0) gather(paths, child, file, depth - 1, -1, left, walk, files, &rules, prefix);
            }
        } else if (S_ISREG(st.st_mode) || (folders >= 0 && S_ISLNK(st.st_mode))) {
            const char *ext = strrchr(name, '.');
            if (note_extension(ext) && (!files || visible_file(files,&rules,file+prefix)))
                g_ptr_array_add(paths, g_strdup(file));
        }
    }
    free(rules.lines);
    closedir(d);
}
static void siblings(Walk *walk) {
    const uint64_t host = walk->host;
    int turn = walk->turn, direction = walk->direction;
    char *p = walk->paths;
    g_autofree char *dir = direction == 2 || direction == 3 ? g_strdup(p) : g_path_get_dirname(p);
    int fd = open(dir, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return post(15, turn, host, "Could not read this folder.");
    g_autoptr(GPtrArray) names = g_ptr_array_new_with_free_func(g_free);
    unsigned left = scan_limit;
    gather(names, fd, dir, 0, direction == 0 || direction == 3, &left, walk, NULL, NULL, 0);
    if (g_atomic_int_get(&walk->cancelled)) return;
    g_ptr_array_sort(names, sort_names);
    unsigned count = names->len, i = 0;
    while (i < count && sort_names(&names->pdata[i], &p) < 0) i++;
    unsigned listed = i < count && !strcmp(names->pdata[i], p);
    if (direction == 1 || direction == -1) {
        if (count > 300 && ((direction < 0 && !i) || (direction > 0 && i + listed >= count)))
            return post(15, turn, host, "That’s the end of this list.");
        unsigned next = direction > 0 ? i + listed : i + count - 1;
        return post(13, turn, host, count > listed ? names->pdata[next % count] : NULL);
    }
    unsigned start = count > 300 && i > 150 ? MIN(i - 150, count - 300) : 0;
    for (i = start; i < MIN(count, start + 300); i++) post(6, turn, host, names->pdata[i]);
    post(!direction && count > 300 ? 19 : 6, turn, host, NULL);
}
static void nearby(Walk *walk) {
    const uint64_t host = walk->host;
    int turn = walk->turn;
    char *raw = walk->paths;
    g_auto(GStrv) dirs = g_strsplit(raw, "\n", 33);
    g_autoptr(GPtrArray) names = g_ptr_array_new_with_free_func(g_free);
    unsigned left = scan_limit;
    for (int i = 0; dirs[i] && i < scan_roots && left; i++) {
        char *dir = dirs[i];
        uint8_t project[PATH_MAX + 1];
        size_t size = sm_project((uint8_t *)dir, strlen(dir), project, PATH_MAX);
        if (size) {
            project[size] = 0;
            dir = (char *)project + 1;
            post(17, turn, host, dir);
        }
        if (*dir != '/' || !dir[1] || below(g_get_home_dir(), dir)) continue;
        int fd = open(dir, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
        if (fd < 0) continue;
        if (git_files(fd,dir,names,&left,&walk->cancelled)) close(fd);
        else {
            size_t n=0;
            char *data=rules_file(fd,".git/index",8u<<20,&n);
            ProjectFiles files=project_files(data,n);
            gather(names,fd,dir,scan_depth,-1,&left,walk,&files,NULL,strlen(dir)+1);
            release_files(&files);
        }
    }
    if (g_atomic_int_get(&walk->cancelled)) return;
    g_ptr_array_sort(names, sort_names);
    GString *batch = g_string_new(NULL);
    for (unsigned j = 0; j < names->len; j++) {
        char *p = names->pdata[j];
        if (strlen(p) + batch->len >= path_batch) {
            post(7, turn, host, batch->str);
            g_string_truncate(batch, 0);
        }
        g_string_append_printf(batch, "%s\n", p);
    }
    if (batch->len) post(7, turn, host, batch->str);
    g_string_free(batch, TRUE);
    if (walk->direction == INT32_MIN+1 && left) {
        post(18,turn,host,NULL);
        const char *guard=getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
        const char *sample=getenv("SIMPLEMD_BLOOD_TEST_SPOTLIGHT");
        g_ptr_array_set_size(names,0);
        if (guard && sample) {
            g_auto(GStrv) lines=g_strsplit(sample,"\n",20001);
            for (int i=0;lines[i] && left;i++) {
                char *file=lines[i];
                if (!search_candidate(file,guard)) continue;
                struct stat st;
                if (!lstat(file,&st) && S_ISREG(st.st_mode)) {
                    g_ptr_array_add(names,g_strdup(file));
                    left--;
                }
            }
        } else if (!guard && !getenv("SIMPLEMD_BLOOD_HOME")) {
            const char *home=g_get_home_dir();
            int fd=open(home,O_DIRECTORY|O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
            if (fd>=0) gather(names,fd,home,scan_depth,-1,&left,walk,NULL,NULL,0);
        }
        if (g_atomic_int_get(&walk->cancelled)) return;
        g_ptr_array_sort(names,sort_names);
        for (unsigned i=0;i<names->len;i++) post(7,turn,host,names->pdata[i]);
    }
    post(7, turn, host, NULL);
}
static void walk_thread(gpointer data, gpointer ignored) {
    Walk *w = data;
    if (!g_atomic_int_get(&w->cancelled)) {
        if (w->direction <= INT32_MIN+1)
            nearby(w);
        else
            siblings(w);
    }
    g_mutex_lock(&walk_lock);
    if (g_hash_table_lookup(current, (void *)w->host) == w) g_hash_table_remove(current, (void *)w->host);
    g_mutex_unlock(&walk_lock);
    g_free(w->paths);
    g_free(w);
}
void sm_cancel_nearby(uint64_t host) {
    if (!current) return;
    g_mutex_lock(&walk_lock);
    Walk *w = g_hash_table_lookup(current, (void *)host);
    if (w) g_atomic_int_set(&w->cancelled, 1);
    g_mutex_unlock(&walk_lock);
}
void sm_siblings(uint64_t host, int32_t turn, int32_t direction, const uint8_t *path, size_t n) {
    if (!current) current = g_hash_table_new(NULL, NULL);
    if (!walks) walks = g_thread_pool_new(walk_thread, NULL, 2, FALSE, NULL);
    sm_cancel_nearby(host);
    Walk *w = g_new0(Walk, 1);
    *w = (Walk){host, turn, direction, 0, g_strndup((char *)path, n)};
    g_mutex_lock(&walk_lock);
    g_hash_table_insert(current, (void *)host, w);
    g_mutex_unlock(&walk_lock);
    g_thread_pool_push(walks, w, NULL);
}
void sm_nearby(uint64_t host, int32_t turn, uint32_t everywhere, const uint8_t *path, size_t n) {
    sm_siblings(host, turn, INT32_MIN + !!everywhere, path, n);
}
uint64_t sm_file_url(const uint8_t *path, size_t n, uint8_t *out, size_t cap) {
    g_autofree char *p = g_strndup((char *)path, n);
    g_autofree char *url = g_filename_to_uri(p, NULL, NULL);
    if (!url || strlen(url) > cap) return 0;
    n = strlen(url);
    memcpy(out, url, n);
    return n;
}
uint64_t sm_relative(const uint8_t *path, size_t n, uint8_t *out, size_t cap) {
    g_autofree char *p = g_strndup((char *)path, n);
    const char *guard = getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
    for (char *sep = strrchr(p, '/'); sep && sep > p; sep = strrchr(p, '/')) {
        *sep = 0;
        g_autofree char *marker = g_build_filename(p, ".git", NULL);
        struct stat st;
        if (!lstat(marker, &st) && (S_ISREG(st.st_mode) || S_ISDIR(st.st_mode))) {
            size_t start = sep - p + 1;
            if (n - start > cap) return 0;
            memcpy(out, path + start, n - start);
            return n - start;
        }
        if (guard && !strcmp(p, guard)) break;
    }
    return 0;
}
