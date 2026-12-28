// Exercise the actual COM objects with a generated UTF-16 editor mirror.
// The callback records requests. This is not a Narrator or input-method test.
#include "../app/windows/window.cpp"
#include "../app/windows/editor.cpp"
#include <cassert>
static u64 start = 1, length = 2;
static u64 record(u64 box, u64 op, u64 at, u64 n, u64, u64, u64, const void *, size_t,
                  const void *, size_t, float *, size_t) {
    assert(box == 42);
    if (op == 6) return start;
    if (op == 7) return length;
    if (op == 5) {
        start = at;
        length = n;
        return 1;
    }
    return INT64_MAX;
}
int main() {
    u64 host = blood_ui_open(640,480,nullptr,0,UI_WINDOW_START_HIDDEN);
    auto s = surface(host);
    assert(s && s->hwnd);
    const string text = "A🌙 coast";
    assert(blood_ui_editor_attach(host,42,text.data(),text.size(),record));
    s->polling = true;
    auto doc = new Document(s->hwnd,host,L"",0);
    ITextRangeProvider *range, *part;
    assert(doc->get_DocumentRange(&range) == S_OK);
    BSTR value;
    assert(range->GetText(-1,&value)==S_OK && utf8(value, SysStringLen(value)) == text);
    SysFreeString(value);
    SAFEARRAY *array;
    assert(doc->GetSelection(&array) == S_OK);
    LONG i = 0;
    IUnknown *item;
    assert(SafeArrayGetElement(array,&i,&item) == S_OK);
    assert(item->QueryInterface(IID_PPV_ARGS(&part)) == S_OK);
    assert(part->GetText(-1,&value) == S_OK && wstring(value) == L"🌙");
    SysFreeString(value);
    part->Release();
    item->Release();
    SafeArrayDestroy(array);
    value = SysAllocString(L"Coast");
    assert(range->FindText(value,FALSE,TRUE,&part) == S_OK && part && part->Select() == S_OK);
    SysFreeString(value);
    assert(start == 4 && length == 5);
    assert(blood_ui_editor_splice(host,0,1,"B",1));
    assert(FAILED(part->Select()));
    part->Release();
    range->Release();
    doc->Release();
    blood_ui_editor_attach(host,0,nullptr,0,nullptr);
    s->focus = 17;
    auto read = new Document(s->hwnd,host,L"",17);
    assert(read->Invoke() == S_OK && s->events.back().kind == UI_EV_A11Y_ACTION && s->events.back().a == 17);
    read->Release();
    RECT r{20,20,1000,900};
    SendMessageW(s->hwnd, WM_DPICHANGED, MAKELONG(144,144), (LPARAM)&r);
    assert(s->scale == 1.5f);
    blood_ui_close(host);
    puts("Provider text, emoji selection, find, stale range, action and synthetic DPI passed.");
}
