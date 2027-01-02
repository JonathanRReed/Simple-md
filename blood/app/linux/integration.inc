// Desktop services run only for a normal launch. The drive has its own in-memory services.
#define DESKTOP_ID "com.jonathanrreed.simplemd-blood.desktop"
#define APP_NAME "SimpleMD"
#define APP_KEY "SimpleMD Blood"  // in the shared recent list, where the plain name may be another app's
static gboolean user_desktop(void) {
    return !offscreen && !getenv("SIMPLEMD_BLOOD_HOME") && !getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
}
static char *desktop_command(const char *args) {
    g_autofree char *exe=g_file_read_link("/proc/self/exe",NULL);
    if (!exe || strpbrk(exe,"\n\r") || !g_utf8_validate(exe,-1,NULL)) return NULL;
    GString *cmd=g_string_new("\"");
    for (const char *p=exe;*p;p++) {
        if (strchr("\"\\$" "\x60",*p)) g_string_append_c(cmd,'\\');
        if (*p=='%') g_string_append_c(cmd,'%');
        g_string_append_c(cmd,*p);
    }
    g_string_append_printf(cmd,"\" %s",args);
    return g_string_free(cmd,FALSE);
}
static gboolean desktop_entry(const char *path,const char *command,gboolean login) {
    g_autofree char *folder=g_path_get_dirname(path);
    if (!command || g_mkdir_with_parents(folder,0700)) return FALSE;
    g_autoptr(GKeyFile) entry=g_key_file_new();
    g_key_file_set_string(entry,"Desktop Entry","Type","Application");
    g_key_file_set_string(entry,"Desktop Entry","Name",APP_NAME);
    g_key_file_set_string(entry,"Desktop Entry","Exec",command);
    if (!login) g_key_file_set_string(entry,"Desktop Entry","MimeType","text/markdown;text/x-markdown;text/mdx;");
    return g_key_file_save_to_file(entry,path,NULL);
}
uint32_t sm_login_item(uint32_t action) {
    if (!user_desktop()) return 0;
    g_autofree char *path=g_build_filename(g_get_user_config_dir(),"autostart",DESKTOP_ID,NULL);
    g_autofree char *cmd=desktop_command("--background");
    if (!cmd) return 0;
    gboolean failed=action==2 ? !desktop_entry(path,cmd,TRUE) :
        action==1 && unlink(path) && errno!=ENOENT;
    g_autoptr(GKeyFile) entry=g_key_file_new();
    g_key_file_load_from_file(entry,path,0,NULL);
    g_autofree char *value=g_key_file_get_string(entry,"Desktop Entry","Exec",NULL);
    gboolean on=!g_strcmp0(cmd,value) && !g_key_file_get_boolean(entry,"Desktop Entry","Hidden",NULL);
    return (failed?8:0) | (on?2:1);
}

static int mime_handler(const char *type,gboolean set) {
    char *query[]={"xdg-mime","query","default",(char *)type,NULL};
    char *request[]={"xdg-mime","default",DESKTOP_ID,(char *)type,NULL};
    int status;
    g_autofree char *answer=NULL;
    if (set && (!g_spawn_sync(NULL,request,NULL,G_SPAWN_SEARCH_PATH,NULL,NULL,NULL,NULL,&status,NULL) || status)) return 0;
    if (!g_spawn_sync(NULL,query,NULL,G_SPAWN_SEARCH_PATH,NULL,NULL,&answer,NULL,&status,NULL) || status) return 0;
    return !strcmp(g_strstrip(answer),DESKTOP_ID)?2:1;
}
typedef struct { uint64_t ticket; gboolean change; } Association;
static gpointer handle_type(gpointer data) {
    g_autofree Association *job=data;
    if (!job->change) {
        post(24,mime_handler("text/markdown",FALSE),job->ticket,NULL);
        return NULL;
    }
    g_autofree char *path=g_build_filename(g_get_user_data_dir(),"applications",DESKTOP_ID,NULL);
    g_autofree char *command=desktop_command("--new-window -- %F");
    gboolean installed=desktop_entry(path,command,FALSE);
    const char *suffix[]={"md","markdown","mdown","mkd","mdx"};
    const char *types[]={"text/markdown","text/x-markdown","text/mdx"};
    int state[3]={0};
    g_autoptr(GString) result=g_string_new("");
    for (unsigned i=0;i<G_N_ELEMENTS(suffix);i++) {
        g_autofree char *name=g_strdup_printf("note.%s",suffix[i]);
        g_autofree char *mime=g_content_type_guess(name,NULL,0,NULL);
        const char *out="unregistered";
        for (unsigned j=0;j<G_N_ELEMENTS(types);j++) {
            if (strcmp(mime,types[j])) continue;
            if (!state[j]) state[j]=installed && mime_handler(types[j],TRUE)==2?2:1;
            out=state[j]==2?"ok":"refused";
        }
        g_string_append_printf(result,"%s%s=%s",i?" ":"",suffix[i],out);
    }
    post(25,0,job->ticket,result->str);
    return NULL;
}
void sm_association(uint32_t change,uint64_t ticket) {
    if (!user_desktop()) return;
    Association *job=g_new(Association,1);
    *job=(Association){ticket,change};
    g_thread_unref(g_thread_new("markdown-type",handle_type,job));
}
void sm_service_notice(const uint8_t *raw,size_t n) {
    if (!user_desktop() || !n) return;
    g_autoptr(GDBusConnection) bus=g_bus_get_sync(G_BUS_TYPE_SESSION,NULL,NULL);
    g_autofree char *message=g_strndup((const char *)raw,n);
    if (bus) g_dbus_connection_call(bus,"org.freedesktop.Notifications","/org/freedesktop/Notifications",
        "org.freedesktop.Notifications","Notify",g_variant_new("(susssasa{sv}i)",APP_NAME,0,"",APP_NAME,
        message,NULL,NULL,-1),NULL,G_DBUS_CALL_FLAGS_NONE,1000,NULL,NULL,NULL);
}
void sm_scheme_target(const uint8_t *raw,size_t n,uint64_t ticket) {
    g_autofree char *path=n?g_strndup((const char *)raw,n):NULL;
    g_autofree char *resolved=path && *path=='/' && strlen(path)==n?realpath(path,NULL):NULL;
    struct stat st;
    post(28,0,ticket,resolved && !stat(resolved,&st) && S_ISREG(st.st_mode) && !access(resolved,R_OK)
        && g_utf8_validate(resolved,-1,NULL)?resolved:NULL);
}
uint64_t sm_old_profile(const uint8_t *home,size_t n,uint32_t which,uint8_t *out,size_t cap) {
    const char *root=g_getenv("HOME"),*guard=g_getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
    if (!root || *root!='/' || strlen(root)!=n || memcmp(root,home,n)) return 0;
    gboolean proof=offscreen && !g_strcmp0(root,guard) && g_str_has_suffix(root,"/import-proof");
    if (!proof && !user_desktop()) return 0;
    const char *config=proof?NULL:g_getenv("XDG_CONFIG_HOME");
    g_autofree char *base=config && *config=='/'?g_strdup(config):g_build_filename(root,".config",NULL);
    g_autofree char *path=g_build_filename(base,which?"SimpleMD/settings.json":"simplemd/config",NULL);
    int fd=local_open(path,O_RDONLY|O_NONBLOCK);
    if (fd<0) return 0;
    struct stat st;
    size_t used=0;
    if (!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_size>0 && (uint64_t)st.st_size<cap) {
        while (used<cap) {
            ssize_t got=read(fd,out+used,cap-used);
            if (!got) break;
            if (got<0) { used=0; break; }
            used+=got;
        }
    }
    close(fd);
    return used<cap?used:0;
}

