// A reader owns each transfer until it forgets the picture. Decode through
// the same bounded descriptor path as local images, without a base URL.
#include <curl/curl.h>
#include "optional.h"
#define TRANSFER_API(F) F(curl_easy_cleanup) F(curl_easy_getinfo) F(curl_easy_init) F(curl_easy_perform) F(curl_easy_setopt) F(curl_multi_add_handle) F(curl_multi_cleanup) F(curl_multi_info_read) F(curl_multi_init) F(curl_multi_perform) F(curl_multi_poll) F(curl_multi_remove_handle) F(curl_slist_append) F(curl_slist_free_all)
SERVICE(transfer,"libcurl.so.4",TRANSFER_API)

#include <arpa/inet.h>
#include <ifaddrs.h>
#include <sys/mman.h>
typedef struct {
    char *url;
    int fd, cancelled, refs;
    unsigned state, size;
    gboolean blocked, test, full;
} Download;
static GMutex downloads_lock;
static GHashTable *downloads;
static unsigned pending, held_bytes;
static uint64_t sequence;
static void release_download(Download *d) {
    if (--d->refs)
        return;
    if (d->fd >= 0)
        close(d->fd);
    held_bytes -= d->size;
    g_free(d->url);
    g_free(d);
}
static bool on_link(const struct sockaddr *peer, const struct ifaddrs *list) {
    size_t offset = peer->sa_family == AF_INET ? offsetof(struct sockaddr_in, sin_addr)
                                               : offsetof(struct sockaddr_in6, sin6_addr);
    size_t len = peer->sa_family == AF_INET ? 4 : 16;
    const uint8_t *a = (const uint8_t *)peer + offset;
    for (const struct ifaddrs *i = list; i; i = i->ifa_next) {
        if (!i->ifa_addr || i->ifa_addr->sa_family != peer->sa_family)
            continue;
        const uint8_t *b = (const uint8_t *)i->ifa_addr + offset;
        if (!memcmp(a, b, len))
            return true;
        if (!i->ifa_netmask || i->ifa_netmask->sa_family != peer->sa_family)
            continue;
        const uint8_t *mask = (const uint8_t *)i->ifa_netmask + offset;
        unsigned diff = 0, bits = 0;
        for (size_t j = 0; j < len; j++) {
            diff |= (a[j] ^ b[j]) & mask[j];
            bits |= mask[j];
        }
        if (bits && !diff)
            return true;
    }
    return false;
}
static bool public_address(const struct sockaddr *sa) {
    if (sa->sa_family == AF_INET) {
        unsigned a = ntohl(((const struct sockaddr_in *)sa)->sin_addr.s_addr);
        if (!(a >> 24) || a >> 24 == 10 || a >> 24 == 127 || a >> 22 == 0x191 || a >> 16 == 0xa9fe ||
            a >> 20 == 0xac1 || a >> 16 == 0xc0a8 || a >> 16 == 0xc000 || a >> 15 == 0x18c24 ||
            a >> 24 >= 224)
            return false;
    } else if (sa->sa_family == AF_INET6) {
        const uint8_t *a = ((const struct sockaddr_in6 *)sa)->sin6_addr.s6_addr;
        if ((a[0] & 0xe0) != 0x20 || (a[0] == 0x20 && (a[1] == 2 || (a[1] == 1 && !a[2]))))
            return false;
    } else
        return false;
    struct ifaddrs *list;
    if (getifaddrs(&list))
        return false;
    bool ok = !on_link(sa, list);
    freeifaddrs(list);
    return ok;
}
static curl_socket_t picture_socket(void *ctx, curlsocktype kind, struct curl_sockaddr *addr) {
    Download *d = ctx;
    if (!d->test && !public_address(&addr->addr)) {
        d->blocked = true;
        return CURL_SOCKET_BAD;
    }
    return socket(addr->family, addr->socktype | SOCK_CLOEXEC, addr->protocol);
}
static size_t picture_write(char *s, size_t width, size_t count, void *ctx) {
    Download *d = ctx;
    size_t len = width * count;
    g_mutex_lock(&downloads_lock);
    if (len > 20000000 - d->size || len > 64 * 1024 * 1024 - held_bytes)
        d->full = true;
    else {
        held_bytes += len;
        d->size += len;
    }
    g_mutex_unlock(&downloads_lock);
    if (d->full || g_atomic_int_get(&d->cancelled))
        return 0;
    return write(d->fd, s, len) == (ssize_t)len ? len : 0;
}
static int fetch(Download *d) {
    gint64 end = g_get_monotonic_time() + 15000000;
    const char *port = getenv("SIMPLEMD_BLOOD_TEST_PICTURE_PORT");
    const char *cert = getenv("SIMPLEMD_BLOOD_TEST_PICTURE_CERT");
    for (int hop = 0; hop <= 5; hop++) {
        g_autoptr(GUri) uri = g_uri_parse(d->url, G_URI_FLAGS_ENCODED, NULL);
        if (!uri || g_ascii_strcasecmp(g_uri_get_scheme(uri), "https") || g_uri_get_userinfo(uri))
            return 2;
        const char *host = g_uri_get_host(uri);
        if (!host || (!strchr(host, '.') && !strchr(host, ':')) || strchr(host, '%') ||
            g_str_has_suffix(host, ".local") || g_str_has_suffix(host, ".local."))
            return 2;
        d->test = offscreen && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && cert && port &&
                  !strcmp(host, "127.0.0.1") && g_uri_get_port(uri) == atoi(port);
        if (offscreen && !d->test)
            return 2;
        if (hop) {
            g_mutex_lock(&downloads_lock);
            held_bytes -= d->size;
            d->size = 0;
            g_mutex_unlock(&downloads_lock);
            if (ftruncate(d->fd, 0) || lseek(d->fd, 0, SEEK_SET) < 0)
                return 5;
        }
        CURL *curl = transfer.curl_easy_init();
        if (!curl)
            return 5;
        if (d->test) {
            g_autofree char *pem =
                g_strdup_printf("-----BEGIN CERTIFICATE-----\n%s\n-----END CERTIFICATE-----\n", cert);
            struct curl_blob ca = {pem, strlen(pem), CURL_BLOB_COPY};
            transfer.curl_easy_setopt(curl, CURLOPT_CAINFO_BLOB, &ca);
        }
        struct curl_slist *headers = transfer.curl_slist_append(NULL, "Accept-Language: *");
        headers = transfer.curl_slist_append(headers, "Connection: close");
        transfer.curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
        transfer.curl_easy_setopt(curl, CURLOPT_USERAGENT, "ImageReader/1");
        transfer.curl_easy_setopt(curl, CURLOPT_URL, d->url);
        transfer.curl_easy_setopt(curl, CURLOPT_PROXY, "");
        transfer.curl_easy_setopt(curl, CURLOPT_PROTOCOLS_STR, "https");
        transfer.curl_easy_setopt(curl, CURLOPT_DISALLOW_USERNAME_IN_URL, 1L);
        transfer.curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
        transfer.curl_easy_setopt(curl, CURLOPT_OPENSOCKETFUNCTION, picture_socket);
        transfer.curl_easy_setopt(curl, CURLOPT_OPENSOCKETDATA, d);
        transfer.curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, picture_write);
        transfer.curl_easy_setopt(curl, CURLOPT_WRITEDATA, d);
        transfer.curl_easy_setopt(curl, CURLOPT_MAXFILESIZE_LARGE, (curl_off_t)20000000);
        CURLM *multi = transfer.curl_multi_init();
        transfer.curl_multi_add_handle(multi, curl);
        int running = 1;
        while (running && !g_atomic_int_get(&d->cancelled) && g_get_monotonic_time() < end) {
            if (transfer.curl_multi_perform(multi, &running) != CURLM_OK)
                break;
            if (running)
                transfer.curl_multi_poll(multi, NULL, 0, 50, NULL);
        }
        int remaining;
        CURLMsg *msg = transfer.curl_multi_info_read(multi, &remaining);
        CURLcode code = msg ? msg->data.result : CURLE_OPERATION_TIMEDOUT;
        long status = 0;
        char *redirect = NULL, *mime = NULL;
        transfer.curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &status);
        transfer.curl_easy_getinfo(curl, CURLINFO_REDIRECT_URL, &redirect);
        transfer.curl_easy_getinfo(curl, CURLINFO_CONTENT_TYPE, &mime);
        gboolean svg = mime && g_str_has_prefix(mime, "image/svg+xml");
        g_autofree char *next = g_strdup(redirect);
        transfer.curl_multi_remove_handle(multi, curl);
        transfer.curl_multi_cleanup(multi);
        transfer.curl_easy_cleanup(curl);
        transfer.curl_slist_free_all(headers);
        if (d->blocked)
            return 2;
        if (code == CURLE_OPERATION_TIMEDOUT)
            return 6;
        if (code == CURLE_FILESIZE_EXCEEDED || d->full || (svg && d->size >= 8u << 20))
            return 4;
        if (code != CURLE_OK)
            return 5;
        if (next && strlen(next) <= 8192) {
            g_free(d->url);
            d->url = g_steal_pointer(&next);
            continue;
        }
        if (status != 200)
            return 5;
        if (lseek(d->fd, 0, SEEK_SET) < 0)
            return 7;
        g_autoptr(GdkPixbufLoader) loader = gdk_pixbuf_loader_new();
        gdk_pixbuf_loader_set_size(loader, 1, 1);
        uint8_t buf[8192];
        ssize_t got;
        while ((got = read(d->fd, buf, sizeof buf)) > 0 && gdk_pixbuf_loader_write(loader, buf, got, NULL)) {
        }
        if (!gdk_pixbuf_loader_close(loader, NULL) || got || !gdk_pixbuf_loader_get_pixbuf(loader))
            return 7;
        g_autofree char *type = gdk_pixbuf_format_get_name(gdk_pixbuf_loader_get_format(loader));
        const char *formats[] = {"png", "jpeg", "gif", "webp", "tiff", NULL};
        return g_strv_contains(formats, type) || (svg && !strcmp(type, "svg")) ? 1 : 7;
    }
    return 3;
}
static gpointer download_image(gpointer ctx) {
    Download *d = ctx;
    int state = fetch(d);
    g_mutex_lock(&downloads_lock);
    d->state = state;
    if (state != 1) {
        held_bytes -= d->size;
        d->size = 0;
        close(d->fd);
        d->fd = -1;
    }
    pending--;
    release_download(d);
    g_mutex_unlock(&downloads_lock);
    sm_wake();
    return NULL;
}
uint64_t sm_picture_start(const uint8_t *raw, size_t n) {
    if (!load_transfer()) return 0;
    if (!n || n > 8192 || memchr(raw, 0, n))
        return 0;
    g_mutex_lock(&downloads_lock);
    if (!downloads)
        downloads = g_hash_table_new(NULL, NULL);
    int fd = pending < 6 ? memfd_create("simplemd-picture", MFD_CLOEXEC) : -1;
    if (fd < 0) {
        g_mutex_unlock(&downloads_lock);
        return 0;
    }
    Download *d = g_new0(Download, 1);
    d->fd = fd;
    d->refs = 2;
    d->url = g_strndup((char *)raw, n);
    uint64_t id = ++sequence;
    g_hash_table_insert(downloads, (void *)id, d);
    pending++;
    g_mutex_unlock(&downloads_lock);
    g_thread_unref(g_thread_new("picture", download_image, d));
    return id;
}
uint32_t sm_picture_state(uint64_t token, uint32_t remove) {
    g_mutex_lock(&downloads_lock);
    Download *d = downloads ? g_hash_table_lookup(downloads, (void *)token) : NULL;
    unsigned state = d ? d->state : 8;
    if (remove && d) {
        g_atomic_int_set(&d->cancelled, 1);
        g_hash_table_remove(downloads, (void *)token);
        release_download(d);
    }
    g_mutex_unlock(&downloads_lock);
    return state;
}
int sm_picture_fd(uint64_t id) {
    g_mutex_lock(&downloads_lock);
    Download *d = downloads ? g_hash_table_lookup(downloads, (void *)id) : NULL;
    int fd = -1;
    if (d && d->state == 1) {
        char name[64];
        snprintf(name, sizeof name, "/proc/self/fd/%d", d->fd);
        fd = open(name, O_RDONLY | O_CLOEXEC);
    }
    g_mutex_unlock(&downloads_lock);
    return fd;
}
