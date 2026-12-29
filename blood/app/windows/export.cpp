#include "common.h"
#include <bcrypt.h>
#include <shlwapi.h>

static wstring temporary(const wstring &dir) {
    u64 nonce;
    if (BCryptGenRandom(nullptr, (u8 *)&nonce, sizeof nonce, BCRYPT_USE_SYSTEM_PREFERRED_RNG)) return {};
    return dir + L"/.simplemd." + std::to_wstring(nonce);
}
static wstring stage;
extern "C" u64 sm_stage_export(const u8 *dir, size_t n, u8 *out, size_t cap) {
    auto folder = wide(dir, n);
    if (!local(folder) || !stage.empty()) return 0;
    auto name = temporary(folder);
    if (name.empty()) return 0;
    auto file = name + L"/output.png";
    auto path = utf8(file.data(), file.size());
    if (path.size() > cap || !CreateDirectoryW(name.c_str(), nullptr)) return 0;
    stage = file;
    return copy_bytes(path,out,cap);
}
extern "C" void sm_drop_export(const u8 *path, size_t n) {
    if (stage.empty() || stage != wide(path,n)) return;
    DeleteFileW(stage.c_str());
    RemoveDirectoryW(stage.substr(0,stage.rfind('/')).c_str());
    stage.clear();
}
extern "C" u32 sm_existing_export(const u8 *p, size_t n) {
    auto name = wide(p,n);
    return local(name) && GetFileAttributesW(name.c_str()) != INVALID_FILE_ATTRIBUTES;
}
static bool output_name(const wstring &path) {
    return local(path) && PathMatchSpecW(path.c_str(), L"*.html;*.htm;*.png;*.pdf");
}
extern "C" u32 sm_publish_export(const u8 *source, size_t n, const u8 *out, size_t m, const u8 *path,
                                 size_t len, u32) {
    auto dest = wide(out,m);
    if (stage.empty() || stage != wide(path,len) || !output_name(dest)) return 1;
    if (!_wcsicmp(wide(source,n).c_str(),dest.c_str())) return 4;
    if (MoveFileExW(stage.c_str(), dest.c_str(), MOVEFILE_WRITE_THROUGH)) return 0;
    return GetLastError() == ERROR_ALREADY_EXISTS || GetLastError() == ERROR_FILE_EXISTS ? 2 : 1;
}
// Export is separate from the note store. Even --force cannot overwrite a file.
extern "C" u32 sm_create_output(const u8 *raw, size_t n, const u8 *bytes, size_t len) {
    auto path = wide(raw,n);
    if (!output_name(path) || !len || len > 256ULL << 20) return 1;
    auto tmp = temporary(path.substr(0,path.rfind('/')));
    if (tmp.empty()) return 1;
    HANDLE h = CreateFileW(tmp.c_str(), GENERIC_WRITE | DELETE, 0, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (h == INVALID_HANDLE_VALUE) return 1;
    DWORD wrote;
    bool ok = WriteFile(h, bytes, len, &wrote, nullptr) && wrote == len && FlushFileBuffers(h);
    CloseHandle(h);
    if (ok && MoveFileExW(tmp.c_str(),path.c_str(),MOVEFILE_WRITE_THROUGH)) return 0;
    auto error = GetLastError();
    DeleteFileW(tmp.c_str());
    return error == ERROR_ALREADY_EXISTS || error == ERROR_FILE_EXISTS ? 2 : 1;
}
extern "C" u64 sm_region(u8 *out, size_t cap) {
    wchar_t region[8];
    int n = GetLocaleInfoEx(LOCALE_NAME_USER_DEFAULT, LOCALE_SISO3166CTRYNAME, region, 8);
    return n == 3 ? copy_bytes(utf8(region,2),out,cap) : 0;
}
// Locale lookup also accepts syntactically valid, unassigned tags. Require
// a language present in the system locale list before normalizing the tag.
static BOOL CALLBACK find_language(LPWSTR locale, DWORD, LPARAM param) {
    auto &language = *reinterpret_cast<wstring *>(param);
    size_t n = language.size();
    if (_wcsnicmp(locale,language.c_str(),n) || (locale[n] && locale[n]!=L'-')) return TRUE;
    language.clear();
    return FALSE;
}
extern "C" u64 sm_language(const u8 *raw, size_t n, u8 *out, size_t cap) {
    auto value = wide(raw,n);
    if (value.empty() || value.size() > 64) return 0;
    auto ext = value.find(L"-u-");
    if (ext != wstring::npos) value.resize(ext);
    if (value.find_first_not_of(L"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-") != wstring::npos)
        return 0;
    auto language = value.substr(0,value.find(L'-'));
    if (language.empty()) return 0;
    EnumSystemLocalesEx(find_language,LOCALE_WINDOWS,reinterpret_cast<LPARAM>(&language),nullptr);
    if (!language.empty()) return 0;
    wchar_t name[LOCALE_NAME_MAX_LENGTH];
    int count = GetLocaleInfoEx(value.c_str(), LOCALE_SNAME, name, LOCALE_NAME_MAX_LENGTH);
    if (count < 2) return 0;
    // Locale lookup can elide a script (zh-Hant-TW becomes zh-TW).
    // Preserve the explicit four-letter script from valid metadata.
    auto dash = value.find(L'-');
    if (dash != wstring::npos && value.size() > dash+5 && value[dash+5] == L'-') {
        for (size_t i=0; i<value.size(); ++i)
            value[i] = i == dash+1 || i > dash+5 ? towupper(value[i]) : towlower(value[i]);
        return copy_bytes(utf8(value.data(),value.size()),out,cap);
    }
    return copy_bytes(utf8(name,count-1),out,cap);
}
