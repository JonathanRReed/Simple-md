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
