// UI Automation is optional on Wine. Each range keeps the text it was
// created against. A stale range must never move the cursor in a new tab.
#include <uiautomationcore.h>
#include <uiautomationclient.h>
#include <oleauto.h>
#include <atomic>
#include <memory>
#include <cwctype>
extern const wstring *editor_text(u64);
extern u64 editor_document(u64);
static HMODULE automation() {
    static HMODULE module = LoadLibraryExW(L"uiautomationcore.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
    return module;
}
struct Document;
struct Range final : ITextRangeProvider {
    std::atomic<ULONG> refs{1};
    Document *doc;
    int a, b;
    Range(Document *owner, int start, int end);
    ~Range();
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG n = --refs;
        if (!n) delete this;
        return n;
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id, void **p) override {
        *p = nullptr;
        if (id != IID_IUnknown && id != __uuidof(ITextRangeProvider)) return E_NOINTERFACE;
        *p = static_cast<ITextRangeProvider *>(this);
        AddRef();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE Clone(ITextRangeProvider **out) override { *out = new Range(doc,a,b); return S_OK; }
    HRESULT STDMETHODCALLTYPE Compare(ITextRangeProvider *other, BOOL *out) override {
        auto r = dynamic_cast<Range *>(other);
        *out = r && r->doc == doc && a == r->a && b == r->b;
        return S_OK;
    }
    int &edge(TextPatternRangeEndpoint side) { return side == TextPatternRangeEndpoint_Start ? a : b; }
    void move_edge(TextPatternRangeEndpoint side, int pos) {
        edge(side) = pos;
        if (a > b) a = b = pos;
    }
    HRESULT STDMETHODCALLTYPE CompareEndpoints(TextPatternRangeEndpoint side, ITextRangeProvider *other,
                                               TextPatternRangeEndpoint which, int *out) override {
        auto r = dynamic_cast<Range *>(other);
        if (!r || r->doc != doc) return E_INVALIDARG;
        *out = edge(side) - r->edge(which);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE MoveEndpointByRange(TextPatternRangeEndpoint side, ITextRangeProvider *other,
                                                  TextPatternRangeEndpoint which) override {
        auto r = dynamic_cast<Range *>(other);
        if (!r || r->doc != doc) return E_INVALIDARG;
        move_edge(side, r->edge(which));
        return S_OK;
    }
    bool stop(int pos, TextUnit unit);
    int step(int pos, TextUnit unit, int delta, int *moved);
    HRESULT STDMETHODCALLTYPE ExpandToEnclosingUnit(TextUnit unit) override;
    HRESULT STDMETHODCALLTYPE MoveEndpointByUnit(TextPatternRangeEndpoint side, TextUnit unit,
                                                 int count, int *moved) override {
        move_edge(side, step(edge(side), unit, count, moved));
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE Move(TextUnit unit, int count, int *moved) override {
        if (!count) { *moved=0; return S_OK; }
        bool collapsed = a == b;
        if (!collapsed) ExpandToEnclosingUnit(unit);
        a = b = step(a, unit, count, moved);
        if (!collapsed) ExpandToEnclosingUnit(unit);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetText(int max, BSTR *value) override;
    HRESULT STDMETHODCALLTYPE FindText(BSTR word, BOOL back, BOOL fold, ITextRangeProvider **out) override;
    HRESULT STDMETHODCALLTYPE Select() override;
    HRESULT STDMETHODCALLTYPE AddToSelection() override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE RemoveFromSelection() override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE ScrollIntoView(BOOL) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE GetEnclosingElement(IRawElementProviderSimple **out) override;
    HRESULT STDMETHODCALLTYPE GetBoundingRectangles(SAFEARRAY **out) override;
    HRESULT STDMETHODCALLTYPE GetChildren(SAFEARRAY **out) override {
        *out = SafeArrayCreateVector(VT_UNKNOWN,0,0);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetAttributeValue(TEXTATTRIBUTEID, VARIANT *v) override { VariantInit(v); return S_OK; }
    HRESULT STDMETHODCALLTYPE FindAttribute(TEXTATTRIBUTEID, VARIANT, BOOL, ITextRangeProvider **out) override {
        *out = nullptr;
        return S_OK;
    }
};
struct Document final : IRawElementProviderSimple, ITextProvider, IInvokeProvider,
                        IRawElementProviderFragment, IRawElementProviderFragmentRoot {
    std::atomic<ULONG> refs{1};
    HWND hwnd;
    u64 host, focus, box;
    DWORD thread = GetCurrentThreadId();
    bool editing;
    wstring text;
    vector<Voice> voices;
    double scale=1;
    Document(HWND window, u64 id, const wstring &labels, u64 item) : hwnd(window), host(id), focus(item) {
        auto source = editor_text(host);
        box = editor_document(host);
        editing = source != nullptr;
        text = source ? *source : labels;
        if (auto s=surface(host)) { voices=s->voices; scale=s->scale; }
    }
    bool current() const {
        if (thread != GetCurrentThreadId() || !IsWindow(hwnd) || u64(GetWindowLongPtrW(hwnd, GWLP_USERDATA)) != host)
            return false;
        auto s = surface(host);
        if (!s || s->hwnd != hwnd || !s->polling || editor_document(host) != box) return false;
        auto source = editor_text(host);
        return editing ? source && *source == text : !source && s->labels == text;
    }
    u64 request(u64 op, u64 at=0, u64 len=0, float *box=nullptr) const {
        if (!editing || !current()) return INT64_MAX;
        return editor_op(host, op, at, len, nullptr, 0, box);
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG n = --refs;
        if (!n) delete this;
        return n;
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id, void **p) override {
        *p = nullptr;
        if (id == IID_IUnknown || id == __uuidof(IRawElementProviderSimple))
            *p = static_cast<IRawElementProviderSimple *>(this);
        if (id == __uuidof(IRawElementProviderFragment)) *p = static_cast<IRawElementProviderFragment *>(this);
        if (id == __uuidof(IRawElementProviderFragmentRoot)) *p = static_cast<IRawElementProviderFragmentRoot *>(this);
        if (id == __uuidof(ITextProvider)) *p = static_cast<ITextProvider *>(this);
        if (id == __uuidof(IInvokeProvider) && focus) *p = static_cast<IInvokeProvider *>(this);
        if (!*p) return E_NOINTERFACE;
        AddRef();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE get_ProviderOptions(ProviderOptions *out) override {
        *out = ProviderOptions(ProviderOptions_ServerSideProvider | ProviderOptions_UseComThreading);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE get_HostRawElementProvider(IRawElementProviderSimple **out) override {
        using Host = HRESULT (WINAPI *)(HWND, IRawElementProviderSimple **);
        auto get = (Host)(void *)GetProcAddress(automation(), "UiaHostProviderFromHwnd");
        *out = nullptr;
        return get ? get(hwnd, out) : S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetPatternProvider(PATTERNID pattern, IUnknown **out) override {
        *out = nullptr;
        if (pattern == UIA_TextPatternId) *out = static_cast<ITextProvider *>(this);
        if (pattern == UIA_InvokePatternId && focus) *out = static_cast<IInvokeProvider *>(this);
        if (*out) AddRef();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE Invoke() override {
        if (!current() || !focus || surface(host)->focus != focus) return E_FAIL;
        event(*surface(host), UI_EV_A11Y_ACTION, UI_A11Y_ACT_PRESS, int(focus), int(focus >> 32));
        hand_over();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetPropertyValue(PROPERTYID prop, VARIANT *v) override {
        VariantInit(v);
        if (prop == UIA_ControlTypePropertyId) {
            v->vt = VT_I4;
            v->lVal = editing ? UIA_EditControlTypeId : UIA_DocumentControlTypeId;
        } else if (prop == UIA_HasKeyboardFocusPropertyId || prop == UIA_IsKeyboardFocusablePropertyId) {
            v->vt = VT_BOOL;
            v->boolVal = prop == UIA_IsKeyboardFocusablePropertyId || (!focus && ::GetFocus() == hwnd) ? VARIANT_TRUE : VARIANT_FALSE;
        } else if (prop == UIA_NamePropertyId) {
            v->vt = VT_BSTR;
            v->bstrVal = SysAllocString(editing ? L"Markdown editor" : L"Markdown document");
        }
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE Navigate(NavigateDirection dir, IRawElementProviderFragment **out) override;
    HRESULT STDMETHODCALLTYPE GetRuntimeId(SAFEARRAY **out) override { *out=nullptr; return S_OK; }
    HRESULT STDMETHODCALLTYPE get_BoundingRectangle(UiaRect *out) override {
        RECT r;
        if (!GetWindowRect(hwnd,&r)) return E_FAIL;
        *out={double(r.left),double(r.top),double(r.right-r.left),double(r.bottom-r.top)};
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetEmbeddedFragmentRoots(SAFEARRAY **out) override { *out=nullptr; return S_OK; }
    HRESULT STDMETHODCALLTYPE SetFocus() override {
        if (!current()) return E_FAIL;
        ::SetFocus(hwnd);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE get_FragmentRoot(IRawElementProviderFragmentRoot **out) override {
        *out=this; AddRef(); return S_OK;
    }
    HRESULT STDMETHODCALLTYPE ElementProviderFromPoint(double x,double y,IRawElementProviderFragment **out) override;
    HRESULT STDMETHODCALLTYPE GetFocus(IRawElementProviderFragment **out) override;
    HRESULT STDMETHODCALLTYPE get_DocumentRange(ITextRangeProvider **out) override {
        *out = new Range(this,0,text.size());
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE get_SupportedTextSelection(SupportedTextSelection *out) override {
        *out = editing ? SupportedTextSelection_Single : SupportedTextSelection_None;
        return S_OK;
    }
    HRESULT one(SAFEARRAY **out, u64 a, u64 b) {
        bool valid = a <= b && b <= text.size();
        *out = SafeArrayCreateVector(VT_UNKNOWN,0,valid);
        if (!*out) return E_OUTOFMEMORY;
        if (!valid) return S_OK;
        LONG index = 0;
        auto range = new Range(this,a,b);
        HRESULT result = SafeArrayPutElement(*out, &index, static_cast<ITextRangeProvider *>(range));
        range->Release();
        return result;
    }
    HRESULT STDMETHODCALLTYPE GetSelection(SAFEARRAY **out) override {
        u64 at = request(6);
        return one(out,at,at + request(7));
    }
    HRESULT STDMETHODCALLTYPE GetVisibleRanges(SAFEARRAY **out) override {
        return editing ? one(out,request(9),request(10)) : one(out,0,text.size());
    }
    HRESULT STDMETHODCALLTYPE RangeFromChild(IRawElementProviderSimple *, ITextRangeProvider **out) override {
        *out = nullptr;
        return E_INVALIDARG;
    }
    HRESULT STDMETHODCALLTYPE RangeFromPoint(UiaPoint point, ITextRangeProvider **out) override {
        *out = nullptr;
        if (!current()) return E_FAIL;
        POINT pt{LONG(point.x), LONG(point.y)};
        ScreenToClient(hwnd, &pt);
        float scale = surface(host)->scale;
        float box[4] = {pt.x / scale, pt.y / scale};
        auto pos = request(11,0,0,box);
        if (pos <= text.size()) *out = new Range(this,pos,pos);
        return S_OK;
    }
};
#include "fragments.inc"
Range::Range(Document *owner, int start, int end) : doc(owner), a(start), b(end) { doc->AddRef(); }
Range::~Range() { doc->Release(); }
bool Range::stop(int i, TextUnit unit) {
    auto &s = doc->text;
    if (i <= 0 || i >= int(s.size())) return true;
    if (IS_LOW_SURROGATE(s[i]) || (s[i] == '\n' && s[i-1] == '\r')) return false;
    if (unit == TextUnit_Character) {
        WORD kind=0;
        GetStringTypeW(CT_CTYPE3,&s[i],1,&kind);
        return !(kind&C3_NONSPACING) && s[i]!=0x200d && s[i-1]!=0x200d && s[i]!=0xfe0f;
    }
    if (unit == TextUnit_Word || unit == TextUnit_Format) return iswspace(s[i-1]) && !iswspace(s[i]);
    if (unit == TextUnit_Line || unit == TextUnit_Paragraph) return s[i-1] == '\n' || s[i-1] == '\r';
    return false;
}
int Range::step(int i, TextUnit unit, int delta, int *moved) {
    int dir = delta < 0 ? -1 : 1;
    *moved = 0;
    while (*moved != delta && (dir < 0 ? i > 0 : i < int(doc->text.size()))) {
        i += dir;
        if (stop(i,unit)) *moved += dir;
    }
    return i;
}
HRESULT Range::ExpandToEnclosingUnit(TextUnit unit) {
    while (!stop(a,unit)) --a;
    int moved;
    b = step(a,unit,1,&moved);
    return S_OK;
}
HRESULT Range::GetText(int max, BSTR *out) {
    int end = max < 0 ? b : a + std::min(max, b-a);
    if (end > a && IS_HIGH_SURROGATE(doc->text[end-1])) --end;
    *out = SysAllocStringLen(doc->text.data()+a,end-a);
    return *out ? S_OK : E_OUTOFMEMORY;
}
HRESULT Range::FindText(BSTR word, BOOL back, BOOL fold, ITextRangeProvider **out) {
    *out = nullptr;
    int n = SysStringLen(word);
    if (n <= 0 || n > b-a) return S_OK;
    for (int k = 0; k <= b-a-n; ++k) {
        int i = back ? b-n-k : a+k;
        if (CompareStringOrdinal(doc->text.data()+i,n,word,n,fold) == CSTR_EQUAL) {
            *out = new Range(doc,i,i+n);
            break;
        }
    }
    return S_OK;
}
HRESULT Range::Select() {
    if (doc->request(8)!=INT64_MAX || doc->request(5,a,b-a) != 1) return E_FAIL;
    SetFocus(doc->hwnd);
    hand_over();
    return S_OK;
}
HRESULT Range::GetEnclosingElement(IRawElementProviderSimple **out) {
    *out = doc;
    doc->AddRef();
    return S_OK;
}
HRESULT Range::GetBoundingRectangles(SAFEARRAY **out) {
    vector<double> boxes;
    if (!doc->current()) return E_FAIL;
    POINT origin{};
    ClientToScreen(doc->hwnd,&origin);
    float scale=surface(doc->host)->scale;
    u64 start=std::max<u64>(a,doc->request(9)),end=std::min<u64>(b,doc->request(10));
    while (start<=end && boxes.size()<16384) {
        float box[4]{};
        u64 next=doc->request(12,start,end-start,box);
        if (next==INT64_MAX) break;
        boxes.insert(boxes.end(), {origin.x+box[0]*scale,origin.y+box[1]*scale,box[2]*scale,box[3]*scale});
        if (next>=end) break;
        start=next>start ? next : start+1;
        while (start<end && (doc->text[start]=='\r' || doc->text[start]=='\n')) ++start;
    }
    *out=SafeArrayCreateVector(VT_R8,0,boxes.size());
    if (!*out) return E_OUTOFMEMORY;
    for (LONG i=0;i<LONG(boxes.size());++i) SafeArrayPutElement(*out,&i,&boxes[i]);
    return S_OK;
}
static LRESULT accessible(Surface &s, u64 host, WPARAM wp, LPARAM lp) {
    using Return = LRESULT (WINAPI *)(HWND, WPARAM, LPARAM, IRawElementProviderSimple *);
    auto send = (Return)(void *)GetProcAddress(automation(), "UiaReturnRawElementProvider");
    if (!send) return 0;
    auto doc = new Document(s.hwnd,host,s.labels,s.focus);
    auto result = send(s.hwnd,wp,lp,doc);
    doc->Release();
    return result;
}
extern "C" void sm_announce(u64 host, const u8 *words, size_t n, u32 urgent) {
    auto s = surface(host);
    if (!s || !s->visible || !IsWindowVisible(s->hwnd) || !n || !automation()) return;
    using Raise = HRESULT (WINAPI *)(IRawElementProviderSimple *, NotificationKind, NotificationProcessing, BSTR, BSTR);
    static auto raise = (Raise)(void *)GetProcAddress(automation(), "UiaRaiseNotificationEvent");
    // Document snapshots the text. Avoid copying a large note when nobody is listening.
    using Listening = BOOL (WINAPI *)();
    static auto listening = (Listening)(void *)GetProcAddress(automation(), "UiaClientsAreListening");
    if (!raise || (listening && !listening())) return;
    auto text = wide(words,n);
    BSTR message = SysAllocStringLen(text.data(),text.size());
    BSTR activity = SysAllocString(L"SimpleMD.Notice");
    if (message && activity) {
        auto doc = new Document(s->hwnd,host,s->labels,s->focus);
        raise(doc, NotificationKind_Other, urgent ? NotificationProcessing_ImportantAll : NotificationProcessing_All,
              message, activity);
        doc->Release();
    }
    SysFreeString(activity);
    SysFreeString(message);
}
#include "../shared/speech.h"
static void append_words(void *out, const char *words, size_t n) {
    static_cast<string *>(out)->append(words,n);
}
extern "C" u64 blood_ui_a11y_update(u64 host, const A11yNode *nodes, u64 count, const u64 *, u64,
                                    const u8 *bytes, u64 n, u64 focus, u64) {
    auto s = surface(host);
    if (!s) return 0;
    string words;
    if (!spoken_labels(nodes,count,bytes,n,&words,append_words)) return 0;
    s->labels=wide(words.data(),words.size());
    s->voices.clear();
    std::map<u64,std::pair<float,float>> offsets;
    for (u64 i=0;i<count;i++) {
        auto node=nodes[i];
        auto parent=offsets.find(node.parent);
        if (parent!=offsets.end()) {
            node.x+=parent->second.first;
            node.y+=parent->second.second;
        }
        offsets[node.id]={node.x,node.y};
        if (node.label_len) s->voices.push_back({node,wide(bytes+node.label_at,node.label_len)});
    }
    s->focus = focus;
    return 1;
}
