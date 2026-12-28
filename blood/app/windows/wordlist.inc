// Optional local dictionary for systems without an installed checker.
// Only a process setting can select it. No document or project can do so.
#include <set>
#include <sstream>
namespace {
wstring lower(wstring word) {
    if (!word.empty()) CharLowerBuffW(word.data(),word.size());
    return word;
}
struct WordList {
    std::set<wstring> words;
    WordList() {
        wchar_t name[32768];
        DWORD n=GetEnvironmentVariableW(L"SIMPLEMD_BLOOD_WORDLIST",name,32768);
        if (!n || n>=32768) return;
        wstring file(name,n);
        std::replace(file.begin(),file.end(),L'\\',L'/');
        if (file.size()>2 && file[1]==':' && iswalpha(file[0]) && local(file.substr(2))) {
            if (GetDriveTypeW((file.substr(0,2)+L"\\").c_str())!=DRIVE_FIXED) return;
        } else if (!local(file)) return;
        HANDLE h=CreateFileW(file.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
                             FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        if (h==INVALID_HANDLE_VALUE) return;
        BY_HANDLE_FILE_INFORMATION info;
        string data;
        if (GetFileType(h)==FILE_TYPE_DISK && GetFileInformationByHandle(h,&info) &&
            !(info.dwFileAttributes&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY)) &&
            !info.nFileSizeHigh && info.nFileSizeLow<=4u<<20) {
            data.resize(info.nFileSizeLow);
            DWORD got;
            if (!ReadFile(h,data.data(),data.size(),&got,nullptr) || got!=data.size()) data.clear();
        }
        CloseHandle(h);
        std::istringstream lines(data);
        while (words.size()<200000 && std::getline(lines,data)) {
            if (!data.empty() && data.back()=='\r') data.pop_back();
            if (data.empty() || data.size()>256 || data.find('\0')!=string::npos) continue;
            auto word=wide(data.data(),data.size());
            if (!word.empty()) words.insert(lower(word));
        }
    }
    u64 check(const wstring &s,u64 *ranges,size_t cap) {
        size_t count=0;
        for (size_t i=0;i<s.size() && count*2+2<=cap;) {
            if (!IsCharAlphaW(s[i])) { ++i; continue; }
            size_t start=i++;
            while (i<s.size() && IsCharAlphaW(s[i])) ++i;
            if (i-start>64 || words.count(lower(s.substr(start,i-start)))) continue;
            ranges[2*count]=start;
            ranges[2*count+1]=i;
            ++count;
        }
        return count;
    }
    static bool close(const wstring &a,const wstring &b) {
        if (a.size()>b.size()) return close(b,a);
        if (b.size()>a.size()+1) return false;
        size_t i=0;
        while (i<a.size() && a[i]==b[i]) ++i;
        if (i==a.size()) return b.size()!=a.size();
        if (a.size()!=b.size()) return !a.compare(i,wstring::npos,b,i+1,wstring::npos);
        if (!a.compare(i+1,wstring::npos,b,i+1,wstring::npos)) return true;
        return i+1<a.size() && a[i]==b[i+1] && a[i+1]==b[i] && !a.compare(i+2,wstring::npos,b,i+2,wstring::npos);
    }
    string guesses(wstring key,size_t cap) const {
        key=lower(key);
        string out;
        unsigned count=0;
        for (auto &word:words) {
            if (!close(key,word)) continue;
            auto bytes=utf8(word.data(),word.size());
            if (out.size()+bytes.size()+1>cap) break;
            if (count) out+='\n';
            out+=bytes;
            if (++count==12) break;
        }
        return out;
    }
};
WordList &dictionary() { static WordList list; return list; }
}
