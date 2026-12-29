// MinGW has IDataTransferManagerInterop and IDataObjectProvider, but not
// Windows.ApplicationModel.DataTransfer. These are the leading methods of
// the WinRT interfaces, in Windows SDK vtable order.
#include <roapi.h>
#include <winstring.h>
namespace sharing {
struct Properties : IInspectable {
    virtual HRESULT STDMETHODCALLTYPE get_Title(HSTRING *)=0;
    virtual HRESULT STDMETHODCALLTYPE put_Title(HSTRING)=0;
};
struct Package : IInspectable {
    virtual HRESULT STDMETHODCALLTYPE GetView(IInspectable **)=0;
    virtual HRESULT STDMETHODCALLTYPE get_Properties(Properties **)=0;
};
struct Request : IInspectable {
    virtual HRESULT STDMETHODCALLTYPE get_Data(Package **)=0;
};
struct Args : IInspectable {
    virtual HRESULT STDMETHODCALLTYPE get_Request(Request **)=0;
};
struct Handler : IUnknown {
    virtual HRESULT STDMETHODCALLTYPE Invoke(IInspectable *,Args *)=0;
};
struct Manager : IInspectable {
    virtual HRESULT STDMETHODCALLTYPE add_DataRequested(Handler *,INT64 *)=0;
    virtual HRESULT STDMETHODCALLTYPE remove_DataRequested(INT64)=0;
};
static constexpr GUID manager_id={0xa5caee9b,0x8708,0x49d1,{0x8d,0x36,0x67,0xd2,0x5a,0x8d,0xa0,0x0c}};
// ITypedEventHandler<DataTransferManager,DataRequestedEventArgs>
static constexpr GUID handler_id={0xec6f9cc8,0x46d0,0x5e0e,{0xb4,0xd2,0x7d,0x77,0x73,0xae,0x37,0xa0}};

static HMODULE runtime() {
    static auto module=LoadLibraryExW(L"combase.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
    return module;
}
struct StringRef {
    HSTRING_HEADER header{};
    HSTRING value=nullptr;
    explicit StringRef(const wchar_t *text) {
        static auto make=(decltype(&WindowsCreateStringReference))(void *)GetProcAddress(runtime(),"WindowsCreateStringReference");
        if (make) make(text,UINT32(wcslen(text)),&header,&value);
    }
};
struct Subscription {
    ComPtr<Manager> manager;
    INT64 token=0;
    ~Subscription() { if (manager) manager->remove_DataRequested(token); }
};
static std::map<HWND,Subscription> requests;
// Only the desk thread shows context menus. Initialize WinRT lazily
// and release outstanding subscriptions before the apartment goes away.
struct Apartment {
    decltype(&RoUninitialize) finish=nullptr;
    Apartment() {
        auto start=(decltype(&RoInitialize))(void *)GetProcAddress(runtime(),"RoInitialize");
        auto stop=(decltype(&RoUninitialize))(void *)GetProcAddress(runtime(),"RoUninitialize");
        if (start && stop && SUCCEEDED(start(RO_INIT_SINGLETHREADED))) finish=stop;
    }
    ~Apartment() {
        requests.clear();
        if (finish) finish();
    }
};
static ComPtr<IDataTransferManagerInterop> factory() {
    ComPtr<IDataTransferManagerInterop> interop;
    if (!runtime()) return interop;
    static Apartment apartment;
    if (!apartment.finish) return interop;
    auto get=(decltype(&RoGetActivationFactory))(void *)GetProcAddress(runtime(),"RoGetActivationFactory");
    StringRef name(L"Windows.ApplicationModel.DataTransfer.DataTransferManager");
    if (get && name.value)
        get(name.value,__uuidof(IDataTransferManagerInterop),(void **)interop.GetAddressOf());
    return interop;
}
static HRESULT file_object(const wstring &path,IDataObject **out) {
    if (!local(path)) return E_INVALIDARG;
    auto file=win_open_path(path);
    DWORD flags=GetFileAttributesW(file.c_str());
    if (flags==INVALID_FILE_ATTRIBUTES || flags&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))
        return E_INVALIDARG;
    ComPtr<IShellItem> item;
    HRESULT hr=SHCreateItemFromParsingName(file.c_str(),nullptr,IID_PPV_ARGS(&item));
    if (FAILED(hr)) return hr;
    return item->BindToHandler(nullptr,BHID_DataObject,IID_PPV_ARGS(out));
}
// Capture only the chosen file. No editor pointers or later selection can
// affect the asynchronous DataRequested event.
struct SendFile final : Handler {
    std::atomic<ULONG> refs{1};
    ComPtr<IDataObject> file;
    wstring title;
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid,void **out) override {
        *out=nullptr;
        if (iid!=IID_IUnknown && iid!=handler_id) return E_NOINTERFACE;
        *out=static_cast<Handler *>(this);
        AddRef();
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG n=--refs;
        if (!n) delete this;
        return n;
    }
    HRESULT STDMETHODCALLTYPE Invoke(IInspectable *,Args *args) override {
        auto chosen=std::move(file);
        if (!chosen) return E_ABORT;
        ComPtr<Request> request;
        ComPtr<Package> package;
        ComPtr<IDataObjectProvider> provider;
        ComPtr<Properties> properties;
        StringRef name(title.c_str());
        if (!name.value || FAILED(args->get_Request(&request)) || FAILED(request->get_Data(&package)) ||
            FAILED(package.As(&provider)) || FAILED(provider->SetDataObject(chosen.Get())) ||
            FAILED(package->get_Properties(&properties))) return E_FAIL;
        return properties->put_Title(name.value);
    }
};
static bool show(HWND hwnd,const wstring &path,IDataTransferManagerInterop *interop) {
    requests.erase(hwnd);
    ComPtr<SendFile> send;
    send.Attach(new SendFile);
    if (FAILED(file_object(path,&send->file))) return false;
    send->title=path.substr(path.rfind('/')+1);
    ComPtr<Manager> manager;
    if (FAILED(interop->GetForWindow(hwnd,manager_id,(void **)manager.GetAddressOf()))) return false;
    INT64 token;
    if (FAILED(manager->add_DataRequested(send.Get(),&token))) return false;
    auto &pending=requests[hwnd];
    pending.manager=manager;
    pending.token=token;
    if (SUCCEEDED(interop->ShowShareUIForWindow(hwnd))) return true;
    requests.erase(hwnd);
    return false;
}
}
extern "C" void sm_share(u64 host,const u8 *path,size_t n,float,float) {
    auto s=surface(host);
    if (!s || !s->hwnd || offscreen) return;
    auto interop=sharing::factory();
    if (!interop || !sharing::show(s->hwnd,wide(path,n),interop.Get()))
        MessageBoxW(s->hwnd,L"Windows couldn’t share this file.",app_name,MB_OK|MB_ICONINFORMATION);
}
