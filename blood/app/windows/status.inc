// The icon belongs to the desk, including while its last note is closed.
// A message-only window would miss Explorer's TaskbarCreated broadcast.
struct StatusAction { const wchar_t *label; int tag; };
static const StatusAction status_actions[]={
    {L"Settings…",97},{L"New Window",2},{L"New File",3},{L"Open…",1},
    {L"Editing Mode",8},{L"Appearance",0},{L"Quit SimpleMD Blood",7}
};
static constexpr UINT status_message=WM_APP+2;
static bool status_enabled;
static UINT explorer_started;
static HWND status_window;
static u64 hidden_by_icon;
static HMENU status_popup() {
    HMENU menu=CreatePopupMenu();
    for (auto action:status_actions) {
        if (action.tag==7 && login_state) {
            AppendMenuW(menu,(login_state&7)==2?MF_CHECKED:0,311,
                        login_state>=8?L"Launch at Login (Change Failed)":L"Launch at Login");
        }
        if (action.tag!=8 && action.tag!=0) {
            AppendMenuW(menu,MF_STRING,action.tag,action.label);
            continue;
        }
        HMENU choices=CreatePopupMenu();
        for (u32 i=0;i<3;i++)
            AppendMenuW(choices,i==preferences[action.tag]?MF_CHECKED:0,(action.tag?200:100)+i,
                        action.tag?label(mode_labels[i+1]).c_str():themes[i]);
        AppendMenuW(menu,MF_POPUP,(UINT_PTR)choices,action.label);
    }
    return menu;
}
static void status_select(int tag,u64 host) {
    if (tag>=200 && tag<203) post(9,8,tag-200);
    else if (tag>=100 && tag<103) post(9,0,tag-100);
    else if (tag==2) post(4,2,0);
    else if (tag) command(host,tag);
}
static void status_icon(HWND hwnd,DWORD action) {
    NOTIFYICONDATAW icon{};
    icon.cbSize=sizeof icon;
    icon.hWnd=hwnd;
    icon.uID=1;
    icon.uFlags=NIF_MESSAGE|NIF_ICON|NIF_TIP;
    icon.uCallbackMessage=status_message;
    icon.hIcon=LoadIconW(GetModuleHandleW(nullptr),MAKEINTRESOURCEW(101));
    lstrcpynW(icon.szTip,app_name,ARRAYSIZE(icon.szTip));
    Shell_NotifyIconW(action,&icon);
}
static void show_status_window(u64 host) {
    auto s=surface(host);
    if (!s || !s->hwnd) { post(4,1,0); return; }
    ShowWindow(s->hwnd,IsIconic(s->hwnd)?SW_RESTORE:SW_SHOW);
    s->visible=true;
    SetForegroundWindow(s->hwnd);
}
static LRESULT CALLBACK status_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp) {
    if (explorer_started && msg==explorer_started && status_enabled) status_icon(hwnd,NIM_ADD);
    if (msg==WM_DESTROY) status_icon(hwnd,NIM_DELETE);
    if (msg!=status_message || wp!=1) return DefWindowProcW(hwnd,msg,wp,lp);
    u64 host=active?active:windows.empty()?0:windows.begin()->first;
    auto s=surface(host);
    if (s && s->hwnd && !IsWindowEnabled(s->hwnd)) return 0;
    // A tray can take focus before it forwards the button-down message.
    // Preserve that click across the focus transition, not a later click.
    static u64 pressed=0;
    if (lp==WM_LBUTTONDOWN) {
        pressed=s && (GetForegroundWindow()==s->hwnd ||
                (s->blurred_at && GetTickCount64()-s->blurred_at<GetDoubleClickTime())) ? host : 0;
    } else if (lp==WM_LBUTTONUP) {
        auto hidden=surface(hidden_by_icon);
        if (hidden && !hidden->visible) {
            show_status_window(hidden_by_icon);
            hidden_by_icon=0;
        } else if (s && s->visible && !IsIconic(s->hwnd) &&
                   (pressed==host || GetForegroundWindow()==s->hwnd)) {
            hidden_by_icon=host;
            ShowWindow(s->hwnd,SW_HIDE);
            s->visible=false;
        } else {
            show_status_window(host);
            hidden_by_icon=0;
        }
        pressed=0;
    } else if (lp==WM_RBUTTONUP || lp==WM_CONTEXTMENU) {
        pressed=0;
        HMENU menu=status_popup();
        POINT at{};
        GetCursorPos(&at);
        SetForegroundWindow(hwnd);
        int tag=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_RIGHTBUTTON,at.x,at.y,0,hwnd,nullptr);
        DestroyMenu(menu);
        PostMessageW(hwnd,WM_NULL,0,0);
        if (tag==97 || (host && (tag==1 || tag==3))) show_status_window(host);
        status_select(tag,host);
    }
    return 0;
}
static void update_status(bool enabled) {
    if (status_enabled==enabled) return;
    status_enabled=enabled;
    if (offscreen) return;
    if (!enabled) {
        if (status_window) DestroyWindow(status_window);
        status_window=nullptr;
        if (auto s=surface(hidden_by_icon); s && !s->visible) show_status_window(hidden_by_icon);
        hidden_by_icon=0;
        return;
    }
    WNDCLASSW cls{};
    cls.lpfnWndProc=status_proc;
    cls.hInstance=GetModuleHandleW(nullptr);
    cls.lpszClassName=L"SimpleMDBlood.Status";
    if (RegisterClassW(&cls)) {
        std::atexit([]{ if (status_window) DestroyWindow(status_window); });
    } else if (GetLastError()!=ERROR_CLASS_ALREADY_EXISTS) return;
    explorer_started=RegisterWindowMessageW(L"TaskbarCreated");
    status_window=CreateWindowExW(WS_EX_TOOLWINDOW,cls.lpszClassName,L"",WS_POPUP,0,0,0,0,
                                  nullptr,nullptr,cls.hInstance,nullptr);
    if (status_window) status_icon(status_window,NIM_ADD);
}
