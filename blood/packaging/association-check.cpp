// Run in a fresh process for each registry layout. Check both what a double
// click would start and what the shell offers in Open With.
#define _WIN32_WINNT 0x0A00
#include <initializer_list>
#include <windows.h>
#include <shlobj.h>
#include <shlwapi.h>
#include <wrl/client.h>
#include <cstdio>
#include <cwchar>
using Microsoft::WRL::ComPtr;

int wmain(int argc,wchar_t **argv) {
    if(argc!=3 || FAILED(CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED))) return 4;
    int status=0;
    for(const auto suffix:{L".md",L".markdown",L".mdown",L".mkd",L".mdx"}) {
        wchar_t path[32768]={};
        DWORD n=32768;
        HRESULT query=AssocQueryStringW(ASSOCF_NONE,ASSOCSTR_EXECUTABLE,suffix,L"open",path,&n);
        bool old=query==S_OK && !_wcsicmp(path,argv[1]);
        bool offered=false,recommended=false;
        ComPtr<IEnumAssocHandlers> handlers;
        HRESULT list=SHAssocEnumHandlers(suffix,ASSOC_FILTER_NONE,&handlers);
        while(list==S_OK && handlers.Get()) {
            ComPtr<IAssocHandler> item;
            ULONG count=0;
            list=handlers->Next(1,&item,&count);
            if(!count || !item.Get()) break;
            PWSTR name=nullptr;
            if(SUCCEEDED(item->GetName(&name)) && name && !_wcsicmp(name,argv[2])) {
                offered=true;
                recommended=item->IsRecommended()==S_OK;
            }
            CoTaskMemFree(name);
        }
        if(FAILED(list) || query!=S_OK) status|=4;
        if(!old) status|=1;
        if(!offered) status|=2;
        wprintf(L"%ls  default=%ls  original=%ls  Blood offered=%ls  recommended=%ls  query=%08lx list=%08lx\n",
                suffix,path,old?L"yes":L"no",offered?L"yes":L"no",recommended?L"yes":L"no",
                (unsigned long)query,(unsigned long)list);
    }
    CoUninitialize();
    return status;
}
