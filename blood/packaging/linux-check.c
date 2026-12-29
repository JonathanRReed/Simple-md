// Only this separate test executable receives an ephemeral public key and
// local TLS origin. No patch to the app or to the installed trust store.
static const char *origin,*test_key;
#include "../app/shared/update_config.h"
#undef SM_UPDATE_ROOT
#undef SM_UPDATE_KEY
#undef SM_UPDATE_VERSION
#define SM_UPDATE_ROOT origin
#define SM_UPDATE_KEY test_key
#define SM_UPDATE_VERSION "0.1.0"
#include "../app/linux/app.c"
#include <assert.h>

static const char *certificate;
static CURL *(*original_init)(void);
static CURL *local_init(void) {
    CURL *c=original_init();
    assert(c && !transfer.curl_easy_setopt(c,CURLOPT_CAINFO,certificate));
    return c;
}

int main(int argc,char **argv) {
    assert(argc==6);
    certificate=argv[1];
    origin=argv[2];
    test_key=argv[3];
    assert(sm_update_enabled());
    original_init=transfer.curl_easy_init;
    transfer.curl_easy_init=local_init;
    if(!sm_update_start((const uint8_t *)argv[4],strlen(argv[4]),atoi(argv[5]))) return 2;
    for(int i=0;i<500 && sm_update_status()==SM_CHECKING;i++) usleep(10000);
    assert(sm_update_status()==SM_AVAILABLE && !sm_package.bytes);
    assert(!sm_update_install(1));
    return 0;
}
