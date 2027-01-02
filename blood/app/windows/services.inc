#include <shlobj.h>
#include <wrl/client.h>
using Microsoft::WRL::ComPtr;

static constexpr wchar_t app_id[]=L"com.jonathanrreed.simplemd-blood";
static constexpr wchar_t app_name[]=L"SimpleMD";
// SimpleMD 0.5 owns its plain name in the registry, so ours are kept under another one.
static constexpr wchar_t app_key[]=L"SimpleMD Blood";
static constexpr wchar_t run_key[]=L"Software\\Microsoft\\Windows\\CurrentVersion\\Run";
static bool user_desktop() {
    return !offscreen && !getenv("SIMPLEMD_BLOOD_HOME") && !getenv("SIMPLEMD_BLOOD_EDIT_ONLY");
}
static wstring executable() {
    wchar_t file[32768];
    DWORD n=GetModuleFileNameW(nullptr,file,32768);
    return n && n<32768 ? wstring(file,n) : L"";
}
static bool set_user(const wstring &key,const wchar_t *value,const wstring &text) {
    return RegSetKeyValueW(HKEY_CURRENT_USER,key.c_str(),value,REG_SZ,text.c_str(),
                           (text.size()+1)*sizeof(wchar_t))==ERROR_SUCCESS;
}
extern "C" u32 sm_login_item(u32 action) {
    if (!user_desktop()) return 0;
    auto file=executable();
    // This port has no background window broker. Show the reader at login.
    auto command=L"\""+file+L"\" --new-window";
    if (file.empty() || command.size()>=260) return 0;
    bool ok=true;
    if (action==2) ok=set_user(run_key,app_key,command);
    if (action==1) {
        auto error=RegDeleteKeyValueW(HKEY_CURRENT_USER,run_key,app_key);
        ok=error==ERROR_SUCCESS || error==ERROR_FILE_NOT_FOUND;
    }
    wchar_t value[260];
    DWORD size=sizeof value;
    auto err=RegGetValueW(HKEY_CURRENT_USER,run_key,app_key,RRF_RT_REG_SZ,nullptr,value,&size);
    if (err!=ERROR_SUCCESS && err!=ERROR_FILE_NOT_FOUND && err!=ERROR_PATH_NOT_FOUND) return action?8:0;
    return (ok?0:8) | (err==ERROR_SUCCESS && command==value?2:1);
}
static bool register_types(const wstring &file) {
    const wstring types=L"Software\\Classes\\",caps=L"Software\\SimpleMD Blood\\Capabilities";
    const wchar_t *id=L"SimpleMDBlood.Markdown";
    if (file.empty() || !set_user(types+id,nullptr,L"Markdown document") ||
        !set_user(types+id+L"\\shell\\open\\command",nullptr,L"\""+file+L"\" --new-window -- \"%1\"") ||
        !set_user(caps,L"ApplicationName",app_name) ||
        !set_user(caps,L"ApplicationDescription",L"Read Markdown and MDX files") ||
        !set_user(L"Software\\RegisteredApplications",app_key,caps)) return false;
    for (auto suffix:{L".md",L".markdown",L".mdown",L".mkd",L".mdx"})
        if (!set_user(caps+L"\\FileAssociations",suffix,id) ||
            !set_user(types+suffix+L"\\OpenWithProgids",id,L"")) return false;
    return true;
}
extern "C" void sm_association(u32 change,u64 ticket) {
    if (!user_desktop()) return;
    auto file=executable();
    if (!change) {
        wchar_t current[32768];
        DWORD n=32768;
        bool ours=AssocQueryStringW(ASSOCF_NONE,ASSOCSTR_EXECUTABLE,L".md",L"open",current,&n)==S_OK &&
                  !_wcsicmp(current,file.c_str());
        post(24,file.empty()?0:ours?2:1,ticket);
        return;
    }
    // Register as a choice. Only the user can change the effective default.
    if (register_types(file)) {
        SHChangeNotify(SHCNE_ASSOCCHANGED,SHCNF_IDLIST,nullptr,nullptr);
        if ((INT_PTR)ShellExecuteW(nullptr,L"open",L"ms-settings:defaultapps",nullptr,nullptr,SW_SHOW)>32) {
            post(25,1,ticket);
            return;
        }
    }
    post(25,0,ticket,"md=refused markdown=refused mdown=refused mkd=refused mdx=refused");
}
extern "C" void sm_about(const u8 *version, size_t n) {
    if (offscreen) return;
    auto owner = surface(active);
    auto text = L"SimpleMD " + wide(version, n) + L"\n\nJonathan Ray Reed\nMIT License";
    MessageBoxW(owner ? owner->hwnd : nullptr, text.c_str(), L"About SimpleMD", MB_OK);
}
static INT_PTR CALLBACK licenses_proc(HWND dialog, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_INITDIALOG) {
        HWND view = GetDlgItem(dialog, 107);
        SendMessageW(view, EM_SETLIMITTEXT, 0x7ffffffe, 0);
        SetWindowTextW(view, reinterpret_cast<const wchar_t *>(lp));
        SetFocus(view);
        SendMessageW(view, EM_SETSEL, 0, 0);
        return FALSE;
    }
    if (msg == WM_CLOSE || (msg == WM_COMMAND && LOWORD(wp) == IDCANCEL)) {
        EndDialog(dialog, IDCANCEL);
        return TRUE;
    }
    return FALSE;
}
extern "C" u64 sm_licenses(u32 show) {
    HMODULE module = GetModuleHandleW(nullptr);
    HRSRC resource = FindResourceW(module, MAKEINTRESOURCEW(106), RT_RCDATA);
    if (!resource) return 0;
    DWORD n = SizeofResource(module, resource);
    auto data = LoadResource(module, resource);
    if (!data) return 0;
    auto text = wide(LockResource(data), n);
    if (text.empty()) return 0;
    if (show && !offscreen) {
        wstring lines;
        for (auto c : text) {
            if (c == L'\n' && !lines.empty() && lines.back() != L'\r') lines += L'\r';
            lines += c;
        }
        auto owner = surface(active);
        DialogBoxParamW(module, MAKEINTRESOURCEW(106), owner ? owner->hwnd : nullptr,
                        licenses_proc, (LPARAM)lines.c_str());
    }
    return n;
}
static bool safe_external_uri(const u8 *url, size_t n) {
    if (!url || !n || n > 8192) return false;
    for (size_t i = 0; i < n; i++) {
        u8 c = url[i];
        if (c <= 0x20 || c == 0x7f || c == '"' || c == '<' || c == '>' || c == '`' || c == '\\')
            return false;
    }
    auto match_prefix = [&](const char *p) {
        size_t plen = strlen(p);
        if (n <= plen) return false;
        for (size_t i = 0; i < plen; i++)
            if (tolower(url[i]) != p[i]) return false;
        return true;
    };
    if (match_prefix("https://")) {
        u8 h = url[8];
        return h != '/' && h != '?' && h != '#' && h != '@' && h != ':';
    }
    if (match_prefix("http://")) {
        u8 h = url[7];
        return h != '/' && h != '?' && h != '#' && h != '@' && h != ':';
    }
    if (match_prefix("mailto:")) {
        u8 h = url[7];
        return h != '/' && h != '-';
    }
    return false;
}
extern "C" u32 sm_open_link(const u8 *url, size_t n) {
    if (offscreen || !safe_external_uri(url, n)) return 0;
    auto uri = wide(url, n);
    if (uri.empty()) return 0;
    HWND owner = surface(active) ? surface(active)->hwnd : nullptr;
    return (INT_PTR)ShellExecuteW(owner, L"open", uri.c_str(), nullptr, nullptr, SW_SHOWNORMAL) > 32 ? 1 : 0;
}
extern "C" void sm_reveal(const u8 *path, size_t n) {
    if (offscreen || !n || memchr(path, 0, n)) return;
    auto p = drive_name(wide(path, n));
    if (p.empty()) return;
    std::replace(p.begin(), p.end(), L'/', L'\\');
    PIDLIST_ABSOLUTE pidl = nullptr;
    if (SUCCEEDED(SHParseDisplayName(p.c_str(), nullptr, &pidl, 0, nullptr)) && pidl) {
        HRESULT hr = SHOpenFolderAndSelectItems(pidl, 0, nullptr, 0);
        CoTaskMemFree(pidl);
        if (SUCCEEDED(hr)) return;
    }
    unavailable("Show in folder");
}
extern "C" void sm_change_recents(u32 action,const u8 *raw,size_t n) {
    if (!user_desktop()) return;
    ComPtr<IShellItem> item;
    if (action!=3) {
        auto path=wide(raw,n);
        wchar_t file[32768];
        if (!local(path)) return;
        DWORD length=GetFullPathNameW(path.c_str(),32768,file,nullptr);
        if (!length || length>=32768 || FAILED(SHCreateItemFromParsingName(file,nullptr,IID_PPV_ARGS(&item)))) return;
    }
    if (action==1) {
        SHARDAPPIDINFO info{item.Get(),app_id};
        SHAddToRecentDocs(SHARD_APPIDINFO,&info);
    } else {
        ComPtr<IApplicationDestinations> list;
        if (FAILED(CoCreateInstance(CLSID_ApplicationDestinations,nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&list))) ||
            FAILED(list->SetAppID(app_id))) return;
        if (action==2) list->RemoveDestination(item.Get());
        if (action==3) list->RemoveAllDestinations();
    }
}
extern "C" void sm_service_notice(const u8 *raw,size_t n) {
    auto s=surface(active);
    if (!user_desktop() || !s || !s->hwnd) return;
    NOTIFYICONDATAW icon{sizeof icon};
    icon.hWnd=s->hwnd;
    icon.uID=1;
    icon.uFlags=NIF_ICON|NIF_TIP;
    icon.hIcon=LoadIconW(nullptr,IDI_APPLICATION);
    wcscpy(icon.szTip,app_name);
    Shell_NotifyIconW(NIM_ADD,&icon);
    icon.uFlags=NIF_INFO;
    icon.dwInfoFlags=NIIF_INFO;
    wcscpy(icon.szInfoTitle,app_name);
    lstrcpynW(icon.szInfo,wide(raw,n).c_str(),256);
    Shell_NotifyIconW(NIM_MODIFY,&icon);
    SetTimer(s->hwnd,901,12000,[](HWND hwnd,UINT,UINT_PTR id,DWORD) {
        KillTimer(hwnd,id);
        NOTIFYICONDATAW expired{sizeof expired};
        expired.hWnd=hwnd;
        expired.uID=1;
        Shell_NotifyIconW(NIM_DELETE,&expired);
    });
}
extern "C" void sm_scheme_target(const u8 *raw,size_t n,u64 ticket) {
    auto path=drive_name(wide(raw,n));
    string resolved;
    if (!path.empty()) {
        HANDLE file=CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
                                nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        if (file!=INVALID_HANDLE_VALUE) {
            BY_HANDLE_FILE_INFORMATION info;
            if (GetFileType(file)==FILE_TYPE_DISK && GetFileInformationByHandle(file,&info) &&
                !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))) {
                auto real=final_path(file,path);
                std::replace(real.begin(),real.end(),L'/',L'\\');
                resolved=slash(real);
            }
            CloseHandle(file);
        }
    }
    post(28,0,ticket,resolved);
}
extern "C" int64_t sm_local_target(const u8 *,size_t,const u8 *,size_t,u8 *,size_t);
extern "C" u64 sm_old_profile(const u8 *raw,size_t n,u32 which,u8 *out,size_t cap) {
    auto home=drive_name(wide(raw,n));
    auto guard=environment_path(L"SIMPLEMD_BLOOD_EDIT_ONLY");
    bool proof=offscreen && !guard.empty() && home==guard && home.size()>13 && home.substr(home.size()-13)==L"/import-proof";
    if (proof) {
        if (home.empty()) return 0;
    } else {
        if (!user_desktop()) return 0;
        wchar_t path[MAX_PATH];
        if (FAILED(SHGetFolderPathW(nullptr,which?CSIDL_APPDATA:CSIDL_PROFILE,nullptr,SHGFP_TYPE_CURRENT,path))) return 0;
        auto base=slash(path);
        home=wide(base.data(),base.size());
    }
    auto base=utf8(home.data(),home.size());
    const char *name=which?"SimpleMD/settings.json":".config/simplemd/config";
    auto size=sm_local_target((const u8 *)base.data(),base.size(),(const u8 *)name,strlen(name),out,cap);
    return size>0?size:0;
}

