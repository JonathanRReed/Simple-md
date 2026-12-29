// Substitute the broker, never a Share target. Use the real shell file object.
namespace sharing {
struct Broker final : Manager,Args,Request,Package,Properties,IDataObjectProvider,IDataTransferManagerInterop {
    HWND owner;
    ComPtr<Handler> callback;
    wstring file,title;
    bool fail=false;
    ULONG refs=1;
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override { return --refs; }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid,void **out) override {
        if (iid!=__uuidof(IDataObjectProvider)) return E_NOINTERFACE;
        *out=static_cast<IDataObjectProvider *>(this);
        AddRef();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetIids(ULONG *,IID **) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE GetRuntimeClassName(HSTRING *) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE GetTrustLevel(TrustLevel *) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE GetForWindow(HWND window,REFIID iid,void **out) override {
        assert(window==owner && iid==manager_id);
        *out=static_cast<Manager *>(this);
        AddRef();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE add_DataRequested(Handler *handler,INT64 *token) override {
        // Typed handler IID from Windows.ApplicationModel.datatransfer.h.
        GUID iid;
        assert(CLSIDFromString(L"{EC6F9CC8-46D0-5E0E-B4D2-7D7773AE37A0}",&iid)==S_OK);
        assert(!callback && handler->QueryInterface(iid,(void **)callback.GetAddressOf())==S_OK);
        *token=27;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE remove_DataRequested(INT64 token) override {
        assert(token==27 && callback);
        callback.Reset();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE ShowShareUIForWindow(HWND window) override {
        assert(window==owner && callback);
        return fail?E_FAIL:S_OK;
    }
    HRESULT STDMETHODCALLTYPE get_Request(Request **out) override { *out=this; AddRef(); return S_OK; }
    HRESULT STDMETHODCALLTYPE get_Data(Package **out) override { *out=this; AddRef(); return S_OK; }
    HRESULT STDMETHODCALLTYPE GetView(IInspectable **) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE get_Properties(Properties **out) override { *out=this; AddRef(); return S_OK; }
    HRESULT STDMETHODCALLTYPE get_Title(HSTRING *) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE put_Title(HSTRING value) override {
        auto raw=(decltype(&WindowsGetStringRawBuffer))(void *)GetProcAddress(runtime(),"WindowsGetStringRawBuffer");
        assert(raw);
        title=raw(value,nullptr);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetDataObject(IDataObject **) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE SetDataObject(IDataObject *object) override {
        FORMATETC format{CF_HDROP,nullptr,DVASPECT_CONTENT,-1,TYMED_HGLOBAL};
        STGMEDIUM medium{};
        assert(object->GetData(&format,&medium)==S_OK);
        wchar_t path[32768];
        assert(DragQueryFileW((HDROP)medium.hGlobal,UINT(-1),nullptr,0)==1);
        assert(DragQueryFileW((HDROP)medium.hGlobal,0,path,32768));
        file=drive_name(path);
        ReleaseStgMedium(&medium);
        return S_OK;
    }
};
static void check_share(HWND owner) {
    Broker fake;
    fake.owner=owner;
    wchar_t dir[MAX_PATH],note[MAX_PATH];
    assert(GetTempPathW(MAX_PATH,dir) && GetTempFileNameW(dir,L"smd",0,note));
    auto path=drive_name(note);
    assert(!show(owner,L"relative.md",&fake) && !fake.callback);
    assert(show(owner,path,&fake));
    assert(fake.callback->Invoke(nullptr,&fake)==S_OK);
    assert(fake.file==path && fake.title==path.substr(path.rfind('/')+1));
    assert(fake.callback->Invoke(nullptr,&fake)==E_ABORT);
    fake.fail=true;
    assert(!show(owner,path,&fake) && !fake.callback && fake.refs==1);
    assert(DeleteFileW(note));
    assert(!show(owner,path,&fake) && !fake.callback);
    puts("Single local file, title, one delivery and Share cancellation passed.");
}
}
