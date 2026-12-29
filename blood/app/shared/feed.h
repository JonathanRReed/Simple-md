// The first 64 bytes are an Ed25519 signature of the exact remaining bytes.
// Fixed names, order and grammar keep URLs, filenames and arguments out of the feed.
#pragma once
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <curl/curl.h>

enum { SM_IDLE, SM_CHECKING, SM_DOWNLOADING, SM_CURRENT, SM_READY, SM_AVAILABLE,
       SM_OFFLINE, SM_INVALID, SM_OLDER, SM_TIMEOUT, SM_REDIRECT, SM_BAD_PACKAGE, SM_ERROR };
enum { SM_MAC, SM_WIN, SM_LINUX };
static const char *const sm_platform[]={"macos-arm64","windows-x64","linux-x86_64"};
static const char *const sm_update_asset[]={"SimpleMD-Blood-macOS-arm64.zip","SimpleMD-Blood-Windows-x64-Setup.exe","SimpleMD-Blood-Linux-x64.deb"};

typedef struct {
    char version[32], url[1024];
    size_t size;
    unsigned char hash[32], *bytes;
} SmPackage;

static int sm_hex(const char *s,unsigned char *out) {
    const char *digits="0123456789abcdef";
    if(strlen(s)!=64) return 0;
    for(unsigned i=0;i<32;i++) {
        const char *a=strchr(digits,*s++), *b=strchr(digits,*s++);
        if(!a || !b) return 0;
        out[i]=(unsigned char)((a-digits)*16+(b-digits));
    }
    return 1;
}

static int sm_number(const char **p,char end,unsigned *n) {
    const char *s=*p;
    *n=0;
    while(**p>='0' && **p<='9') {
        if(*n>=10000000) return 0;
        *n=*n*10+(*(*p)++-'0');
    }
    if(s==*p || (*s=='0' && *p-s>1) || **p!=end) return 0;
    ++*p;
    return 1;
}

static int sm_feed(unsigned char *data,size_t n,const char *public_key,const char *current,
                   unsigned platform,SmPackage *pkg) {
    unsigned char key[32];
    if(n<=64 || n>4096 || !sm_hex(public_key,key) ||
       sm_verify(data,data+64,n-64,key)!=0 || memchr(data+64,0,n-64)) return SM_INVALID;
    data[n]=0;
    const char *p=(const char *)data+64;
    const char prefix[]="com.jonathanrreed.simplemd-blood ";
    if(strncmp(p,prefix,sizeof prefix-1)) return SM_INVALID;
    p+=sizeof prefix-1;
    const char *version=p;
    int order=0;
    for(int i=0;i<3;i++) {
        unsigned a,b;
        if(!sm_number(&p,i==2?'\n':'.',&a) || !sm_number(&current,i==2?0:'.',&b)) return SM_INVALID;
        if(!order && a!=b) order=a>b?1:-1;
    }
    memcpy(pkg->version,version,p-version-1);
    pkg->version[p-version-1]=0;
    for(unsigned i=0;i<3;i++) {
        size_t len=strlen(sm_platform[i]);
        if(strncmp(p,sm_platform[i],len) || p[len]!=' ') return SM_INVALID;
        p+=len+1;
        unsigned size;
        if(!sm_number(&p,' ',&size) || !size || size>64*1024*1024 || strlen(p)<65 || p[64]!='\n') return SM_INVALID;
        char digest[65];
        unsigned char hash[32];
        memcpy(digest,p,64);
        digest[64]=0;
        if(!sm_hex(digest,hash)) return SM_INVALID;
        if(i==platform) { pkg->size=size; memcpy(pkg->hash,hash,32); }
        p+=65;
    }
    if(*p) return SM_INVALID;
    return order<0?SM_OLDER:order==0?SM_CURRENT:SM_AVAILABLE;
}

typedef struct { unsigned char *bytes; size_t used,limit; } SmResponse;
static size_t sm_append(char *data,size_t width,size_t count,void *opaque) {
    SmResponse *r=(SmResponse *)opaque;
    if(!width || count>(r->limit-r->used)/width) return 0;
    memcpy(r->bytes+r->used,data,width*count);
    r->used+=width*count;
    return width*count;
}

#ifndef SM_CURL
#define SM_CURL(name) name
#endif
static int sm_get(const char *url,SmResponse *r,long timeout_ms) {
    CURL *c=SM_CURL(curl_easy_init)();
    if(!c) return SM_ERROR;
    long status=0;
    // A fresh handle has no cookies, credentials, referrer or user agent.
    CURLcode result=CURLE_FAILED_INIT;
#define SET(option,value) SM_CURL(curl_easy_setopt)(c,option,value)==CURLE_OK
    if(SET(CURLOPT_URL,url) && SET(CURLOPT_DISALLOW_USERNAME_IN_URL,1L) &&
       SET(CURLOPT_PROXY,"") && SET(CURLOPT_FOLLOWLOCATION,0L) && SET(CURLOPT_NOSIGNAL,1L) &&
       SET(CURLOPT_TIMEOUT_MS,timeout_ms) && SET(CURLOPT_WRITEDATA,r) &&
       SET(CURLOPT_WRITEFUNCTION,sm_append) && !strncmp(url,"https://",8)) {
        result=SM_CURL(curl_easy_perform)(c);
        SM_CURL(curl_easy_getinfo)(c,CURLINFO_RESPONSE_CODE,&status);
    }
#undef SET
    SM_CURL(curl_easy_cleanup)(c);
    if(status>=300 && status<400) return SM_REDIRECT;
    if(result==CURLE_OPERATION_TIMEDOUT) return SM_TIMEOUT;
    if(result==CURLE_COULDNT_RESOLVE_HOST || result==CURLE_COULDNT_CONNECT) return SM_OFFLINE;
    if(result==CURLE_PARTIAL_FILE || result==CURLE_WRITE_ERROR) return SM_BAD_PACKAGE;
    return result==CURLE_OK && status==200?SM_IDLE:SM_ERROR;
}

static int sm_package_matches(const SmPackage *pkg) {
    unsigned char digest[32];
    return pkg->bytes && !sm_hash(digest,pkg->bytes,pkg->size) && !memcmp(digest,pkg->hash,32);
}

static int sm_fetch(const char *base,const char *key,const char *current,unsigned platform,
                    SmPackage *pkg,long timeout_ms,void (*progress)(int)) {
    unsigned char data[4097];
    SmResponse feed={data,0,4096};
    if(snprintf(pkg->url,sizeof pkg->url,"%s/feed",base)>=(int)sizeof pkg->url) return SM_INVALID;
    int status=sm_get(pkg->url,&feed,timeout_ms);
    if(status) return status;
    status=sm_feed(data,feed.used,key,current,platform,pkg);
    if(status!=SM_AVAILABLE) return status;
    if(snprintf(pkg->url,sizeof pkg->url,"%s/%s/%s",base,pkg->version,sm_update_asset[platform])>=(int)sizeof pkg->url) return SM_INVALID;
    if(platform==SM_LINUX) return SM_AVAILABLE;
    progress(SM_DOWNLOADING);
    pkg->bytes=(unsigned char *)malloc(pkg->size);
    if(!pkg->bytes) return SM_ERROR;
    SmResponse file={pkg->bytes,0,pkg->size};
    status=sm_get(pkg->url,&file,timeout_ms);
    if(!status && file.used==pkg->size && sm_package_matches(pkg)) return SM_READY;
    free(pkg->bytes);
    pkg->bytes=NULL;
    return status?status:SM_BAD_PACKAGE;
}
