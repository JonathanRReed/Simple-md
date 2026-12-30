// The desk validates all UTF-16 offsets against the current note before editing.
extern "C" u64 blood_ui_clipboard_read(u64,u8 *,u64);
extern "C" u64 blood_ui_clipboard_write(u64,const u8 *,u64);
static void find_changed(Surface &s,u64 host) {
    if (!s.find.replace) {
        s.find.reset();
        post(1,76,host);
    }
    if (s.hwnd) InvalidateRect(s.hwnd,nullptr,FALSE);
}
extern "C" void sm_search(u64 host,u32 open) {
    if (auto s=surface(host)) {
        if (!open) { s->find.reset(); s->find={}; }
        s->find.open=open;
        s->find.all=true;
        s->find.replace=false;
    }
}
extern "C" void sm_find_seed(u64 host,const u8 *data,size_t n) {
    if (auto s=surface(host)) {
        s->find.query=wide(data,n);
        if (n) find_changed(*s,host);
    }
}
extern "C" u32 sm_begin_search(u64 host,u64,u64) {
    auto s=surface(host);
    if (!s) return 0;
    auto &f=s->find;
    f.reset();
    if (f.query.size()>2048) f.issue=L"Too long";
    else if (!f.query.empty()) {
        f.scan=std::make_shared<FindJob>();
        f.scan->query=f.query;
        f.scan->exact=f.exact;
    }
    return f.scan!=nullptr;
}

