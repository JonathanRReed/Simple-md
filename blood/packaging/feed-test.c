// This translation unit is never linked into an app or copied into a package.
#include <assert.h>
#include <sodium.h>
#include <curl/curl.h>
#define sm_verify crypto_sign_verify_detached
#define sm_hash crypto_hash_sha256
static const char *ca;
static CURL *test_curl(void) {
    CURL *c=curl_easy_init();
    assert(c && !curl_easy_setopt(c,CURLOPT_CAINFO,ca));
    return c;
}
#define curl_easy_init test_curl
#include "../app/shared/feed.h"
static int downloads;
static void progress(int state) { assert(state==SM_DOWNLOADING); downloads++; }
int main(int argc,char **argv) {
    assert(argc==6 && sodium_init()>=0);
    ca=argv[1];
    SmPackage pkg={0};
    int result=sm_fetch(argv[2],argv[3],"0.1.0",atoi(argv[4]),&pkg,500,progress);
    printf("%d %d\n",result,downloads);
    assert(result==atoi(argv[5]));
    if(result==SM_READY) {
        assert(downloads==1 && sm_package_matches(&pkg));
        pkg.bytes[0]^=1;
        assert(!sm_package_matches(&pkg));
        free(pkg.bytes);
    } else if(result==SM_AVAILABLE) {
        assert(!downloads && !pkg.bytes && strstr(pkg.url,"/0.10.0/simplemd-blood-linux-x86_64.deb"));
    } else assert(!pkg.bytes);
}