// A repeated install may find a hard link or an exact copy. Leave other
// entries alone, including links to another executable.
static bool same_command(const wstring &file,const wstring &dest) {
    struct Input {
        HANDLE handle;
        explicit Input(const wstring &name):handle(CreateFileW(name.c_str(),GENERIC_READ,FILE_SHARE_READ,
                nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr)) {}
        ~Input() { if (handle!=INVALID_HANDLE_VALUE) CloseHandle(handle); }
    } original(file),installed(dest);
    BY_HANDLE_FILE_INFORMATION a,b;
    if (!GetFileInformationByHandle(original.handle,&a) || !GetFileInformationByHandle(installed.handle,&b) ||
        (b.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)) ||
        a.nFileSizeHigh || b.nFileSizeHigh || a.nFileSizeLow!=b.nFileSizeLow) return false;
    if (a.dwVolumeSerialNumber==b.dwVolumeSerialNumber && a.nFileIndexHigh==b.nFileIndexHigh &&
        a.nFileIndexLow==b.nFileIndexLow) return true;
    u8 left[32768],right[32768];
    DWORD n,m;
    do {
        if (!ReadFile(original.handle,left,sizeof left,&n,nullptr) ||
            !ReadFile(installed.handle,right,sizeof right,&m,nullptr) || m!=n || memcmp(left,right,n)) return false;
    } while (n);
    return true;
}
// Prefer a hard link. A mounted folder may be on a different filesystem
// even when both names start with the same drive letter under Wine.
extern "C" u32 sm_install_cli(const u8 *raw,size_t n) {
    auto file=executable();
    wstring dir=n ? drive_name(wide(raw,n)) : wstring{};
    if (n && dir.empty()) return 1;
    if (!n) {
        if (auto profile=_wgetenv(L"SIMPLEMD_BLOOD_HOME")) {
            auto p=drive_name(profile);
            if (p.empty()) return 1;
            dir=p+L"/.local/bin";
        } else {
            wchar_t base[MAX_PATH];
            if (FAILED(SHGetFolderPathW(nullptr,CSIDL_LOCAL_APPDATA,nullptr,SHGFP_TYPE_CURRENT,base))) return 1;
            dir=wstring(base)+L"\\Programs\\SimpleMD Blood\\bin";
        }
    }
    wchar_t full[32768];
    DWORD len=GetFullPathNameW(dir.c_str(),32768,full,nullptr);
    if (file.empty() || !len || len>=32768) return 1;
    int result=SHCreateDirectoryExW(nullptr,full,nullptr);
    if (result && result!=ERROR_ALREADY_EXISTS && result!=ERROR_FILE_EXISTS) return 1;
    wstring dest=wstring(full)+L"\\simplemd-blood.exe";
    // CopyFile follows even a dangling destination symlink. Copy only to a
    // new staging name, then move it into place without replacing any entry.
    if (!CreateHardLinkW(dest.c_str(),file.c_str(),nullptr)) {
        auto error = GetLastError();
        if (error == ERROR_ALREADY_EXISTS || error == ERROR_FILE_EXISTS) {
            if (!same_command(file,dest)) return 3;
        } else {
            GUID id;
            wchar_t unique[40];
            if (FAILED(CoCreateGuid(&id)) || !StringFromGUID2(id,unique,40)) return 1;
            auto temp = dest + L"." + unique + L".tmp";
            if (!CopyFileW(file.c_str(),temp.c_str(),TRUE)) return 1;
            if (!MoveFileW(temp.c_str(),dest.c_str())) {
                error = GetLastError();
                DeleteFileW(temp.c_str());
                if (error != ERROR_ALREADY_EXISTS && error != ERROR_FILE_EXISTS) return 1;
                if (!same_command(file,dest)) return 3;
            }
        }
    }
    puts(utf8(dest.data(),dest.size()).c_str());
    return 0;
}
