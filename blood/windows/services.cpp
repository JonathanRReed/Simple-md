// Run under Wine in a disposable prefix. Redirect even HKCU to a temporary key.
#include "../app/windows/common.h"
#include <cassert>
#include <shlwapi.h>
#include <shellapi.h>
#include <shlobj.h>
#include <wrl/client.h>
static bool offscreen;
struct TestWindow { HWND hwnd; };
static u64 active;
static TestWindow target{(HWND)1};
static TestWindow *surface(u64) { return &target; }
static string slash(wstring) { return {}; }
static int replies,chooser,notifications,added,removed,cleared;
static void post(u32 kind,int status,u64 ticket,string={}) {
    assert(kind==25 && status==1 && ticket==42);
    replies++;
}
static void recent(UINT action,const SHARDAPPIDINFO *info) {
    assert(action==SHARD_APPIDINFO && info->psi && !wcscmp(info->pszAppID,L"com.jonathanrreed.simplemd-blood"));
    ++added;
}
struct Destinations final : IApplicationDestinations {
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID,void **) override { return E_NOINTERFACE; }
    ULONG STDMETHODCALLTYPE AddRef() override { return 1; }
    ULONG STDMETHODCALLTYPE Release() override { return 1; }
    HRESULT STDMETHODCALLTYPE SetAppID(LPCWSTR id) override {
        assert(!wcscmp(id,L"com.jonathanrreed.simplemd-blood"));
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE RemoveDestination(IUnknown *item) override { assert(item); ++removed; return S_OK; }
    HRESULT STDMETHODCALLTYPE RemoveAllDestinations() override { ++cleared; return S_OK; }
} destinations;
static HRESULT create_list(REFCLSID cls,IUnknown *,DWORD,REFIID iid,void **out) {
    assert(cls==CLSID_ApplicationDestinations && iid==__uuidof(IApplicationDestinations));
    *out=&destinations;
    return S_OK;
}
static wstring opened_url;
static int choose(const wchar_t *url) {
    opened_url=url?url:L"";
    if (!wcscmp(url,L"ms-settings:defaultapps")) ++chooser;
    return 33;
}
extern "C" void unavailable(const char *) {}
static void notice(DWORD action,NOTIFYICONDATAW *icon) {
    if (action==NIM_MODIFY) {
        assert(!wcscmp(icon->szInfoTitle,L"SimpleMD Blood") && !wcscmp(icon->szInfo,L"Hello"));
        ++notifications;
    }
}
#define Shell_NotifyIconW notice
#define SHChangeNotify(...) ((void)0)
#define ShellExecuteW(hwnd,verb,url,...) choose(url)
#define SHAddToRecentDocs recent
#define CoCreateInstance create_list
#define SetTimer(...) ((void)0)
extern "C" int64_t sm_local_target(const u8 *,size_t,const u8 *,size_t,u8 *,size_t) { return -1; }
#include "../app/windows/services.inc"
static wstring read_value(const wstring &key,const wchar_t *name) {
    wchar_t value[1024];
    DWORD size=sizeof value;
    assert(RegGetValueW(HKEY_CURRENT_USER,key.c_str(),name,RRF_RT_REG_SZ,nullptr,value,&size)==ERROR_SUCCESS);
    return value;
}
int main() {
    bool wine=GetProcAddress(GetModuleHandleW(L"ntdll.dll"),"wine_get_version")!=nullptr;
    assert(wine || getenv("SIMPLEMD_BLOOD_TEST_SERVICES"));
    HKEY scratch;
    DWORD created;
    auto root=L"Software\\SimpleMDBloodTest-"+std::to_wstring(GetCurrentProcessId());
    assert(!RegCreateKeyExW(HKEY_CURRENT_USER,root.c_str(),0,nullptr,REG_OPTION_NON_VOLATILE,KEY_ALL_ACCESS,
                            nullptr,&scratch,&created) && created==REG_CREATED_NEW_KEY);
    assert(!RegOverridePredefKey(HKEY_CURRENT_USER,scratch));
    assert(sm_login_item(0)==1 && sm_login_item(2)==2 && sm_login_item(0)==2);
    assert(read_value(run_key,app_name)==L"\""+executable()+L"\" --new-window");
    assert(sm_login_item(1)==1);
    sm_association(1,42);
    assert(chooser==1 && replies==1);
    // Verify sm_open_link allows valid http/https/mailto and refuses schemes, missing authority, backslashes, quotes, or control chars.
    assert(sm_open_link((const u8 *)"https://example.com/a", 21) == 1 && opened_url == L"https://example.com/a");
    assert(sm_open_link((const u8 *)"http://example.com:8080/p?q=1#h", 31) == 1 && opened_url == L"http://example.com:8080/p?q=1#h");
    assert(sm_open_link((const u8 *)"mailto:a@example.com", 20) == 1 && opened_url == L"mailto:a@example.com");
    opened_url.clear();
    assert(sm_open_link((const u8 *)"file:///C:/Windows/win.ini", 26) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"javascript:alert(1)", 19) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"C:\\Windows\\notepad.exe", 22) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"http:calc.exe", 13) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"http:\\\\evil\\share\\a.exe", 23) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"https://", 8) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"https://example.com/\" --arg", 27) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"mailto:a@example.com\n", 21) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"mailto:", 7) == 0 && opened_url.empty());
    assert(sm_open_link((const u8 *)"ms-msdt:/id", 11) == 0 && opened_url.empty());
    for (auto ext:{L".md",L".markdown",L".mdown",L".mkd",L".mdx"}) {
        assert(read_value(L"Software\\SimpleMD Blood\\Capabilities\\FileAssociations",ext)==L"SimpleMDBlood.Markdown");
        assert(read_value(wstring(L"Software\\Classes\\")+ext+L"\\OpenWithProgids",L"SimpleMDBlood.Markdown").empty());
    }
    assert(read_value(L"Software\\Classes\\SimpleMDBlood.Markdown\\shell\\open\\command",nullptr)==
           L"\""+executable()+L"\" --new-window -- \"%1\"");
    sm_service_notice((const u8 *)"Hello",5);
    assert(notifications==1);
    assert(SUCCEEDED(CoInitialize(nullptr)));
    auto file=executable();
    std::replace(file.begin(),file.end(),wchar_t(92),L'/');
    auto path=utf8(file.data(),file.size());
    for (int pass=0;pass<2;pass++) {
        offscreen=pass;
        sm_change_recents(1,(const u8 *)path.data(),path.size());
        sm_change_recents(2,(const u8 *)path.data(),path.size());
        sm_change_recents(3,nullptr,0);
        assert(added==1 && removed==1 && cleared==1);
    }
    CoUninitialize();
    sm_association(1,42);
    sm_service_notice((const u8 *)"Hello",5);
    assert(chooser==1 && notifications==1 && !sm_login_item(2));
    assert(!RegOverridePredefKey(HKEY_CURRENT_USER,nullptr));
    RegCloseKey(scratch);
    assert(!RegDeleteTreeW(HKEY_CURRENT_USER,root.c_str()));
    puts("Login, five file types, default chooser, recent actions and tray notice passed under Wine");
}
