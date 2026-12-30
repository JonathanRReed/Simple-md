#include "../shared/find_input.h"
#include <unicode/ustring.h>

// One reference belongs to the panel, the other to the running thread.
// Only the panel can publish results, and only from its current job.
typedef struct FindJob {
    FindInput input;
    char *query;
    bool exact, regex, words, scoped;
    uint64_t at, len;
    gint cancelled, done;
    GArray *hits;
    const char *issue;
    gint64 until;
} FindJob;

static void free_find(void *data) {
    FindJob *job=data;
    free_input(&job->input);
    g_free(job->query);
    if (job->hits) g_array_unref(job->hits);
}

static void cancel_find(Controls *c) {
    if (!c->scan) return;
    g_atomic_int_set(&c->scan->cancelled,1);
    g_atomic_rc_box_release_full(c->scan,free_find);
    c->scan=NULL;
}

static bool record_hit(FindJob *job,uint64_t a,uint64_t b) {
    if (job->hits->len>=200000) {
        job->issue="Limit reached";
        return false;
    }
    uint64_t pair[]={a,b};
    g_array_append_vals(job->hits,pair,2);
    return true;
}

// ASCII only. In particular, a non-ASCII source can match an ASCII query
// under Unicode case folding. Let ICU see the entire note in that case.
static bool plain_find(FindJob *job) {
    if (job->regex || job->words || job->scoped || !g_str_is_ascii(job->query)) return false;
    Literal word;
    size_t size=strlen(job->query);
    for (size_t i=0;i<size;i++)
        word.query[i]=job->exact?job->query[i]:g_ascii_tolower(job->query[i]);
    literal_start(&word,size);
    size_t at=0;
    for (FindPiece *p=job->input.head;p;p=p->next) {
        for (size_t i=0;i<p->size;i++) {
            if (!(i%16384) && g_atomic_int_get(&job->cancelled)) return true;
            unsigned char ch=p->data[i];
            if (ch>=128) {
                g_array_set_size(job->hits,0);
                return false;
            }
            if (!job->exact && ch>='A' && ch<='Z') ch+='a'-'A';
            ++at;
            if (literal_next(&word,ch) && !record_hit(job,at-size,at)) return true;
        }
    }
    return true;
}

static UBool U_CALLCONV find_progress(const void *context,int64_t index) {
    const FindJob *job=context;
    return !g_atomic_int_get(&job->cancelled) && (!job->regex || index%4096 || worked_us()<job->until);
}
static UBool U_CALLCONV match_progress(const void *context,int32_t steps) {
    const FindJob *job=context;
    return !g_atomic_int_get(&job->cancelled) && (!job->regex || worked_us()<job->until);
}

static void icu_find(FindJob *job) {
    UErrorCode err=U_ZERO_ERROR;
    // Put the boundaries inside the pattern so ICU can backtrack to a
    // longer alternative. Quote literal text, including an embedded \E.
    g_autofree char *bounded=NULL;
    if (job->words) {
        if (job->regex) bounded=g_strdup_printf("(?<!\\w)(?:%s)(?!\\w)",job->query);
        else {
            g_auto(GStrv) parts=g_strsplit(job->query,"\\E",-1);
            g_autofree char *quoted=g_strjoinv("\\E\\\\E\\Q",parts);
            bounded=g_strdup_printf("(?<!\\w)\\Q%s\\E(?!\\w)",quoted);
        }
    }
    g_autofree gunichar2 *query=g_utf8_to_utf16(bounded?bounded:job->query,-1,NULL,NULL,NULL);
    g_autofree UChar *source=g_new(UChar,job->input.bytes+1);
    int32_t len=0;
    for (FindPiece *p=job->input.head;p;p=p->next) {
        if (g_atomic_int_get(&job->cancelled)) return;
        int32_t added=0;
        u_strFromUTF8(source+len,p->size+1,&added,p->data,p->size,&err);
        len+=added;
    }
    int flags=(job->exact?0:UREGEX_CASE_INSENSITIVE) | (job->regex || job->words?0:UREGEX_LITERAL);
    if (!query || (job->scoped && (job->at>(uint64_t)len || job->len>len-job->at))) { job->issue="Search failed"; return; }
    URegularExpression *re=uregex_open(query,-1,flags,NULL,&err);
    if (U_SUCCESS(err)) {
        uregex_setText(re,source,len,&err);
        if (job->scoped) {
            uregex_setRegion(re,job->at,job->at+job->len,&err);
            uregex_useTransparentBounds(re,true,&err);
            uregex_useAnchoringBounds(re,false,&err);
        }
        uregex_setMatchCallback(re,match_progress,job,&err);
        uregex_setFindProgressCallback(re,find_progress,job,&err);
        job->until=worked_us()+3000000;
        while (!g_atomic_int_get(&job->cancelled) && uregex_findNext(re,&err)) {
            if (job->regex && worked_us()>=job->until) { job->issue="Search timed out"; break; }
            int a=uregex_start(re,0,&err),b=uregex_end(re,0,&err);
            if (a<b && !record_hit(job,a,b)) break;
        }
    }
    else if (job->regex) job->issue="Invalid pattern";
    if (re) uregex_close(re);
    if (!job->issue && U_FAILURE(err)) job->issue=err==U_REGEX_STOPPED_BY_CALLER?"Search timed out":"Search failed";
}

static void *run_find(void *data) {
    FindJob *job=data;
    if (!plain_find(job)) icu_find(job);
    free_input(&job->input);
    if (job->issue) g_array_set_size(job->hits,0);
    g_atomic_int_set(&job->done,1);
    g_atomic_rc_box_release_full(job,free_find);
    return NULL;
}