// Keep the prefix across pieces, even when a match straddles a UTF-8 split.
// Use the system case mapping for both the ASCII table and the wide fallback.
static void scan_text(FindJob &job) {
    Literal word;
    wchar_t ascii[128];
    for (int i=0;i<128;i++) ascii[i]=wchar_t(i);
    if (!job.exact) {
        CharLowerBuffW(ascii,128);
        CharLowerBuffW(job.query.data(),job.query.size());
    }
    std::copy(job.query.begin(),job.query.end(),word.query);
    literal_start(&word,job.query.size());
    size_t at=0;
    for (auto p=job.input.head;p;p=p->next) {
        if (job.cancelled) return;
        bool plain=std::all_of(p->data,p->data+p->size,[](unsigned char c){ return c<128; });
        wstring text;
        if (!plain) {
            text=wide(p->data,p->size);
            if (text.empty()) { job.issue=L"Search failed"; return; }
            if (!job.exact) CharLowerBuffW(text.data(),text.size());
        }
        size_t n=plain?p->size:text.size();
        for (size_t i=0;i<n;i++) {
            if (!(i%16384) && job.cancelled) return;
            ++at;
            if (!literal_next(&word,plain?ascii[(unsigned char)p->data[i]]:text[i])) continue;
            if (job.hits.size()>=200000) { job.issue=L"Limit reached"; return; }
            job.hits.push_back(at-word.size);
            job.hits.push_back(at);
        }
    }
}
static void run_find(std::shared_ptr<FindJob> job) {
    try { scan_text(*job); }
    catch (const std::bad_alloc &) { job->issue=L"Search failed"; }
    free_input(&job->input);
    if (!job->issue.empty()) job->hits.clear();
    job->done=true;
}
extern "C" u32 sm_search_chunk(u64 host,const u8 *data,size_t n,u32 last) {
    auto s=surface(host);
    if (!s || !s->find.scan) return 0;
    auto &f=s->find;
    if (copy_input(&f.scan->input,data,n,last)) {
        if (!last) return 1;
        try {
            std::thread(run_find,f.scan).detach();
            return 1;
        } catch (const std::system_error &) {}
    }
    f.reset();
    f.issue=L"Search failed";
    if (s->hwnd) InvalidateRect(s->hwnd,nullptr,FALSE);
    return 0;
}
extern "C" u64 sm_matches(u64 host,u64 offset,u64 *out,size_t cap) {
    auto s=surface(host);
    if (!s) return 0;
    auto &f=s->find;
    if (f.scan) {
        if (!f.scan->done) return UINT64_MAX;
        f.hits=std::move(f.scan->hits);
        f.issue=std::move(f.scan->issue);
        f.scan.reset();
        f.ready=true;
        if (s->hwnd) InvalidateRect(s->hwnd,nullptr,FALSE);
    }
    auto &hits=f.hits;
    if (offset<hits.size()/2) std::copy_n(hits.data()+2*offset,std::min(cap,hits.size()-2*offset),out);
    return hits.size()/2;
}
extern "C" u32 sm_search_ready(u64 host) { auto s=surface(host); return s && s->find.ready; }
extern "C" void sm_find_count(u64 host,u64 at,u64) {
    if (auto s=surface(host)) {
        auto &f=s->find;
        for (size_t i=0;i<f.hits.size();i+=2) if (f.hits[i]==at) { f.match=int(i/2+1); break; }
        if (s->hwnd) InvalidateRect(s->hwnd,nullptr,FALSE);
    }
}
extern "C" u64 sm_replacement(u64 host,u64,u8 *out,size_t cap) {
    auto s=surface(host);
    if (!s) return 0;
    auto &v=s->find.replacement;
    auto bytes=utf8(v.data(),v.size());
    if (bytes.size()<=cap) memcpy(out,bytes.data(),bytes.size());
    return bytes.size();
}
static void find_insert(Surface &s,u64 host,const wstring &value) {
    auto &f=s.find;
    auto &v=f.replace?f.replacement:f.query;
    if (value.empty() || value.find_first_of(L"\r\n")!=wstring::npos || (f.all?0:v.size())+value.size()>4096) return;
    if (f.all) v.clear();
    f.all=false;
    v+=value;
    find_changed(s,host);
}
extern "C" u32 sm_field_action(u64 host,int tag) {
    auto s=surface(host);
    if (!s || !s->find.open) return 0;
    auto &f=s->find;
    auto &v=f.replace?f.replacement:f.query;
    if (tag==13) f.all=true;
    else if (tag==10 || tag==57) {
        if (!f.all || v.empty()) return 1;
        auto value=utf8(v.data(),v.size());
        if (blood_ui_clipboard_write(host,(const u8 *)value.data(),value.size()) && tag==57) {
            v.clear();
            find_changed(*s,host);
        }
    } else if (tag==12) {
        u8 bytes[16384];
        auto n=blood_ui_clipboard_read(host,bytes,sizeof bytes);
        if (n<=sizeof bytes) find_insert(*s,host,wide(bytes,n));
    }
    return 1;
}
static void find_character(Surface &s,u64 host,u32 ch) {
    wstring value;
    if (ch>65535) {
        value+=wchar_t(0xd800+((ch-65536)>>10));
        ch=0xdc00+(ch&1023);
    }
    value+=wchar_t(ch);
    find_insert(s,host,value);
}
static bool find_key(Surface &s,u64 host,int key,int mods) {
    auto &f=s.find;
    auto &v=f.replace?f.replacement:f.query;
    if (key==VK_ESCAPE) command(host,79);
    else if (key==VK_RETURN || ((mods&1) && key=='G')) command(host,mods&2?81:80);
    else if (key==VK_TAB) { f.replace=!f.replace; f.all=true; }
    else if ((mods&1) && key=='A') f.all=true;
    else if ((mods&1) && (key=='C' || key=='X' || key=='V')) sm_field_action(host,key=='C'?10:key=='X'?57:12);
    else if (key==VK_BACK || key==VK_DELETE) {
        if (f.all) v.clear();
        if (!v.empty()) {
            if (IS_LOW_SURROGATE(v.back())) v.pop_back();
            if (!v.empty()) v.pop_back();
        }
        f.all=false;
        find_changed(s,host);
    } else if (mods&1) return false;
    if (s.hwnd) InvalidateRect(s.hwnd,nullptr,FALSE);
    return true;
}
#include "../shared/find_bar.h"
static void search_bar(Surface &s,u64 host,Canvas *c,int x,int y) {
    auto &f=s.find;
    int top=s.zen?0:32,w=int(s.w/s.scale)-FIND_TOOLS;
    if (!c) {
        if (x<w) { f.replace=y>=top+32; f.all=true; }
        else if (y<top+32) {
            int tag=find_navigation(x-w);
            if (tag) command(host,tag);
        } else if (x<w+54) { f.exact=!f.exact; f.reset(); post(1,76,host); }
        else command(host,x<w+148?77:78);
        return;
    }
    c->fill(0,top,w+FIND_TOOLS,64,c->bar);
    find_controls(c,w,top,f.replace,s.back,s.ink,(s.back&255)<140?0x98caff:0x225e96);
    for (int i=0;i<2;i++) {
        int row=top+i*32;
        auto &v=i?f.replacement:f.query;
        c->text(20,row,w-36,32,v.empty()?(i?L"Replace":L"Find"):v,v.empty()?c->muted:c->ink);
    }
    auto count=std::to_wstring(f.match)+L" of "+std::to_wstring(f.hits.size()/2);
    c->text(w,top,100,32,f.scan?L"Searching":f.issue.empty()?count:f.issue,c->muted,true);
    c->text(w,top+32,54,32,L"Aa",f.exact?c->accent:c->muted,true);
    c->text(w+54,top+32,94,32,L"Replace",c->ink,true);
    c->text(w+148,top+32,92,32,L"Replace all",c->ink,true);
}
