#pragma once
#include "update_config.h"
#ifdef __cplusplus
#define SM_API extern "C"
#else
#define SM_API
#endif

#ifndef SM_UPDATE_ROOT
SM_API uint32_t sm_update_enabled(void) { return 0; }
SM_API uint32_t sm_update_start(const uint8_t *p,size_t n,uint32_t manual) {
    (void)p; (void)n; (void)manual; return 0;
}
SM_API uint32_t sm_update_status(void) { return 0; }
SM_API uint32_t sm_update_prompt(void) { return 0; }
SM_API void sm_update_label(const uint8_t *p,size_t n) { (void)p; (void)n; }
SM_API uint32_t sm_update_install(uint32_t restart) { (void)restart; return 0; }
#else

// libsodium's public ABI. Windows links the static library. Unix loads the
// bundled Mac library or the distribution's Linux library on first use.
#ifdef _WIN32
extern "C" int crypto_sign_verify_detached(const unsigned char *,const unsigned char *,unsigned long long,const unsigned char *);
extern "C" int crypto_hash_sha256(unsigned char *,const unsigned char *,unsigned long long);
extern "C" int sodium_init(void);
#define sm_verify crypto_sign_verify_detached
#define sm_hash crypto_hash_sha256
#define CURL_STATICLIB
#else
#include <dlfcn.h>
#include <sys/file.h>
static int (*sm_verify)(const unsigned char *,const unsigned char *,unsigned long long,const unsigned char *);
static int (*sm_hash)(unsigned char *,const unsigned char *,unsigned long long);
static bool load_signatures(const char *path) {
    void *lib=dlopen(path,RTLD_LOCAL|RTLD_NOW);
    if(!lib) return false;
    int (*init)(void)=dlsym(lib,"sodium_init");
    sm_verify=dlsym(lib,"crypto_sign_verify_detached");
    sm_hash=dlsym(lib,"crypto_hash_sha256");
    return init && init()>=0 && sm_verify && sm_hash;
}
#ifdef __linux__
#define SM_CURL(name) transfer.name
#endif
#endif
#include "feed.h"

static int sm_phase;
static SmPackage sm_package;
static void sm_update_progress(int phase) { __atomic_store_n(&sm_phase,phase,__ATOMIC_RELEASE); }
SM_API uint32_t sm_update_status(void) { return __atomic_load_n(&sm_phase,__ATOMIC_ACQUIRE); }

#ifdef _WIN32
#include "../windows/update.inc"
#else
// Multiple readers can share a profile. Reserve the day before the GET,
// even if another reader saved an earlier copy of the settings state.
static bool sm_reserve(const uint8_t *p,size_t n,bool manual) {
    char file[4096];
    if(!n || n>sizeof file-16 || p[0]!='/') return false;
    memcpy(file,p,n);
    strcpy(file+n,"/update-check");
    int fd=open(file,O_RDWR|O_CREAT|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600);
    if(fd<0) return false;
    struct stat info;
    int64_t now=time(NULL),previous=0;
    bool ok=!fstat(fd,&info) && S_ISREG(info.st_mode) && info.st_nlink==1 && info.st_uid==getuid() &&
        !flock(fd,LOCK_EX|LOCK_NB);
    if(ok) {
        ssize_t count=pread(fd,&previous,sizeof previous,0);
        ok=(count==0 || count==(ssize_t)sizeof previous) && (manual || previous<=now-86400) &&
            pwrite(fd,&now,sizeof now,0)==(ssize_t)sizeof now && !fsync(fd);
    }
    close(fd);
    return ok;
}
#ifdef __APPLE__
#include "../native/update.inc"
#else
#include "../linux/update.inc"
#endif
#endif

SM_API uint32_t sm_update_enabled(void) {
    static int eligible=-1;
    if(eligible<0) {
        unsigned char key[32];
        eligible=!strncmp(SM_UPDATE_ROOT,"https://",8) && sm_hex(SM_UPDATE_KEY,key) &&
            !getenv("SIMPLEMD_BLOOD_HOME") && !getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && sm_release();
    }
    return eligible;
}

static void sm_run_check(void) {
    sm_update_progress(sm_fetch(SM_UPDATE_ROOT,SM_UPDATE_KEY,SM_UPDATE_VERSION,
                         SM_SYSTEM,&sm_package,60000,sm_update_progress));
}

#ifdef _WIN32
static DWORD WINAPI sm_worker(void *) { sm_run_check(); return 0; }
#else
static void *sm_worker(void *unused) { (void)unused; sm_run_check(); return NULL; }
#endif
SM_API uint32_t sm_update_start(const uint8_t *folder,size_t n,uint32_t manual) {
    unsigned phase=sm_update_status();
    if(!sm_update_enabled() || phase==SM_CHECKING || phase==SM_DOWNLOADING || phase==SM_READY ||
       !sm_reserve(folder,n,manual!=0)) return 0;
    sm_update_progress(SM_CHECKING);
#ifdef _WIN32
    HANDLE thread=CreateThread(NULL,0,sm_worker,NULL,0,NULL);
    if(thread) { CloseHandle(thread); return 1; }
#else
    pthread_t thread;
    if(!pthread_create(&thread,NULL,sm_worker,NULL)) { pthread_detach(thread); return 1; }
#endif
    sm_update_progress(SM_ERROR);
    return 0;
}
#endif
