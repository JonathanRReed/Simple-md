// Text Services sees the same UTF-16 mirror and selection as UI Automation.
// Grant locks only on the editor thread, while Blood can service callbacks.
#include <msctf.h>
#include <olectl.h>
extern "C" u64 blood_ui_editor_boundary(u64,u64);
#include <textstor.h>
#include <wrl/client.h>
using Microsoft::WRL::ComPtr;
struct Store final : ITextStoreACP, ITfContextOwnerCompositionSink {
    std::atomic<ULONG> refs{1};
    ComPtr<ITextStoreACPSink> sink;
    DWORD mask=0, lock=0, pending=0;
    u64 host,box;
    bool marked=false;
    explicit Store(u64 id):host(id),box(editor_document(id)) {}
    bool valid() const {
        auto s=surface(host);
        return s && s->polling && box && editor_document(host)==box && editor_text(host);
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG n=--refs;
        if (!n) delete this;
        return n;
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id,void **p) override {
        *p=nullptr;
        if (id==IID_IUnknown || id==__uuidof(ITextStoreACP)) *p=static_cast<ITextStoreACP *>(this);
        if (id==__uuidof(ITfContextOwnerCompositionSink)) *p=static_cast<ITfContextOwnerCompositionSink *>(this);
        if (!*p) return E_NOINTERFACE;
        AddRef();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE AdviseSink(REFIID id,IUnknown *p,DWORD flags) override {
        if (id!=__uuidof(ITextStoreACPSink)) return E_INVALIDARG;
        ComPtr<ITextStoreACPSink> next;
        if (!p || FAILED(p->QueryInterface(IID_PPV_ARGS(&next)))) return E_NOINTERFACE;
        if (sink && sink.Get()!=next.Get()) return CONNECT_E_ADVISELIMIT;
        sink=next; mask=flags;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE UnadviseSink(IUnknown *p) override {
        ComPtr<ITextStoreACPSink> old;
        if (!sink || !p || FAILED(p->QueryInterface(IID_PPV_ARGS(&old))) || old.Get()!=sink.Get()) return CONNECT_E_NOCONNECTION;
        sink.Reset();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE RequestLock(DWORD flags,HRESULT *result) override {
        if (!sink || !valid()) return E_FAIL;
        if (lock) {
            if (flags&TS_LF_SYNC) *result=TS_E_SYNCHRONOUS;
            else { pending|=flags; *result=TS_S_ASYNC; }
            return S_OK;
        }
        auto current=sink;
        lock=flags;
        *result=current->OnLockGranted(flags);
        if (pending && sink && valid()) {
            lock=pending;
            pending=0;
            current->OnLockGranted(lock);
        }
        lock=0;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetStatus(TS_STATUS *out) override {
        *out={0,TS_SS_NOHIDDENTEXT};
        return S_OK;
    }
    bool range(LONG a,LONG b) const {
        return valid() && a>=0 && a<=b && size_t(b)<=editor_text(host)->size() &&
               blood_ui_editor_boundary(host,a) && blood_ui_editor_boundary(host,b);
    }
    HRESULT STDMETHODCALLTYPE QueryInsert(LONG a,LONG b,ULONG n,LONG *start,LONG *end) override {
        if (!range(a,b) || n>ULONG(LONG_MAX-a)) return TS_E_INVALIDPOS;
        *start=a; *end=a+n;
        return S_OK;
    }
    u64 op(u64 kind,u64 at=0,u64 n=0,float *rect=nullptr) {
        return editor_op(host,kind,at,n,nullptr,0,rect);
    }
    HRESULT STDMETHODCALLTYPE GetSelection(ULONG index,ULONG n,TS_SELECTION_ACP *sel,ULONG *used) override {
        *used=0;
        if (!lock || !valid()) return TS_E_NOLOCK;
        if (!n || (index && index!=ULONG(TS_DEFAULT_SELECTION))) return S_OK;
        LONG a=LONG(op(6)),b=a+LONG(op(7));
        if (!range(a,b)) return TS_E_INVALIDPOS;
        *sel={a,b,{TS_AE_END,FALSE}};
        *used=1;
        return S_OK;
    }
    bool writable() const { return (lock&TS_LF_READWRITE)==TS_LF_READWRITE && valid(); }
    HRESULT STDMETHODCALLTYPE SetSelection(ULONG n,const TS_SELECTION_ACP *sel) override {
        if (!writable()) return TS_E_NOLOCK;
        if (n!=1 || !range(sel->acpStart,sel->acpEnd)) return TS_E_INVALIDPOS;
        if (marked && op(8)!=INT64_MAX) {
            if (op(18,sel->acpStart,sel->acpEnd-sel->acpStart)!=1) return TS_E_INVALIDPOS;
        } else if (op(5,sel->acpStart,sel->acpEnd-sel->acpStart)!=1) return TS_E_INVALIDPOS;
        hand_over();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetText(LONG a,LONG b,WCHAR *text,ULONG cap,ULONG *used,
                                      TS_RUNINFO *runs,ULONG count,ULONG *returned,LONG *next) override {
        if (!lock || !valid()) return TS_E_NOLOCK;
        if (b==-1) b=LONG(editor_text(host)->size());
        if (!range(a,b)) return TS_E_INVALIDPOS;
        ULONG n=cap?std::min(cap,ULONG(b-a)):ULONG(b-a);
        if (cap && n && !blood_ui_editor_boundary(host,a+n)) --n;
        if (used) *used=cap?n:0;
        if (cap && n) memcpy(text,editor_text(host)->data()+a,n*sizeof(WCHAR));
        if (returned) *returned=count && n ? 1 : 0;
        if (count && n) runs[0]={n,TS_RT_PLAIN};
        *next=a+n;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE SetText(DWORD,LONG a,LONG b,const WCHAR *text,ULONG n,TS_TEXTCHANGE *change) override {
        if (!writable()) return TS_E_NOLOCK;
        if (!range(a,b) || n>1048576 || (n && (!text || wmemchr(text,0,n)))) return TS_E_INVALIDPOS;
        if (editor_op(host,marked?2:1,a,b-a,text,n,nullptr)!=1) return E_FAIL;
        if (change) *change={a,b,a+LONG(n)};
        hand_over();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE InsertTextAtSelection(DWORD flags,const WCHAR *text,ULONG n,LONG *a,LONG *b,TS_TEXTCHANGE *change) override {
        TS_SELECTION_ACP sel;
        ULONG used;
        if (FAILED(GetSelection(0,1,&sel,&used)) || !used) return TS_E_NOSELECTION;
        if (!(flags&TS_IAS_QUERYONLY)) {
            HRESULT result=SetText(0,sel.acpStart,sel.acpEnd,text,n,change);
            if (FAILED(result)) return result;
        }
        if (a) *a=sel.acpStart;
        if (b) *b=(flags&TS_IAS_QUERYONLY)?sel.acpEnd:sel.acpStart+LONG(n);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetEndACP(LONG *end) override {
        if (!lock || !valid()) return TS_E_NOLOCK;
        *end=LONG(editor_text(host)->size());
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetActiveView(TsViewCookie *v) override { *v=1; return S_OK; }
    HRESULT STDMETHODCALLTYPE GetWnd(TsViewCookie,HWND *out) override {
        auto s=surface(host);
        *out=s?s->hwnd:nullptr;
        return *out?S_OK:E_FAIL;
    }
    HRESULT STDMETHODCALLTYPE GetScreenExt(TsViewCookie,RECT *r) override {
        HWND hwnd;
        if (FAILED(GetWnd(1,&hwnd)) || !GetClientRect(hwnd,r)) return E_FAIL;
        MapWindowPoints(hwnd,nullptr,(POINT *)r,2);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetTextExt(TsViewCookie,LONG a,LONG b,RECT *r,BOOL *clip) override {
        if (!lock || !valid()) return TS_E_NOLOCK;
        float rect[4];
        if (!range(a,b) || op(13,a,b-a,rect)==INT64_MAX) return TS_E_NOLAYOUT;
        auto s=surface(host);
        float z=s->scale;
        *r={LONG(rect[0]*z),LONG(rect[1]*z),LONG((rect[0]+rect[2])*z),LONG((rect[1]+rect[3])*z)};
        MapWindowPoints(s->hwnd,nullptr,(POINT *)r,2);
        *clip=FALSE;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetACPFromPoint(TsViewCookie,const POINT *point,DWORD,LONG *pos) override {
        if (!lock || !valid()) return TS_E_NOLOCK;
        auto s=surface(host);
        POINT p=*point;
        ScreenToClient(s->hwnd,&p);
        float rect[4]={p.x/s->scale,p.y/s->scale};
        auto hit=op(11,0,0,rect);
        if (hit>editor_text(host)->size()) return TS_E_INVALIDPOINT;
        *pos=LONG(hit);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE OnStartComposition(ITfCompositionView *,BOOL *ok) override {
        *ok=valid() && !marked;
        if (*ok) marked=true;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE OnUpdateComposition(ITfCompositionView *,ITfRange *) override { return S_OK; }
    HRESULT STDMETHODCALLTYPE OnEndComposition(ITfCompositionView *) override {
        if (marked && valid() && op(8)!=INT64_MAX) op(4);
        marked=false;
        hand_over();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetFormattedText(LONG,LONG,IDataObject **) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE GetEmbedded(LONG,REFGUID,REFIID,IUnknown **) override { return TS_E_NOOBJECT; }
    HRESULT STDMETHODCALLTYPE QueryInsertEmbedded(const GUID *,const FORMATETC *,BOOL *ok) override { *ok=FALSE; return S_OK; }
    HRESULT STDMETHODCALLTYPE InsertEmbedded(DWORD,LONG,LONG,IDataObject *,TS_TEXTCHANGE *) override { return TS_E_FORMAT; }
    HRESULT STDMETHODCALLTYPE InsertEmbeddedAtSelection(DWORD,IDataObject *,LONG *,LONG *,TS_TEXTCHANGE *) override { return TS_E_FORMAT; }
    HRESULT STDMETHODCALLTYPE RequestSupportedAttrs(DWORD,ULONG,const TS_ATTRID *) override { return S_OK; }
    HRESULT STDMETHODCALLTYPE RequestAttrsAtPosition(LONG,ULONG,const TS_ATTRID *,DWORD) override { return S_OK; }
    HRESULT STDMETHODCALLTYPE RequestAttrsTransitioningAtPosition(LONG,ULONG,const TS_ATTRID *,DWORD) override { return S_OK; }
    HRESULT STDMETHODCALLTYPE FindNextAttrTransition(LONG,LONG stop,ULONG,const TS_ATTRID *,DWORD,LONG *next,BOOL *found,LONG *offset) override {
        *next=stop; *found=FALSE; *offset=0; return S_OK;
    }
    HRESULT STDMETHODCALLTYPE RetrieveRequestedAttrs(ULONG,TS_ATTRVAL *,ULONG *count) override { *count=0; return S_OK; }
};

// One focused client on the UI thread. No TSF objects on the reading path.
struct Services {
    ComPtr<ITfThreadMgr> thread;
    ComPtr<ITfKeystrokeMgr> keys;
    ComPtr<ITfDocumentMgr> document,before; // The window's own input has the focus outside the editor.
    ComPtr<Store> store;
    TfClientId client=0;
    u64 activeHost=0,activeBox=0;
    void detach() {
        if (store) store->box=0;
        if (document) {
            thread->SetFocus(before.Get());
            document->Pop(TF_POPF_ALL);
        }
        document.Reset();
        before.Reset();
        store.Reset();
        activeHost=activeBox=0;
    }
    ~Services() {
        detach();
        if (thread) thread->Deactivate();
    }
    void focus(u64 host) {
        u64 box=in_field(*surface(host))?0:editor_document(host);
        if (activeHost==host && activeBox==box) return;
        detach();
        if (!box) return;
        activeHost=host;
        activeBox=box;
        if (!thread) {
            static HMODULE module=LoadLibraryExW(L"msctf.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
            using Create=HRESULT (WINAPI *)(ITfThreadMgr **);
            auto make=module?(Create)(void *)GetProcAddress(module,"TF_CreateThreadMgr"):nullptr;
            if (!make || FAILED(make(&thread)) || FAILED(thread->Activate(&client))) { thread.Reset(); return; }
            thread.As(&keys);
        }
        thread->GetFocus(&before);
        if (FAILED(thread->CreateDocumentMgr(&document))) return;
        store.Attach(new Store(host));
        ComPtr<ITfContext> context;
        TfEditCookie cookie;
        if (FAILED(document->CreateContext(client,0,static_cast<ITextStoreACP *>(store.Get()),&context,&cookie)) ||
            FAILED(document->Push(context.Get())) || FAILED(thread->SetFocus(document.Get()))) {
            document.Reset();
            store.Reset();
        }
    }
    bool filter(const MSG &msg) {
        if (!store || !keys || !store->valid() || msg.hwnd!=surface(store->host)->hwnd) return false;
        BOOL eat=FALSE;
        if (msg.message==WM_KEYDOWN && SUCCEEDED(keys->TestKeyDown(msg.wParam,msg.lParam,&eat)) && eat)
            return SUCCEEDED(keys->KeyDown(msg.wParam,msg.lParam,&eat)) && eat;
        if (msg.message==WM_KEYUP && SUCCEEDED(keys->TestKeyUp(msg.wParam,msg.lParam,&eat)) && eat)
            return SUCCEEDED(keys->KeyUp(msg.wParam,msg.lParam,&eat)) && eat;
        return false;
    }
};
static Services services;
