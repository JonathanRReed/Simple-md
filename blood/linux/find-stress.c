// Use real native controls, including their window teardown, without GTK windows.
#include "app.c"
#include <assert.h>
void sm_wake(void) {}
uint64_t sm_key(void) { return 1; }
void sml_refresh(uint64_t host) {}
uint64_t sml_xid(uint64_t host) { return 0; }
uint64_t blood_ui_clipboard_read(uint64_t host,uint8_t *data,uint64_t n) { return 0; }
uint64_t blood_ui_clipboard_write(uint64_t host,const uint8_t *data,uint64_t n) { return 0; }

static void expect(int tag) {
    SmOrder message;
    uint8_t text[8];
    assert(sm_take(&message,text,sizeof text) && message.tag==tag);
}
static void start(const char *query,const char *text) {
    sm_find_seed(1,(const uint8_t *)query,strlen(query));
    expect(76);
    assert(sm_begin_search(1,0,0));
    assert(sm_search_chunk(1,(const uint8_t *)text,strlen(text),1));
    assert(!sm_search_ready(1));
}
static uint64_t poll_hits(uint64_t *pair) {
    uint64_t n;
    while ((n=sm_matches(1,0,pair,2))==UINT64_MAX) g_thread_yield();
    return n;
}
int main(void) {
    orders=g_async_queue_new();
    sm_attach(1);
    uint64_t pair[2];
    char note[65536];
    memset(note,'a',sizeof note);
    strcpy(note+sizeof note-5,"stop");
    for (int i=0;i<5000;i++) {
        Controls *c=controls(1);
        c->width=420;
        sm_search(1,1);
        c->regex=i%3==0;
        start(c->regex?"(a+)+$":"stop",note);
        // Sometimes leave the worker as the last owner. In the other
        // rounds retain the cancelled job and observe its final state.
        FindJob *old=i%2?g_atomic_rc_box_acquire(c->scan):NULL;
        if (i%7==0) g_thread_yield();
        switch (i%5) {
        case 0:
            assert(search_key(c,0,0,"next",4));
            expect(76);
            break;
        case 1: // Done and parking a tab both call sm_search(host,0).
            sm_search(1,0);
            break;
        case 2: // Close the window and reuse its host for an unrelated note.
            sml_closed(1);
            assert(!controls(1));
            sm_attach(1);
            break;
        case 3:
            search_bar(c,NULL,300,bar(c)+48);
            expect(77);
            assert(!sm_search_ready(1));
            sm_cancel_search(1);
            break;
        case 4:
            search_bar(c,NULL,383,bar(c)+48);
            expect(78);
            assert(!sm_search_ready(1));
            sm_cancel_search(1);
            break;
        }
        assert(sm_matches(1,0,pair,2)==0 && !sm_search_ready(1));
        if (old) assert(g_atomic_int_get(&old->cancelled));
        sm_search(1,0);
        sm_search(1,1);
        start("new","🙂new");
        if (old) {
            while (!g_atomic_int_get(&old->done)) g_thread_yield();
            g_atomic_rc_box_release_full(old,free_find);
        }
        assert(poll_hits(pair)==1 && pair[0]==2 && pair[1]==5 && !controls(1)->issue);
        sm_search(1,0);
    }
    Controls *c=controls(1);
    sm_search(1,1);
    c->regex=true;
    start("(a+)+$","aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa!");
    assert(!poll_hits(pair) && !g_strcmp0(c->issue,"Search timed out"));
    sml_closed(1);
    g_async_queue_unref(orders);
    puts("5000 cancelled editor searches, 5000 fresh counts and one pattern timeout passed");
}
