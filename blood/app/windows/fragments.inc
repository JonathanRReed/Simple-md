// A flat list in reading order, like the Linux host. Keep the document
// snapshot alive for as long as a UI Automation client holds one of its rows.
static int control_type(u8 role) {
    switch (role) {
    case UI_A11Y_ROLE_LIST_ITEM: return UIA_ListItemControlTypeId;
    case UI_A11Y_ROLE_LIST: return UIA_ListControlTypeId;
    case UI_A11Y_ROLE_BUTTON: return UIA_ButtonControlTypeId;
    case UI_A11Y_ROLE_SWITCH: return UIA_CheckBoxControlTypeId;
    case UI_A11Y_ROLE_TEXT_FIELD: return UIA_EditControlTypeId;
    case UI_A11Y_ROLE_LINK: return UIA_HyperlinkControlTypeId;
    case UI_A11Y_ROLE_IMAGE: return UIA_ImageControlTypeId;
    case UI_A11Y_ROLE_TABLE: return UIA_TableControlTypeId;
    case UI_A11Y_ROLE_CELL: return UIA_DataItemControlTypeId;
    default: return UIA_TextControlTypeId;
    }
}
static UiaRect position(Document *doc, size_t i) {
    auto &node=doc->voices[i].node;
    POINT p{};
    ClientToScreen(doc->hwnd,&p);
    return {p.x+node.x*doc->scale,p.y+node.y*doc->scale,node.w*doc->scale,node.h*doc->scale};
}
struct VoiceRow final : IRawElementProviderSimple, IRawElementProviderFragment, IInvokeProvider {
    std::atomic<ULONG> refs{1};
    Document *doc;
    size_t index;
    VoiceRow(Document *owner,size_t i):doc(owner),index(i) { doc->AddRef(); }
    ~VoiceRow() { doc->Release(); }
    bool active() const { return doc->focus && doc->focus==doc->voices[index].node.id; }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override {
        auto n=--refs;
        if (!n) delete this;
        return n;
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id,void **out) override {
        *out=nullptr;
        if (id==IID_IUnknown || id==__uuidof(IRawElementProviderSimple))
            *out=static_cast<IRawElementProviderSimple *>(this);
        if (id==__uuidof(IRawElementProviderFragment)) *out=static_cast<IRawElementProviderFragment *>(this);
        if (id==__uuidof(IInvokeProvider) && active()) *out=static_cast<IInvokeProvider *>(this);
        if (!*out) return E_NOINTERFACE;
        AddRef();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE get_ProviderOptions(ProviderOptions *out) override { return doc->get_ProviderOptions(out); }
    HRESULT STDMETHODCALLTYPE get_HostRawElementProvider(IRawElementProviderSimple **out) override {
        *out=nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetPatternProvider(PATTERNID id,IUnknown **out) override {
        *out=nullptr;
        if (id==UIA_InvokePatternId && active()) { *out=static_cast<IInvokeProvider *>(this); AddRef(); }
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE Invoke() override {
        if (!active() || !doc->current()) return E_FAIL;
        const auto &current=surface(doc->host)->voices;
        if (index>=current.size() || current[index].node.id!=doc->focus ||
            current[index].label!=doc->voices[index].label) return E_FAIL;
        return doc->Invoke();
    }
    HRESULT STDMETHODCALLTYPE GetPropertyValue(PROPERTYID prop,VARIANT *v) override {
        VariantInit(v);
        auto &item=doc->voices[index];
        if (prop==UIA_NamePropertyId) {
            v->vt=VT_BSTR; v->bstrVal=SysAllocString(item.label.c_str());
        } else if (prop==UIA_LocalizedControlTypePropertyId && item.node.role==UI_A11Y_ROLE_HEADING) {
            v->vt=VT_BSTR; v->bstrVal=SysAllocString(L"heading");
        } else if (prop==UIA_ControlTypePropertyId) {
            v->vt=VT_I4; v->lVal=control_type(item.node.role);
        } else if (prop==UIA_IsContentElementPropertyId || prop==UIA_IsControlElementPropertyId ||
                   prop==UIA_IsKeyboardFocusablePropertyId || prop==UIA_HasKeyboardFocusPropertyId ||
                   prop==UIA_IsEnabledPropertyId) {
            bool value=true;
            if (prop==UIA_IsEnabledPropertyId) value=!(item.node.flags&UI_A11Y_FLAG_DISABLED);
            if (prop==UIA_IsKeyboardFocusablePropertyId) value=active();
            if (prop==UIA_HasKeyboardFocusPropertyId) value=active() && ::GetFocus()==doc->hwnd;
            v->vt=VT_BOOL; v->boolVal=value ? VARIANT_TRUE : VARIANT_FALSE;
        }
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE Navigate(NavigateDirection dir,IRawElementProviderFragment **out) override {
        *out=nullptr;
        if (dir==NavigateDirection_Parent) { *out=doc; doc->AddRef(); }
        if (dir==NavigateDirection_PreviousSibling && index) *out=new VoiceRow(doc,index-1);
        if (dir==NavigateDirection_NextSibling && index+1<doc->voices.size()) *out=new VoiceRow(doc,index+1);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetRuntimeId(SAFEARRAY **out) override {
        auto id=doc->voices[index].node.id;
        LONG parts[]={3,LONG(id>>32),LONG(id)}; // UiaAppendRuntimeId, then the full node ID.
        *out=SafeArrayCreateVector(VT_I4,0,3);
        if (!*out) return E_OUTOFMEMORY;
        for (LONG i=0;i<3;++i) SafeArrayPutElement(*out,&i,&parts[i]);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE get_BoundingRectangle(UiaRect *out) override {
        *out=position(doc,index);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetEmbeddedFragmentRoots(SAFEARRAY **out) override { *out=nullptr; return S_OK; }
    HRESULT STDMETHODCALLTYPE SetFocus() override { return active() ? doc->SetFocus() : E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE get_FragmentRoot(IRawElementProviderFragmentRoot **out) override {
        return doc->get_FragmentRoot(out);
    }
};
HRESULT Document::Navigate(NavigateDirection dir,IRawElementProviderFragment **out) {
    *out=nullptr;
    if (!voices.empty()) {
        if (dir==NavigateDirection_FirstChild) *out=new VoiceRow(this,0);
        if (dir==NavigateDirection_LastChild) *out=new VoiceRow(this,voices.size()-1);
    }
    return S_OK;
}
HRESULT Document::ElementProviderFromPoint(double x,double y,IRawElementProviderFragment **out) {
    *out=nullptr;
    for (size_t i=voices.size();i>0;--i) {
        auto r=position(this,i-1);
        if (x>=r.left && x<r.left+r.width && y>=r.top && y<r.top+r.height) {
            *out=new VoiceRow(this,i-1);
            break;
        }
    }
    return S_OK;
}
HRESULT Document::GetFocus(IRawElementProviderFragment **out) {
    *out=nullptr;
    if (::GetFocus()!=hwnd) return S_OK;
    for (size_t i=0;focus && i<voices.size();++i) {
        if (voices[i].node.id==focus) { *out=new VoiceRow(this,i); return S_OK; }
    }
    *out=this;
    AddRef();
    return S_OK;
}
