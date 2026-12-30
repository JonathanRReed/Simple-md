// Exercise the same chunk and poll calls as Pane.scan_part. Only charge the
// longest call on the page thread. Report elapsed time for comparison.
#include <assert.h>
#ifdef _WIN32
static double wall_ms(void) {
    LARGE_INTEGER now, freq;
    QueryPerformanceCounter(&now);
    QueryPerformanceFrequency(&freq);
    return 1000.0*now.QuadPart/freq.QuadPart;
}
static double cpu_ms(void) {
    FILETIME start,end,k,u;
    GetThreadTimes(GetCurrentThread(),&start,&end,&k,&u);
    return (k.dwLowDateTime+u.dwLowDateTime)/10000.0;
}
static void pause_poll(void) { Sleep(1); }
#else
static double wall_ms(void) { return g_get_monotonic_time()/1000.0; }
static double cpu_ms(void) { return worked_us()/1000.0; }
static void pause_poll(void) { g_usleep(1000); }
#endif

static uint64_t results(uint64_t *pairs) {
    uint64_t n;
    while ((n=sm_matches(1,0,pairs,4))==UINT64_MAX) pause_poll();
    assert(sm_search_ready(1));
    return n;
}
static void begin_find(const char *query) {
    sm_search(1,1);
    sm_find_seed(1,(const uint8_t *)query,strlen(query));
    assert(sm_begin_search(1,0,0));
}
static void long_find(void) {
    enum { chunk=1024*1024 };
    uint8_t *data=(uint8_t *)malloc(chunk);
    uint64_t pairs[4];
    bool blocked=false;
    for (int mb=1;mb<=100;mb*=10) {
        memset(data,'a',chunk);
        memcpy(data+chunk-4,"Stop",4);
        begin_find("stop");
        double began=wall_ms(),copy=0,peak=0;
        for (int i=0;i<mb;i++) {
            double start=cpu_ms();
            assert(sm_search_chunk(1,data,chunk,i+1==mb));
            double held=cpu_ms()-start;
            if (held>peak) peak=held;
            copy+=held;
        }
        memset(data,0,chunk);
        bool synchronous=sm_search_ready(1);
        uint64_t count=results(pairs);
        printf("%d MiB: %.2f ms feeding, %.2f ms peak CPU, %.2f ms elapsed, %llu hits, synchronous %d\n",
               mb,copy,peak,wall_ms()-began,(unsigned long long)count,synchronous);
        fflush(stdout);
        if (synchronous || peak>32 || count!=(uint64_t)mb) blocked=true;
        if (count==mb) {
            assert(pairs[0]==chunk-4 && pairs[1]==chunk);
            assert(sm_matches(1,mb-1,pairs,2)==count);
            assert(pairs[0]==mb*chunk-4 && pairs[1]==mb*chunk);
        }
    }
    assert(!blocked);
    free(data);
    sm_search(1,0);
}

static void find_click(int x,int y) {
#ifdef _WIN32
    window.w=420;
    window.scale=1;
    search_bar(window,1,nullptr,x,32+y);
#else
    window.width=420;
    search_bar(&window,NULL,x,32+y);
#endif
}

static uint64_t find_in(const char *query,const char *text,int at,int len,uint64_t *pairs) {
    sm_find_seed(1,(const uint8_t *)query,strlen(query));
    assert(sm_begin_search(1,at,len));
    size_t n=strlen(text);
    // Include splits within the surrogate pair's UTF-8 and across a match.
    for (size_t i=0;i<n;i++) assert(sm_search_chunk(1,(const uint8_t *)text+i,1,i+1==n));
    return results(pairs);
}

static void find_options(void) {
    uint64_t pairs[4];
    const char *text="🙂 Pier pier shipier pier_ pier東京 pier";
    sm_search(1,2);
    find_click(130,48); // Whole words
    assert(find_in("pier",text,0,0,pairs)==3);
    assert(pairs[0]==3 && pairs[1]==7 && pairs[2]==8 && pairs[3]==12);
    find_click(200,48); // Aa
    assert(find_in("pier",text,0,0,pairs)==2 && pairs[0]==8);
    find_click(130,16); // In selection
    assert(find_in("pier",text,8,12,pairs)==1 && pairs[0]==8 && pairs[1]==12);
    assert(find_in("pier",text,16,4,pairs)==0); // the selection starts inside shipier
    assert(find_in("pier",text,8,3,pairs)==0);
    assert(find_in("a.b","a.b axb",0,7,pairs)==1);
    assert(find_in("a\\Eb","a\\Eb",0,4,pairs)==1);
    find_click(242,48); // Regex
    assert(find_in("a.b","a.b axb",0,7,pairs)==2);
    assert(find_in("a.b","a🙂b",0,4,pairs)==1 && pairs[1]==4);
    assert(find_in("^pier",text,8,4,pairs)==0);
    assert(find_in("pier$",text,8,4,pairs)==0);
    assert(find_in("p.er",text,8,4,pairs)==1 && pairs[0]==8 && pairs[1]==12);
    sm_search(1,0);
    sm_search(1,1);
    find_click(130,16); // Disabled without a selection. All other toggles reset.
    assert(find_in("pier",text,0,0,pairs)==6);
    assert(find_in("aa","aaaaa",0,0,pairs)==2 && pairs[2]==2 && pairs[3]==4);
    char limit[4100];
    for (int i=0;i<1024;i++) memcpy(limit+i*4,"🙂",4);
    sm_find_seed(1,(const uint8_t *)limit,4096);
    assert(sm_begin_search(1,0,0));
    limit[4096]='x';
    sm_find_seed(1,(const uint8_t *)limit,4097);
    assert(!sm_begin_search(1,0,0));
    uint8_t *dense=(uint8_t *)malloc(100001);
    memset(dense,'x',100001);
    begin_find("x");
    assert(sm_search_chunk(1,dense,100001,1));
    assert(results(pairs)==0);
#ifdef _WIN32
    assert(window.find.issue==L"Limit reached");
#else
    assert(!g_strcmp0(window.issue,"Limit reached"));
#endif
    free(dense);
    sm_search(1,0);
}
