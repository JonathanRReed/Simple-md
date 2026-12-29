// Stand-ins return their version through both real launch paths.
#ifdef READER
int main(void) { return READER; }
#else
#define COBJMACROS
#include <windows.h>
#include <shlobj.h>
#include <assert.h>
#include <stdio.h>

static DWORD launch(wchar_t *path) {
    STARTUPINFOW startup={.cb=sizeof startup};
    PROCESS_INFORMATION child={0};
    wchar_t args[1024];
    swprintf(args,1024,L"\"%ls\" --new-window",path);
    assert(CreateProcessW(path,args,NULL,NULL,FALSE,0,NULL,NULL,&startup,&child));
    assert(WaitForSingleObject(child.hProcess,10000)==WAIT_OBJECT_0);
    DWORD result;
    assert(GetExitCodeProcess(child.hProcess,&result));
    CloseHandle(child.hProcess);
    CloseHandle(child.hThread);
    assert(result==10 || result==20);
    return result;
}

int wmain(void) {
    wchar_t shortcut[MAX_PATH],directory[MAX_PATH],target[MAX_PATH],path[1024],version[64];
    assert(SUCCEEDED(SHGetFolderPathW(NULL,CSIDL_PROGRAMS,NULL,0,shortcut)));
    assert(SUCCEEDED(SHGetFolderPathW(NULL,CSIDL_LOCAL_APPDATA,NULL,0,directory)));
    wcscat(shortcut,L"\\SimpleMD Blood.lnk");
    wcscat(directory,L"\\Programs\\SimpleMD Blood");
    assert(SUCCEEDED(CoInitialize(NULL)));
    IShellLinkW *link;
    IPersistFile *file;
    assert(SUCCEEDED(CoCreateInstance(&CLSID_ShellLink,NULL,CLSCTX_INPROC_SERVER,&IID_IShellLinkW,(void**)&link)));
    assert(SUCCEEDED(IShellLinkW_QueryInterface(link,&IID_IPersistFile,(void**)&file)));
    assert(SUCCEEDED(IPersistFile_Load(file,shortcut,STGM_READ)));
    assert(IShellLinkW_GetPath(link,target,MAX_PATH,NULL,SLGP_RAWPATH)==S_OK);
    swprintf(path,1024,L"%ls\\SimpleMD Blood.exe",directory);
    assert(!_wcsicmp(path,target));
    DWORD app=launch(target);
    swprintf(path,1024,L"%ls\\bin\\simplemd-blood.exe",directory);
    DWORD cli=launch(path);
    DWORD bytes=sizeof version;
    assert(RegGetValueW(HKEY_CURRENT_USER,
        L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\com.jonathanrreed.simplemd-blood",
        L"DisplayVersion",RRF_RT_REG_SZ,NULL,version,&bytes)==ERROR_SUCCESS);
    printf("%lu %lu %ls\n",app,cli,version);
    IPersistFile_Release(file);
    IShellLinkW_Release(link);
    CoUninitialize();
    return 0;
}
#endif
