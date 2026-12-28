// Control for windows/measure. Same client area and paint notification,
// with no text, documents, menus or application libraries.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
static LRESULT CALLBACK window(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_PAINT) {
        PAINTSTRUCT paint;
        HDC dc=BeginPaint(hwnd,&paint);
        FillRect(dc,&paint.rcPaint,GetStockObject(WHITE_BRUSH));
        EndPaint(hwnd,&paint);
        static int sent;
        if (!sent++) { fprintf(stderr,"first frame\n"); fflush(stderr); }
        return 0;
    }
    return DefWindowProcW(hwnd,msg,wp,lp);
}
int main(void) {
    WNDCLASSW cls={0};
    cls.lpfnWndProc=window;
    cls.hInstance=GetModuleHandleW(NULL);
    cls.lpszClassName=L"BloodTiming";
    if (!RegisterClassW(&cls)) return 1;
    int scale=getenv("SIMPLEMD_BLOOD_SCALE") && *getenv("SIMPLEMD_BLOOD_SCALE")=='2'?2:1;
    RECT r={0,0,900*scale,820*scale};
    AdjustWindowRect(&r,WS_OVERLAPPEDWINDOW,FALSE);
    HWND hwnd=CreateWindowW(cls.lpszClassName,L"Departures",WS_OVERLAPPEDWINDOW,CW_USEDEFAULT,CW_USEDEFAULT,
                            r.right-r.left,r.bottom-r.top,NULL,NULL,cls.hInstance,NULL);
    if (!hwnd) return 1;
    ShowWindow(hwnd,SW_SHOW);
    MSG msg;
    while (GetMessageW(&msg,NULL,0,0)>0) DispatchMessageW(&msg);
    return 0;
}
