// Run under Wine in a disposable prefix. Redirect even HKCU to a temporary key.
#include "../app/windows/common.h"
#include <cassert>
#include <shlwapi.h>
#include <shellapi.h>
static bool offscreen;
struct TestWindow { HWND hwnd; };
static u64 active;
static TestWindow *surface(u64) { return nullptr; }
static string slash(wstring) { return {}; }
static void post(u32,int,u64,string={}) {}
extern "C" int64_t sm_local_target(const u8 *,size_t,const u8 *,size_t,u8 *,size_t) { return -1; }
#include "../app/windows/services.inc"
static wstring read_value(const wstring &key,const wchar_t *name) {
    wchar_t value[1024];
    DWORD size=sizeof value;
    assert(RegGetValueW(HKEY_CURRENT_USER,key.c_str(),name,RRF_RT_REG_SZ,nullptr,value,&size)==ERROR_SUCCESS);
    return value;
}
int main() {
    assert(GetProcAddress(GetModuleHandleW(L"ntdll.dll"),"wine_get_version"));
    HKEY scratch;
    DWORD created;
    auto root=L"Software\\SimpleMDBloodTest-"+std::to_wstring(GetCurrentProcessId());
    assert(!RegCreateKeyExW(HKEY_CURRENT_USER,root.c_str(),0,nullptr,REG_OPTION_NON_VOLATILE,KEY_ALL_ACCESS,
                            nullptr,&scratch,&created) && created==REG_CREATED_NEW_KEY);
    assert(!RegOverridePredefKey(HKEY_CURRENT_USER,scratch));
    assert(sm_login_item(0)==1 && sm_login_item(2)==2 && sm_login_item(0)==2);
    assert(read_value(run_key,app_name)==L"\""+executable()+L"\" --new-window");
    assert(sm_login_item(1)==1);
    assert(register_types(executable()));
    for (auto ext:{L".md",L".markdown",L".mdown",L".mkd",L".mdx"}) {
        assert(read_value(L"Software\\SimpleMD Blood\\Capabilities\\FileAssociations",ext)==L"SimpleMDBlood.Markdown");
        assert(read_value(wstring(L"Software\\Classes\\")+ext+L"\\OpenWithProgids",L"SimpleMDBlood.Markdown").empty());
    }
    assert(read_value(L"Software\\Classes\\SimpleMDBlood.Markdown\\shell\\open\\command",nullptr)==
           L"\""+executable()+L"\" --new-window -- \"%1\"");
    offscreen=true;
    assert(!sm_login_item(2));
    assert(!RegOverridePredefKey(HKEY_CURRENT_USER,nullptr));
    RegCloseKey(scratch);
    assert(!RegDeleteTreeW(HKEY_CURRENT_USER,root.c_str()));
    puts("Login and five file types passed under Wine");
}
