// Use the dialog manager for first focus, Tab, Enter, Escape and the field's
// accessible name. The desk parses the number and locates the source line.
struct LinePrompt {
    Surface &owner;
    string answer;
    HFONT font;
    ~LinePrompt() { DeleteObject(font); }
};
static INT_PTR CALLBACK line_proc(HWND dialog,UINT msg,WPARAM wp,LPARAM lp) {
    auto prompt=reinterpret_cast<LinePrompt *>(GetWindowLongPtrW(dialog,DWLP_USER));
    if (msg==WM_INITDIALOG) {
        SetWindowLongPtrW(dialog,DWLP_USER,lp);
        auto &p=*reinterpret_cast<LinePrompt *>(lp);
        auto &s=p.owner;
        title_theme(dialog,(s.back&255)<140);
        // The app can use a different scale than the system dialog font.
        auto px=[&](int n) { return int(n*s.scale+.5f); };
        p.font=CreateFontW(-px(14),0,0,0,FW_NORMAL,0,0,0,DEFAULT_CHARSET,0,0,0,0,L"Segoe UI");
        auto place=[&](int id,int x,int y,int w,int h) {
            HWND child=GetDlgItem(dialog,id);
            SendMessageW(child,WM_SETFONT,(WPARAM)p.font,FALSE);
            MoveWindow(child,px(x),px(y),px(w),px(h),FALSE);
        };
        place(103,18,14,264,20);
        place(104,18,40,264,30);
        place(IDOK,114,86,80,30);
        place(IDCANCEL,202,86,80,30);
        RECT r,client,parent;
        GetWindowRect(dialog,&r);
        GetClientRect(dialog,&client);
        GetWindowRect(s.hwnd,&parent);
        int w=px(300)+r.right-r.left-client.right,h=px(132)+r.bottom-r.top-client.bottom;
        SetWindowPos(dialog,nullptr,(parent.left+parent.right-w)/2,(parent.top+parent.bottom-h)/2,
                     w,h,SWP_NOZORDER);
        return TRUE;
    }
    if (msg==WM_COMMAND && LOWORD(wp)==IDOK) {
        HWND field=GetDlgItem(dialog,104);
        // ES_NUMBER still accepts arbitrary pasted text. Never accept a prefix.
        int n=GetWindowTextLengthW(field);
        wchar_t text[21];
        if (n>0 && n<=20 && GetWindowTextW(field,text,21)==n && wcsspn(text,L"0123456789")==size_t(n))
            prompt->answer=utf8(text,n);
        EndDialog(dialog,IDOK);
        return TRUE;
    }
    if (msg==WM_COMMAND && LOWORD(wp)==IDCANCEL) {
        EndDialog(dialog,IDCANCEL);
        return TRUE;
    }
    if (prompt && (msg==WM_CTLCOLORDLG || msg==WM_CTLCOLORSTATIC || msg==WM_CTLCOLOREDIT)
               && !sm_increase_contrast()) {
        auto &s=prompt->owner;
        auto rgb=[](u32 c){return RGB(c>>16,c>>8,c);};
        auto dc=HDC(wp);
        SetTextColor(dc,rgb(s.ink));
        SetBkColor(dc,rgb(s.back));
        SetDCBrushColor(dc,rgb(s.back));
        return (INT_PTR)GetStockObject(DC_BRUSH);
    }
    return FALSE;
}
extern "C" u64 sm_edit_prompt(u32 kind,u8 *out,size_t cap) {
    auto s=surface(active);
    if (kind!=70 || offscreen || !s || !s->hwnd) return 0;
    LinePrompt prompt{*s,{},nullptr};
    if (DialogBoxParamW(GetModuleHandleW(nullptr),MAKEINTRESOURCEW(102),s->hwnd,line_proc,
                        (LPARAM)&prompt)!=IDOK) return 0;
    return copy_bytes(prompt.answer,out,cap);
}
