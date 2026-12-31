// A console caller and a window have different lifetimes. Only the window
// owns file mutexes. A second caller can wait without starting another tab.
#include "common.h"
#include <cstdio>

namespace {
vector<HANDLE> tickets, peers;
HANDLE slot, reply;
unsigned opened;
bool requested;

bool child() {
    static bool checked;
    if (!checked) {
        checked = true;
        if (auto value = getenv("SIMPLEMD_READER_PIPE")) {
            HANDLE h = (HANDLE)(uintptr_t)strtoull(value,nullptr,10);
            DWORD flags;
            if (h && GetFileType(h)==FILE_TYPE_PIPE && GetHandleInformation(h,&flags) &&
                (flags & HANDLE_FLAG_INHERIT) && SetHandleInformation(h,HANDLE_FLAG_INHERIT,0))
                reply=h;
        }
    }
    return reply!=nullptr;
}
void answer(u8 status) {
    if (!reply) return;
    DWORD sent;
    WriteFile(reply,&status,1,&sent,nullptr);
    CloseHandle(reply);
    reply=nullptr;
}
BOOL WINAPI interrupt(DWORD kind) {
    if (kind!=CTRL_C_EVENT && kind!=CTRL_BREAK_EVENT) return FALSE;
    ExitProcess(1);
}
u32 reader() {
    wchar_t exe[32768];
    DWORD len=GetModuleFileNameW(nullptr,exe,32768);
    if (!len || len>=32768) return 1;
    SECURITY_ATTRIBUTES sa{sizeof sa,nullptr,TRUE};
    HANDLE read,write;
    if (!CreatePipe(&read,&write,&sa,0)) return 1;
    SetHandleInformation(read,HANDLE_FLAG_INHERIT,0);
    STARTUPINFOW startup{sizeof startup};
    startup.dwFlags=STARTF_USESTDHANDLES;
    startup.hStdInput=GetStdHandle(STD_INPUT_HANDLE);
    startup.hStdOutput=GetStdHandle(STD_OUTPUT_HANDLE);
    startup.hStdError=GetStdHandle(STD_ERROR_HANDLE);
    for (auto h:{startup.hStdInput,startup.hStdOutput,startup.hStdError})
        if (h && h!=INVALID_HANDLE_VALUE) SetHandleInformation(h,HANDLE_FLAG_INHERIT,HANDLE_FLAG_INHERIT);
    PROCESS_INFORMATION process{};
    wstring args=GetCommandLineW();
    SetEnvironmentVariableW(L"SIMPLEMD_READER_PIPE",std::to_wstring((uintptr_t)write).c_str());
    BOOL ok=CreateProcessW(exe,args.data(),nullptr,nullptr,TRUE,CREATE_NEW_PROCESS_GROUP,nullptr,nullptr,&startup,&process);
    SetEnvironmentVariableW(L"SIMPLEMD_READER_PIPE",nullptr);
    CloseHandle(write);
    u8 status=1;
    if (ok) {
        CloseHandle(process.hThread);
        DWORD got;
        if (!ReadFile(read,&status,1,&got,nullptr) || !got) {
            DWORD code;
            status=WaitForSingleObject(process.hProcess,5000)==WAIT_OBJECT_0 &&
                GetExitCodeProcess(process.hProcess,&code) && !code ? 0 : 1;
        }
        CloseHandle(process.hProcess);
    }
    CloseHandle(read);
    return status;
}
}
extern "C" int32_t sm_wait_ticket(const u8 *raw,size_t n) {
    auto path=wide(raw,n);
    if (!local(path)) return -1;
    auto open_p=win_open_path(path);
    wchar_t name[128];
    HANDLE file=CreateFileW(open_p.c_str(),FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
                            nullptr,OPEN_EXISTING,0,nullptr);
    if (file!=INVALID_HANDLE_VALUE) {
        BY_HANDLE_FILE_INFORMATION info;
        bool ok=GetFileInformationByHandle(file,&info);
        CloseHandle(file);
        if (!ok) return -1;
        swprintf(name,128,L"Local\\SimpleMDBlood-%08lx-%08lx%08lx",info.dwVolumeSerialNumber,
                 info.nFileIndexHigh,info.nFileIndexLow);
    } else if (GetLastError()==ERROR_FILE_NOT_FOUND) {
        if (GetFileAttributesW(open_p.c_str())!=INVALID_FILE_ATTRIBUTES) return -1;
        auto sep=path.rfind(L'/');
        if (sep==wstring::npos || sep+1>=path.size()) return -1;
        wstring parent=win_open_path(parent_of(path));
        wstring leaf=path.substr(sep+1);
        HANDLE dh=CreateFileW(parent.c_str(),FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
                              nullptr,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS,nullptr);
        if (dh==INVALID_HANDLE_VALUE) return -1;
        BY_HANDLE_FILE_INFORMATION dinfo;
        bool ok=GetFileInformationByHandle(dh,&dinfo) && (dinfo.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY);
        CloseHandle(dh);
        if (!ok) return -1;
        uint64_t h=14695981039346656037ULL;
        for (wchar_t c : leaf) {
            wchar_t lc=towlower(c);
            h ^= (uint64_t)(uint16_t)lc;
            h *= 1099511628211ULL;
        }
        swprintf(name,128,L"Local\\SimpleMDBlood-D-%08lx-%08lx%08lx-%016llx",dinfo.dwVolumeSerialNumber,
                 dinfo.nFileIndexHigh,dinfo.nFileIndexLow,(unsigned long long)h);
    } else {
        return -1;
    }
    if (!child()) {
        auto h=OpenMutexW(SYNCHRONIZE|MUTEX_MODIFY_STATE,FALSE,name);
        if (h) { peers.push_back(h); return 0; }
        requested=true;
        return 1;
    }
    auto h=CreateMutexW(nullptr,TRUE,name);
    if (!h) return -1;
    if (GetLastError()==ERROR_ALREADY_EXISTS) {
        CloseHandle(h);
        return 0;
    }
    tickets.push_back(h);
    ++opened;
    return tickets.size();
}
extern "C" void sm_wait_closed(int32_t ticket) {
    if (ticket == -1) { answer(0); return; } // --wait on stdin has no file lock.
    if (ticket<=0 || size_t(ticket)>tickets.size()) return;
    auto &h=tickets[ticket-1];
    if (!h) return;
    ReleaseMutex(h);
    CloseHandle(h);
    h=nullptr;
    if (!--opened) answer(0);
}
extern "C" void sm_stream_done(u32 failed) {
    if (!slot) return;
    CloseHandle(slot);
    slot=nullptr;
    answer(failed?1:0);
}
extern "C" u32 sm_cli_client(u32 stream,u32 partial) {
    if (child()) {
        if (stream == 1) {
            for (int i=0;i<4;++i) {
                auto name=L"Local\\SimpleMDBlood-Stream-"+std::to_wstring(i);
                slot=CreateMutexW(nullptr,TRUE,name.c_str());
                if (!slot || GetLastError()!=ERROR_ALREADY_EXISTS) break;
                CloseHandle(slot);
                slot=nullptr;
            }
            if (!slot) { answer(3); return 1; }
        }
        if (partial) answer(1);
        return 2;
    }
    // A GUI executable starts detached even when run from a terminal.
    // Only the waiting client receives console interrupts, never its reader.
    AttachConsole(ATTACH_PARENT_PROCESS);
    SetConsoleCtrlHandler(interrupt,TRUE);
    u32 result=(requested || stream || partial) ? reader() : 0;
    for (auto h:peers) {
        if (!result) {
            DWORD status=WaitForSingleObject(h,INFINITE);
            if (status==WAIT_OBJECT_0 || status==WAIT_ABANDONED) ReleaseMutex(h);
            else result=1;
        }
        CloseHandle(h);
    }
    return result;
}