// The recent list is shared. Remove only this application's references, and
// abandon an update if another application changed the list while we read it.
void sm_change_recents(uint32_t action,const uint8_t *raw,size_t n) {
    if (!user_desktop()) return;
    GtkSettings *settings=gtk_settings_get_default();
    gboolean enabled=TRUE;
    if (settings) g_object_get(settings,"gtk-recent-files-enabled",&enabled,NULL);
    if (!enabled && action==1) return;
    g_autofree char *path=n?g_strndup((const char *)raw,n):NULL;
    g_autofree char *uri=path?g_filename_to_uri(path,NULL,NULL):NULL;
    if (!uri && action!=3) return;
    g_autofree char *name=g_build_filename(g_get_user_data_dir(),"recently-used.xbel",NULL);
    g_autoptr(GFile) file=g_file_new_for_path(name);
    g_autoptr(GBookmarkFile) book=g_bookmark_file_new();
    g_autofree char *data=NULL,*etag=NULL;
    gsize len;
    g_autoptr(GError) error=NULL;
    if (g_file_load_contents(file,NULL,&data,&len,&etag,&error)) {
        if (!etag || !g_bookmark_file_load_from_data(book,data,len,NULL)) return;
    } else if (action!=1 || !g_error_matches(error,G_IO_ERROR,G_IO_ERROR_NOT_FOUND)) return;
    if (action==1) {
        g_autofree char *cmd=desktop_command("-- %f");
        if (!cmd) return;
        g_bookmark_file_set_mime_type(book,uri,"text/markdown");
        g_bookmark_file_add_application(book,uri,APP_KEY,cmd);
    } else {
        g_auto(GStrv) list=g_bookmark_file_get_uris(book,NULL);
        gboolean changed=FALSE;
        for (int i=0;list[i];i++) {
            if (action!=3 && strcmp(uri,list[i])) continue;
            if (!g_bookmark_file_remove_application(book,list[i],APP_KEY,NULL)) continue;
            changed=TRUE;
            g_auto(GStrv) apps=g_bookmark_file_get_applications(book,list[i],NULL,NULL);
            if (!apps || !apps[0]) g_bookmark_file_remove_item(book,list[i],NULL);
        }
        if (!changed) return;
    }
    g_autofree char *updated=g_bookmark_file_to_data(book,&len,NULL);
    if (!updated) return;
    if (etag) g_file_replace_contents(file,updated,len,etag,FALSE,G_FILE_CREATE_PRIVATE,NULL,NULL,NULL);
    else if (!g_mkdir_with_parents(g_get_user_data_dir(),0700)) {
        g_autoptr(GFileOutputStream) stream=g_file_create(file,G_FILE_CREATE_PRIVATE,NULL,NULL);
        if (stream) g_output_stream_write_all(G_OUTPUT_STREAM(stream),updated,len,NULL,NULL,NULL);
    }
}
