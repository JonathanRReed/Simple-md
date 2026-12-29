#define SM_SYSTEM SM_WIN
#include <wintrust.h>
#include <softpub.h>
#include <ctime>

static bool sm_publisher(const wstring &path) {
    unsigned char pin[32],digest[32];
    if(!sm_hex(SM_WINDOWS_CERT,pin)) return false;
    GUID action=WINTRUST_ACTION_GENERIC_VERIFY_V2;
    WINTRUST_FILE_INFO file{};
    file.cbStruct=sizeof file;
    file.pcwszFilePath=path.c_str();
    WINTRUST_DATA data{};
    data.cbStruct=sizeof data;
    data.dwUIChoice=WTD_UI_NONE;
    data.fdwRevocationChecks=WTD_REVOKE_NONE;
    data.dwUnionChoice=WTD_CHOICE_FILE;
    data.pFile=&file;
    data.dwStateAction=WTD_STATEACTION_VERIFY;
    data.dwProvFlags=WTD_CACHE_ONLY_URL_RETRIEVAL;
    bool ok=false;
    if(WinVerifyTrust(nullptr,&action,&data)==ERROR_SUCCESS) {
        auto provider=WTHelperProvDataFromStateData(data.hWVTStateData);
        auto signer=provider?WTHelperGetProvSignerFromChain(provider,0,FALSE,0):nullptr;
        auto cert=signer?WTHelperGetProvCertFromChain(signer,0):nullptr;
        DWORD size=sizeof digest;
        ok=cert && CertGetCertificateContextProperty(cert->pCert,CERT_SHA256_HASH_PROP_ID,digest,&size)
            && size==32 && !memcmp(digest,pin,32);
    }
    data.dwStateAction=WTD_STATEACTION_CLOSE;
    WinVerifyTrust(nullptr,&action,&data);
    return ok;
}

static wstring sm_installed;
static bool sm_release(void) {
    wchar_t base[MAX_PATH];
    if(FAILED(SHGetFolderPathW(nullptr,CSIDL_LOCAL_APPDATA,nullptr,SHGFP_TYPE_CURRENT,base))) return false;
    sm_installed=wstring(base)+L"\\Programs\\SimpleMD Blood\\";
    if(_wcsicmp(executable().c_str(),(sm_installed+L"SimpleMD Blood.exe").c_str()) ||
       !sm_publisher(executable()) || sodium_init()<0) return false;
    DeleteFileW((sm_installed+L"pending-update.exe").c_str());
    return true;
}

static bool sm_reserve(const uint8_t *p,size_t n,bool manual) {
    auto file=drive_name(wide(p,n))+L"\\update-check";
    HANDLE h=CreateFileW(file.c_str(),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,
                         FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if(h==INVALID_HANDLE_VALUE) return false;
    BY_HANDLE_FILE_INFORMATION info;
    int64_t now=time(nullptr),previous=0;
    DWORD count;
    bool ok=GetFileInformationByHandle(h,&info) && info.nNumberOfLinks==1 &&
        !(info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)) &&
        ReadFile(h,&previous,sizeof previous,&count,nullptr) && (!count || count==sizeof previous) &&
        (manual || previous<=now-86400) && SetFilePointer(h,0,nullptr,FILE_BEGIN)==0 &&
        WriteFile(h,&now,sizeof now,&count,nullptr) && count==sizeof now && FlushFileBuffers(h);
    CloseHandle(h);
    return ok;
}

extern "C" void sm_update_label(const u8 *p,size_t n) {
    for(auto &section:menus)
        for(auto &item:section.items)
            if(item.tag==328) item.title=wide(p,n);
    for(auto &[id,s]:windows) s.menu_dirty=true;
}

extern "C" u32 sm_update_prompt() {
    if(sm_update_status()!=SM_READY) return 0;
    HMODULE lib=LoadLibraryExW(L"comctl32.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
    if(!lib) return 0;
    auto dialog=reinterpret_cast<decltype(&TaskDialogIndirect)>(reinterpret_cast<void *>(GetProcAddress(lib,"TaskDialogIndirect")));
    TASKDIALOG_BUTTON buttons[]={{101,L"Later"},{102,L"Restart Now"}};
    TASKDIALOGCONFIG cfg{};
    cfg.cbSize=sizeof cfg;
    cfg.hwndParent=GetActiveWindow();
    cfg.pszWindowTitle=L"SimpleMD Blood";
    cfg.dwFlags=TDF_ALLOW_DIALOG_CANCELLATION;
    auto message=L"SimpleMD Blood "+wide(sm_package.version,strlen(sm_package.version))+L" is ready to install.";
    cfg.pszMainInstruction=message.c_str();
    cfg.pszContent=L"If you choose Later, the update will install when you quit.";
    cfg.cButtons=2;
    cfg.pButtons=buttons;
    cfg.nDefaultButton=101;
    int choice=101;
    bool now=dialog && SUCCEEDED(dialog(&cfg,&choice,nullptr,nullptr)) && choice==102;
    FreeLibrary(lib);
    return now;
}

extern "C" u32 sm_update_install(u32 restart) {
    if(sm_update_status()!=SM_READY || !sm_package_matches(&sm_package)) return 0;
    auto path=sm_installed+L"pending-update.exe";
    HANDLE out=CreateFileW(path.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(out==INVALID_HANDLE_VALUE) return 0;
    DWORD n;
    bool ok=WriteFile(out,sm_package.bytes,sm_package.size,&n,nullptr) && n==sm_package.size && FlushFileBuffers(out);
    CloseHandle(out);
    // Keep a read handle that denies writes and replacement until CreateProcess returns.
    HANDLE in=CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if(in==INVALID_HANDLE_VALUE) return 0;
    LARGE_INTEGER length;
    ok=ok && GetFileSizeEx(in,&length) && length.QuadPart==(LONGLONG)sm_package.size &&
        ReadFile(in,sm_package.bytes,sm_package.size,&n,nullptr) && n==sm_package.size &&
        sm_package_matches(&sm_package) && sm_publisher(path);
    auto args=L"\""+path+L"\" /S /WAITPID="+std::to_wstring(GetCurrentProcessId())+(restart?L" /REOPEN":L"");
    STARTUPINFOW startup{};
    startup.cb=sizeof startup;
    PROCESS_INFORMATION child{};
    ok=ok && CreateProcessW(path.c_str(),args.data(),nullptr,nullptr,FALSE,0,nullptr,sm_installed.c_str(),&startup,&child);
    CloseHandle(in);
    if(!ok) { DeleteFileW(path.c_str()); return 0; }
    CloseHandle(child.hProcess);
    CloseHandle(child.hThread);
    return 1;
}
