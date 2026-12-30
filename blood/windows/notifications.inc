// Run as a separate UIA client of the packaged application.
struct Notices final : IUIAutomationNotificationEventHandler {
    std::atomic<ULONG> refs{1};
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG left = --refs;
        if (!left) delete this;
        return left;
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id, void **out) override {
        *out = nullptr;
        if (id != IID_IUnknown && id != __uuidof(IUIAutomationNotificationEventHandler)) return E_NOINTERFACE;
        *out = static_cast<IUIAutomationNotificationEventHandler *>(this);
        AddRef();
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE HandleNotificationEvent(IUIAutomationElement *, NotificationKind kind,
            NotificationProcessing priority, BSTR words, BSTR activity) override {
        if (kind == NotificationKind_Other && activity && wstring(activity) == L"SimpleMD.Notice") {
            printf("%d %s\n", int(priority), utf8(words, SysStringLen(words)).c_str());
            fflush(stdout);
        }
        return S_OK;
    }
};

static int listen_for_notices(HWND window) {
    assert(SUCCEEDED(CoInitializeEx(nullptr,COINIT_MULTITHREADED)));
    IUIAutomation5 *client = nullptr;
    assert(SUCCEEDED(CoCreateInstance(__uuidof(CUIAutomation8),nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&client))));
    IUIAutomationElement *root = nullptr;
    assert(SUCCEEDED(client->ElementFromHandle(window,&root)));
    auto handler = new Notices;
    HRESULT registered = client->AddNotificationEventHandler(root,TreeScope_Element,nullptr,handler);
    if (FAILED(registered)) fprintf(stderr,"UIA notification registration failed: 0x%08lx\n",(unsigned long)registered);
    assert(SUCCEEDED(registered));
    puts("ready");
    fflush(stdout);
    getchar();
    assert(SUCCEEDED(client->RemoveNotificationEventHandler(root,handler)));
    handler->Release();
    root->Release();
    client->Release();
    CoUninitialize();
    return 0;
}
