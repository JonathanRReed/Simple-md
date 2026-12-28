#include "common.h"
#include <spellcheck.h>
#include "wordlist.inc"
#include <wrl/client.h>
using Microsoft::WRL::ComPtr;

// Use the system language and keep proof words out of the user's dictionary.
static ISpellChecker *checker() {
    static ComPtr<ISpellChecker> service;
    static bool tried;
    if (!tried) {
        tried = true;
        ComPtr<ISpellCheckerFactory> factory;
        wchar_t language[LOCALE_NAME_MAX_LENGTH];
        if (GetUserDefaultLocaleName(language, LOCALE_NAME_MAX_LENGTH) &&
            SUCCEEDED(CoCreateInstance(__uuidof(SpellCheckerFactory), nullptr, CLSCTX_INPROC_SERVER | CLSCTX_LOCAL_SERVER,
                                       IID_PPV_ARGS(&factory))))
            factory->CreateSpellChecker(language, &service);
    }
    return service.Get();
}
static wstring learned;
extern "C" u64 sm_spelling(const u8 *raw, size_t n, u64 *ranges, size_t cap) {
    if (n>1024*1024) return 0;
    auto words=wide(raw,n);
    if (!dictionary().words.empty()) return dictionary().check(words,ranges,cap);
    auto service=checker();
    if (!service) return 0;
    ComPtr<IEnumSpellingError> errors;
    if (FAILED(service->Check(words.c_str(), &errors)) || !errors) return 0;
    size_t used = 0;
    while (used + 2 <= cap) {
        ComPtr<ISpellingError> error;
        ULONG start, length;
        if (errors->Next(&error) != S_OK || FAILED(error->get_StartIndex(&start)) ||
            FAILED(error->get_Length(&length)) || u64(start) + length > words.size()) break;
        if (!length || words.compare(start, length, learned) == 0) continue;
        ranges[used++] = start;
        ranges[used++] = start + length;
    }
    return used / 2;
}
extern "C" u64 sm_guesses(const u8 *raw, size_t n, u8 *out, size_t cap) {
    if (!dictionary().words.empty()) return copy_bytes(dictionary().guesses(wide(raw,n),cap),out,cap);
    ComPtr<IEnumString> list;
    if (!checker() || FAILED(checker()->Suggest(wide(raw, n).c_str(), &list)) || !list) return 0;
    string result;
    LPWSTR word;
    while (list->Next(1, &word, nullptr) == S_OK) {
        auto text = utf8(word, wcslen(word));
        CoTaskMemFree(word);
        if (result.size() + text.size() + 1 > cap) break;
        if (!result.empty()) result += '\n';
        result += text;
    }
    return copy_bytes(result, out, cap);
}
extern "C" void sm_learn(const u8 *raw, size_t n) {
    auto word = wide(raw, n);
    if (!dictionary().words.empty()) {
        dictionary().words.insert(lower(word));
        learned=word;
    } else if (getenv("SIMPLEMD_BLOOD_EDIT_ONLY")) learned = word;
    else if (checker()) checker()->Add(word.c_str());
}
extern "C" u32 sm_learned(const u8 *raw, size_t n) {
    return !learned.empty() && learned == wide(raw, n);
}
