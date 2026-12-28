// Only the first print, spelling check or requested transfer needs these
// libraries. Use the installed ABI and function signatures from its headers.
#pragma once
#include <dlfcn.h>
#define SERVICE_FIELD(name) __typeof__(&name) name;
#define SERVICE_LOAD(name) if (!(next.name=dlsym(lib,#name))) ok=false;
#define SERVICE(id,soname,functions) \
    static struct id##_api { functions(SERVICE_FIELD) } id; \
    static bool load_##id(void) { \
        static gsize state; \
        if (g_once_init_enter(&state)) { \
            struct id##_api next={0}; \
            void *lib=dlopen(soname,RTLD_LOCAL|RTLD_NOW); \
            bool ok=lib!=NULL; \
            if (lib) { functions(SERVICE_LOAD) } \
            if (ok) id=next; \
            else if (lib) dlclose(lib); \
            g_once_init_leave(&state,ok ? 1 : 2); \
        } \
        return state==1; \
    }
