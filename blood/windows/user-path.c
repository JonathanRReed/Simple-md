// NSIS strings can truncate a long user PATH. Preserve its type and raw %variables%.
#include <windows.h>
#include <wchar.h>
static wchar_t path[32768];
static const wchar_t key[]=L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\com.jonathanrreed.simplemd-blood";

int wmain(int argc,wchar_t **argv) {
    if(argc!=3 || !*argv[2] || wcschr(argv[2],L';')) return 1;
    int remove=!wcscmp(argv[1],L"remove");
    if(!remove && wcscmp(argv[1],L"add")) return 1;
    HKEY env;
    if(RegCreateKeyExW(HKEY_CURRENT_USER,L"Environment",0,NULL,0,KEY_READ|KEY_WRITE,NULL,&env,NULL)) return 1;
    DWORD size=sizeof path,type=REG_EXPAND_SZ;
    LSTATUS err=RegQueryValueExW(env,L"Path",NULL,&type,(BYTE*)path,&size);
    int absent=err==ERROR_FILE_NOT_FOUND;
    if(absent) { type=REG_EXPAND_SZ; path[0]=0; }
    else if(err || size>=sizeof path || (type!=REG_SZ && type!=REG_EXPAND_SZ) || size!=(wcslen(path)+1)*sizeof(wchar_t)) return 1;
    DWORD owned=0,bytes=sizeof owned;
    RegGetValueW(HKEY_CURRENT_USER,key,L"AddedPath",RRF_RT_REG_DWORD,NULL,&owned,&bytes);
    if(remove && !owned) return 0;
    size_t len=wcslen(argv[2]);
    for(wchar_t *p=path; ; ) {
        wchar_t *end=wcschr(p,L';');
        if((end?(size_t)(end-p):wcslen(p))==len && !_wcsnicmp(p,argv[2],len)) {
            if(!remove) return 0;
            if(end) memmove(p,end+1,(wcslen(end+1)+1)*sizeof(wchar_t));
            else if(p!=path) p[-1]=0;
            else *p=0;
            break;
        }
        if(!end) {
            if(remove) return 0;
            if(wcslen(path)+len+2>32767) return 1;
            if(*path) wcscat(path,L";");
            wcscat(path,argv[2]);
            owned=absent?2:1;
            if(RegSetKeyValueW(HKEY_CURRENT_USER,key,L"AddedPath",REG_DWORD,&owned,sizeof owned)) return 1;
            break;
        }
        p=end+1;
    }
    err=remove && !*path && owned==2 ? RegDeleteValueW(env,L"Path") :
        RegSetValueExW(env,L"Path",0,type,(BYTE*)path,(wcslen(path)+1)*sizeof(wchar_t));
    RegCloseKey(env);
    if(err) return 1;
    SendMessageTimeoutW(HWND_BROADCAST,WM_SETTINGCHANGE,0,(LPARAM)L"Environment",SMTO_ABORTIFHUNG,2000,NULL);
    return 0;
}
