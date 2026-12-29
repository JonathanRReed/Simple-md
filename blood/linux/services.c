// Linked with unused sections removed, never opens a window.
#include "../app/linux/app.c"
#include <assert.h>
void sm_wake(void) {}
static unsigned notices;
void __wrap_g_dbus_connection_call(GDBusConnection *bus,const char *destination,const char *path,
        const char *interface,const char *method,GVariant *args,const GVariantType *reply,GDBusCallFlags flags,
        int timeout,GCancellable *cancel,GAsyncReadyCallback callback,gpointer data) {
    assert(bus && !strcmp(destination,"org.freedesktop.Notifications"));
    assert(!strcmp(path,"/org/freedesktop/Notifications") && !strcmp(interface,destination));
    assert(!strcmp(method,"Notify") && g_variant_is_of_type(args,G_VARIANT_TYPE("(susssasa{sv}i)")));
    const char *title,*message;
    g_variant_get_child(args,3,"&s",&title);
    g_variant_get_child(args,4,"&s",&message);
    assert(!strcmp(title,APP_NAME) && !strcmp(message,"Hello"));
    notices++;
    g_variant_unref(args);
}
int main(void) {
    char dir[]="/tmp/simplemd-services-XXXXXX";
    assert(mkdtemp(dir));
    assert(!chdir(dir));
    g_setenv("HOME",dir,TRUE);
    g_setenv("XDG_CONFIG_HOME",dir,TRUE);
    g_setenv("XDG_DATA_HOME",dir,TRUE);
    g_unsetenv("SIMPLEMD_BLOOD_EDIT_ONLY");
    g_unsetenv("SIMPLEMD_BLOOD_HOME");
    sm_start(0);
    sm_service_notice((const uint8_t *)"Hello",5);
    assert(notices==1);
    assert(sm_login_item(0)==1 && sm_login_item(2)==2 && sm_login_item(0)==2);
    assert(sm_login_item(1)==1 && !g_file_test("autostart/" DESKTOP_ID,G_FILE_TEST_EXISTS));
    sm_association(1,42);
    Message *reply=g_async_queue_timeout_pop(orders,5000000);
    assert(reply && reply->order.kind==25 && reply->order.host==42);
    assert(g_strstr_len(reply->text,reply->order.len,"md=ok"));
    assert(mime_handler("text/markdown",FALSE)==2);
    assert(g_file_test("applications/" DESKTOP_ID,G_FILE_TEST_EXISTS));
    const uint8_t a[]="/tmp/Three.md",b[]="/tmp/Four.md";
    sm_change_recents(1,a,sizeof a-1);
    sm_change_recents(1,b,sizeof b-1);
    g_autoptr(GBookmarkFile) list=g_bookmark_file_new();
    const char *file="recently-used.xbel";
    assert(g_bookmark_file_load_from_file(list,file,NULL) && g_bookmark_file_get_size(list)==2);
    g_bookmark_file_add_application(list,"file:///tmp/Four.md","Other","other %f");
    assert(g_bookmark_file_to_file(list,file,NULL));
    sm_change_recents(2,a,sizeof a-1);
    assert(g_bookmark_file_load_from_file(list,file,NULL) && g_bookmark_file_get_size(list)==1);
    sm_change_recents(3,NULL,0);
    assert(g_bookmark_file_load_from_file(list,file,NULL) && g_bookmark_file_get_size(list)==1);
    assert(g_bookmark_file_has_application(list,"file:///tmp/Four.md","Other",NULL));
    assert(!g_bookmark_file_has_application(list,"file:///tmp/Four.md",APP_NAME,NULL));
    g_setenv("SIMPLEMD_BLOOD_HOME",dir,TRUE);
    sm_service_notice((const uint8_t *)"Hello",5);
    assert(notices==1 && !sm_login_item(2));
    sm_change_recents(1,a,sizeof a-1);
    assert(g_bookmark_file_load_from_file(list,file,NULL) && g_bookmark_file_get_size(list)==1);
    assert(sm_open_link((const uint8_t *)"file:///etc/passwd", 18) == 0);
    assert(sm_open_link((const uint8_t *)"http:calc", 9) == 0);
    assert(sm_open_link((const uint8_t *)"https://", 8) == 0);
    assert(sm_open_link((const uint8_t *)"https://example.com/\" --x", 25) == 0);
    assert(sm_open_link((const uint8_t *)"mailto:a@b.c\n", 13) == 0);
    assert(sm_open_link((const uint8_t *)"mailto:", 7) == 0);
    puts("Login, Markdown default, shared recent list, notice and private profile passed");
    char *args[]={"rm","-r",dir,NULL};
    return !g_spawn_sync("/",args,NULL,G_SPAWN_SEARCH_PATH,NULL,NULL,NULL,NULL,NULL,NULL);
}
