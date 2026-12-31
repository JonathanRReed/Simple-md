// Exercise the actual COM objects with a generated UTF-16 editor mirror.
// The callback records requests. This is not a Narrator or input-method test.
#include "../app/windows/window.cpp"
#include "../app/windows/editor.cpp"
#include <cassert>
#include <shlobj.h>
// This provider test has no painter and no drive.
extern "C" u64 smd_look(int32_t, const char *, size_t, const void *, void (*)(int32_t)) { return 4000; }
extern "C" void smd_look_away(int32_t) {}
u8 *open_pixels(int,int) { return nullptr; }
void close_pixels(u8 *) {}
static u64 start = 1, length = 2;
static u64 record(u64 box, u64 op, u64 at, u64 n, u64, u64, u64, const void *, size_t,
                  const void *, size_t, float *rect, size_t) {
    assert(box == 42);
    if (op==9) return 0;
    if (op==10) return 9;
    if (op==12 || op==13) {
        rect[0]=12; rect[1]=at<4?10:30; rect[2]=20; rect[3]=18;
        return at<4?std::min<u64>(4,at+n):at+n;
    }
    if (op == 6) return start;
    if (op == 7) return length;
    if (op == 5) {
        start = at;
        length = n;
        return 1;
    }
    return INT64_MAX;
}
// WM_SIZE can arrive after frame submission and before WM_PAINT.
static void resized_frame() {
    Surface s{};
    s.zen=true;
    s.scale=1;
    s.pixels.resize(80,60);
    memset(s.pixels.data(),0x77,s.pixels.size());
    s.w=80; s.h=58;
    HDC screen=GetDC(nullptr),dc=CreateCompatibleDC(screen);
    auto bitmap=CreateCompatibleBitmap(screen,80,58);
    auto old=SelectObject(dc,bitmap);
    assert(PatBlt(dc,0,0,80,58,BLACKNESS));
    paint(s,dc);
    assert(GetPixel(dc,20,30)==RGB(0x77,0x77,0x77));
    SelectObject(dc,old);
    DeleteObject(bitmap);
    DeleteDC(dc);
    ReleaseDC(nullptr,screen);
}
#include "notifications.inc"
int main(int argc, char **argv) {
    if (argc==3 && !strcmp(argv[1],"--listen"))
        return listen_for_notices((HWND)strtoull(argv[2],nullptr,10));
    resized_frame();
    u64 host = blood_ui_open(640,480,nullptr,0,UI_WINDOW_START_HIDDEN);
    auto s = surface(host);
    assert(s && s->hwnd);
    const string text = "A🌙 coast";
    assert(blood_ui_editor_attach(host,42,text.data(),text.size(),record));
    s->polling = true;
    auto store=new Store(host);
    LONG end;
    assert(store->GetEndACP(&end)==TS_E_NOLOCK);
    store->lock=TS_LF_READWRITE;
    assert(store->GetEndACP(&end)==S_OK && end==9);
    WCHAR copy[12]{};
    ULONG countText, countRuns;
    LONG next;
    TS_RUNINFO run;
    assert(store->GetText(0,-1,copy,12,&countText,&run,1,&countRuns,&next)==S_OK);
    assert(countText==9 && countRuns==1 && next==9 && utf8(copy,9)==text);
    assert(store->GetText(2,3,copy,12,&countText,&run,1,&countRuns,&next)==TS_E_INVALIDPOS);
    RECT caret;
    BOOL clipped;
    assert(store->GetTextExt(1,1,3,&caret,&clipped)==S_OK && caret.right>caret.left && !clipped);
    BOOL accepted;
    assert(store->OnStartComposition(nullptr,&accepted)==S_OK && accepted && store->marked);
    assert(store->OnEndComposition(nullptr)==S_OK && !store->marked);
    store->Release();
    auto doc = new Document(s->hwnd,host,L"",0);
    ITextRangeProvider *range, *part;
    assert(doc->get_DocumentRange(&range) == S_OK);
    BSTR value;
    assert(range->GetText(-1,&value)==S_OK && utf8(value, SysStringLen(value)) == text);
    SysFreeString(value);
    SAFEARRAY *array;
    assert(range->GetBoundingRectangles(&array)==S_OK && array->rgsabound[0].cElements==8);
    SafeArrayDestroy(array);
    int moved;
    assert(range->Clone(&part)==S_OK);
    assert(part->MoveEndpointByUnit(TextPatternRangeEndpoint_Start,TextUnit_Character,2,&moved)==S_OK && moved==2);
    assert(part->GetText(-1,&value)==S_OK && wstring(value)==L" coast");
    SysFreeString(value);
    part->Release();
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
    // The picker and file drops use the same boundary. Keep the drive even
    // when the selected file is on a different drive than the process.
    assert(slash(L"c:\\West\\Plan.md") == "C:/West/Plan.md");
    assert(slash(L"D:\\West\\Plan.md") == "D:/West/Plan.md");
    assert(slash(L"\\\\server\\share\\Plan.md").empty());
    wchar_t path[32768];
    DWORD path_len = GetFullPathNameW(L"windows/note.md",32768,path,nullptr);
    assert(path_len && path_len<32768);
    auto packet = GlobalAlloc(GMEM_MOVEABLE | GMEM_ZEROINIT,sizeof(DROPFILES)+(path_len+2)*2);
    auto drop = (DROPFILES *)GlobalLock(packet);
    assert(drop);
    drop->pFiles = sizeof(DROPFILES);
    drop->fWide = TRUE;
    memcpy(drop+1,path,path_len*2);
    GlobalUnlock(packet);
    SendMessageW(s->hwnd,WM_DROPFILES,(WPARAM)packet,0);
    Order order;
    u8 buffer[8192];
    assert(sm_take(&order,buffer,sizeof buffer) && order.kind == 8 && order.host == host && order.tag == 0);
    assert(string((char *)buffer,order.len) == slash(path));
    const string plain = "Harbor 猫", html = "<b>Harbor 猫</b>";
    assert(sm_rich((u8 *)plain.data(),plain.size(),(u8 *)html.data(),html.size(),0));
    auto count = sm_table_html(buffer,sizeof buffer);
    assert(string((char *)buffer,count) == html);
    u8 pixels[] = {255,0,0,255,0,0,255,255};
    assert(sm_copy_chart(nullptr,0,pixels,sizeof pixels,2,1,0));
    count = sm_board_image(nullptr,0);
    assert(count>=8 && count<=sizeof buffer && sm_board_image(buffer,count)==count);
    assert(!memcmp(buffer,"\x89PNG\r\n\x1a\n",8));
    BITMAPINFOHEADER header{sizeof(BITMAPINFOHEADER),2,1,1,24,BI_RGB};
    vector<u8> dib(sizeof header+8, 0);
    memcpy(dib.data(),&header,sizeof header);
    assert(dib_png(dib.data(),dib.size()).size()>8);
    assert(dib_png(dib.data(),dib.size()-1).empty());
    puts("Synthetic DROPFILES packet and CF_HTML and PNG clipboard round trips passed.");
    blood_ui_close(host);
    puts("Provider text, emoji selection, find, stale range, action and synthetic DPI passed.");
}
