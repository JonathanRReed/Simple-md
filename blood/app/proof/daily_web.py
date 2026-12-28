"""Use only a throwaway HTTPS server. No browser, external host or system trust change."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os, ssl, subprocess, sys, tempfile, threading, time

assert os.environ["MAC_SLOT_HELD"]
binary=sys.argv[1]
build=Path(__file__).resolve().parents[2]/"build"
png=(build.parent/"spikes/page/moon.png").read_bytes()
requests=[]
disconnects={}
active=peak=0
lock=threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        global active,peak
        with lock:
            requests.append((self.path,dict(self.headers)))
            active+=1
            peak=max(active,peak)
        try:
            if self.path.startswith("/wait"):
                self.connection.settimeout(18)
                try:
                    self.connection.recv(1)
                except (ConnectionResetError,ssl.SSLError):
                    pass
                disconnects[self.path]=time.monotonic()
                return
            if self.path=="/retry" and sum(p=="/retry" for p,_ in requests)==1:
                self.send_error(503)
                return
            if self.path.startswith("/slow"): time.sleep(.12)
            if self.path.startswith("/hop"):
                n=int(self.path[4:])
                if n:
                    self.send_response(302)
                    self.send_header("Location",f"/hop{n-1}")
                    self.end_headers()
                    return
            if self.path in ("/private","/http"):
                self.send_response(302)
                self.send_header("Location","https://10.0.0.1/x" if self.path=="/private" else base.replace("https","http")+"/unsafe")
                self.end_headers()
                return
            data=b"junk" if self.path=="/bad" else png
            if self.path=="/truncated":
                data=png[:33]
            if self.path=="/exact":
                data=png+bytes(20_000_000-len(png))
            if self.path=="/inert":
                data=f'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><script>fetch("{base}/forbidden")</script><image href="{base}/forbidden" width="16" height="16"/></svg>'.encode()
            if self.path.startswith("/pool"):
                data=png+bytes((17<<20)-len(png))
            if self.path=="/svg":
                data=b'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><rect width="16" height="16"/></svg>'
            if self.path=="/stream":
                self.send_response(200)
                self.end_headers()
                for _ in range(21): self.wfile.write(bytes(1<<20))
                return
            self.send_response(200)
            self.send_header("Content-Length",str(20_000_001 if self.path=="/big" else len(data)))
            self.send_header("Content-Type","image/svg+xml" if self.path in ("/svg","/inert") else "image/png")
            self.send_header("Set-Cookie","marker=secret")
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError,ssl.SSLError): pass
        finally:
            with lock: active-=1

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    subprocess.run(["openssl","req","-new","-x509","-nodes","-newkey","ec","-pkeyopt","ec_paramgen_curve:prime256v1","-keyout","key","-out","cert","-days","1","-subj","/CN=127.0.0.1","-addext","subjectAltName=IP:127.0.0.1"],cwd=root,check=True,capture_output=True)
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(root/"cert",root/"key")
    server.socket=context.wrap_socket(server.socket,server_side=True)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f"https://127.0.0.1:{server.server_port}"

    def run(name,paths,actions,auto=False,allow=True,body=None,guard=True):
        home=root/name
        home.mkdir()
        config="remote-images = true\n" if auto else ""
        if name=="history": config+=f"appearance={os.environ.get('SIDE_THEME','light')}\n"
        (home/"config").write_text(config)
        note=root/(name+(".mdx" if name.startswith("mdx") else ".md"))
        note.write_text(body or "---\nremote-images: true\n---\n\n# Coast\n\n"+"\n\n".join(f"![Ferry]({base+p if p.startswith('/') else p})" for p in paths))
        actions=actions.replace("SELECT_URL",f"writing-select {len(note.read_bytes())-len(paths[0])-1} {len(note.read_bytes())-1}")
        steps=root/"steps"
        steps.write_text(f"open {note}\n"+actions)
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")
        if allow:
            env["SIMPLEMD_BLOOD_TEST_PICTURE_PORT"]=str(server.server_port)
            env["SIMPLEMD_BLOOD_TEST_PICTURE_CERT"]="".join((root/"cert").read_text().splitlines()[1:-1])
        if not guard: env.pop("SIMPLEMD_BLOOD_EDIT_ONLY")
        result=subprocess.run([binary,"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=20)
        assert not result.returncode,(name,result.stderr[-800:],requests[-2:])
        print(name,flush=True)
        return result.stderr

    if "--late-layout" in sys.argv:
        gap="The ferry waits.\n\n"*60
        body="# Start\n\n[Across](#pier)\n\n"+gap+f"## Pier\n\n[Next](#hill)\n\n![Ferry]({base}/slow-photo)\n\n"+gap+"## Hill\n\nWalk.\n\n"+gap
        picture=Path(os.environ.get("SIDE_PICTURES",root))/("split-"+os.environ.get("SIDE_THEME","light")+".png")
        log=run("history",["/slow-photo"],f"""size 850 600
menu 84
preview-at Across
command-click
linked
mode-place
preview-at Next
command-click
at Hill
off-page Pier
menu 30
at Pier
linked
mode-place
web-states 0
no-image
menu 295
web-idle
reader-idle
web-states 1
mode-place
shot {picture}
linked
at Pier
reader-idle
web-image
menu 59
menu 84
at Pier
linked
mode-place""",body=body)
        rows=[tuple(map(int,s.split()[1:])) for s in log.splitlines() if s.startswith("mode-place ")]
        assert len(rows)==4 and rows[0][2]>0 and all(r[2]==rows[0][2] for r in rows),rows
        assert [path for path,_ in requests]==["/slow-photo"]
        print(rows)
        sys.exit()
    if "--editors" in sys.argv:
        for mode in (59,84):
            run(f"layout{mode}",[f"/layout{mode}"],f"menu {mode}\nwriting-select 0 0\nweb-button Load pictures\nclick\nweb-idle\nreader-idle\nweb-states 1\nweb-image\nmenu 187\nweb-image\nweb-output loaded")
        run("view",["/view"],"web-idle\nreader-idle\nmenu 49\npicture view\nweb-off\npicture closed\nweb-states 0\nno-image",True)
        run("mdx",["/mdx"],"menu 295\nweb-idle\nreader-idle\nweb-states 1\nweb-image",body=f"# Coast\n\n<img src=\"{base}/mdx\" alt=\"Hill\" />")
        run("mdx_literal",["/literal"],"menu 295\nweb-idle\nreader-idle\nweb-states 1\nweb-image",body=f'# Coast\n\n<Image src="{base}/literal" alt="Hill" />\n\n{{"![Not a picture]({base}/unsafe)"}}')
        assert sorted(p for p,_ in requests)==["/layout59","/layout84","/literal","/mdx","/view"],requests
        sys.exit()
    if "--boundary" in sys.argv:
        # Fabricate a globally addressed interface. No socket or DNS call is needed.
        probe=root/"peers.m"
        probe.write_text(r"""
#import <Foundation/Foundation.h>
static NSString *text_of(const uint8_t *s,size_t n) { return @""; }
#include "web.inc"
int main(void) {
    struct sockaddr_in me={.sin_len=sizeof me,.sin_family=AF_INET},mask=me,peer=me;
    struct ifaddrs iface={.ifa_addr=(struct sockaddr *)&me,.ifa_netmask=(struct sockaddr *)&mask};
    inet_pton(AF_INET,"203.0.113.1",&me.sin_addr);
    inet_pton(AF_INET,"255.255.255.0",&mask.sin_addr);
    assert(onLink((struct sockaddr *)&me,&iface));
    inet_pton(AF_INET,"203.0.113.44",&peer.sin_addr);
    assert(onLink((struct sockaddr *)&peer,&iface));
    inet_pton(AF_INET,"203.0.114.44",&peer.sin_addr);
    assert(!onLink((struct sockaddr *)&peer,&iface));
    struct sockaddr_in6 a={.sin6_len=sizeof a,.sin6_family=AF_INET6},m=a,b=a;
    iface.ifa_addr=(struct sockaddr *)&a;
    iface.ifa_netmask=(struct sockaddr *)&m;
    inet_pton(AF_INET6,"2001:db8:1::1",&a.sin6_addr);
    inet_pton(AF_INET6,"ffff:ffff:ffff:ffff::",&m.sin6_addr);
    inet_pton(AF_INET6,"2001:db8:1::5",&b.sin6_addr);
    assert(onLink((struct sockaddr *)&b,&iface));
    inet_pton(AF_INET6,"2001:db8:2::5",&b.sin6_addr);
    assert(!onLink((struct sockaddr *)&b,&iface));
}
""")
        if sys.platform == "linux":
            code = probe.read_text().split("int main(void)",1)[1]
            probe = root/"peers.c"
            probe.write_text("""#define _GNU_SOURCE
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <gdk-pixbuf/gdk-pixbuf.h>
static int offscreen;
static void sm_wake(void) {}
#include "web.inc"
int main(void)""" + code.replace(".sin_len=sizeof me,", "").replace(".sin6_len=sizeof a,", "").replace("onLink(", "on_link("))
            flags = subprocess.check_output(["pkg-config","--cflags","--libs","gdk-pixbuf-2.0"],text=True).split()
            subprocess.run(["clang","-I",build.parent/"app/linux",probe,*flags,"-lcurl","-o",root/"peers"],check=True)
        else:
            subprocess.run(["clang","-fobjc-arc","-I",build.parent/"app/native",probe,"-framework","Foundation",
                            "-framework","ImageIO","-framework","Security","-o",root/"peers"],check=True)
        subprocess.run([root/"peers"],check=True)
        run("exact",["/exact","/big","/inert"],"menu 295\nweb-idle\nweb-states 141\nreader-idle\nweb-output loaded")
        run("svg_only",["/inert"],"menu 295\nweb-idle\nreader-idle\nweb-image\nweb-output loaded")
        run("ipv6",["https://[fc00::2]/x","https://[fe80::1]/x","https://[::ffff:127.0.0.1]/x","https://100.64.0.1/x","https://localhost/x","https://printer.local/x"],"menu 295\nweb-idle\nweb-states 222222")
        run("truncated",["/truncated"],"menu 295\nweb-idle\nreader-idle\nweb-states 7\nweb-button Try Again")
        run("upper",[base.upper()+"/capital"],"menu 295\nweb-idle\nweb-states 1")
        assert sorted(p for p,_ in requests)==["/big","/capital","/exact","/inert","/inert","/truncated"],requests
        sys.exit()
    if "--media" in sys.argv:
        run("unguarded",["/denied"],"menu 295\nweb-idle\nweb-states 2",guard=False)
        run("preview",["/preview"],"scroll 32\nmenu 84\nreader-idle\nno-image\nmenu 59\nreader-idle\nno-image\nmenu 187\nweb-output missing")
        assert not requests,requests
        responsive=f'<picture><source srcset="{base}/small 1x, {base}/large 2x"><img src="{base}/fallback" alt="Harbor"></picture>'
        run("responsive",["/large"],"menu 295\nweb-idle\nreader-idle\nweb-states 1\nweb-image\nmenu 49\npicture large\nkey 27 0\nweb-output loaded",body=responsive)
        assert [p for p,_ in requests]==["/large"],requests
        other=root/"other.md"
        other.write_text(f"![Other]({base}/other)")
        run("scope",["/tab"],f"menu 295\nweb-idle\nweb-states 1\nopen {other}\nweb-states 0\nmenu 103\nweb-states 1\nmenu 101\nmenu 38\nweb-states 0")
        assert [p for p,_ in requests]==["/large","/tab"],requests
        run("split",["/right"],f"open {other}\nmenu 92\nweb-button Load pictures\nweb-right Load pictures\nclick\nweb-idle\nreader-idle\nweb-right loaded\nweb-states 0\nshot {build}/web-split.png")
        assert [p for p,_ in requests]==["/large","/tab","/right"],requests
        run("pool",[f"/pool{i}" for i in range(4)],"menu 295\nweb-idle\nweb-button Try Again")
        assert len(requests)==7
        sys.exit()
    if "--timeout" in sys.argv:
        start=time.monotonic()
        run("timeout",["/wait-timeout"],"menu 295\nweb-idle\nweb-states 6")
        assert 14<time.monotonic()-start<19
        sys.exit()
    run("default",["/a"],"reader-idle\nweb-button Load pictures\nno-image\nweb-states 0\nweb-output missing")
    run("blocked",["/a"],"menu 295\nweb-idle\nreader-idle\nweb-states 2",allow=False)
    assert not requests
    run("click",["/a?size=2%2F3#section"],f"web-button Load pictures\nshot {build}/web-off.png\nclick\nweb-idle\nweb-states 1\nreader-idle\nweb-image\nshot {build}/web-on.png\nweb-image\ncopy-web-address\nclipboard-is {base}/a?size=2%2F3#section\nweb-output loaded")
    run("always",["/b"],f"web-idle\nweb-states 1\nreader-idle\nweb-image\nshot {root}/auto.png\nweb-image\nweb-off\nweb-states 0\nweb-output missing",True)
    assert [p for p,_ in requests]==["/a?size=2%2F3","/b"]
    run("redirect",["/hop5","/hop6","/http","/private","/bad","/big"],"menu 295\nweb-idle\nreader-idle\nweb-states 132274\nweb-button Try Again")
    run("refuse",["http://127.0.0.1/x","https://[::1]/x","https://169.254.1.1/x","https://192.168.1.1/x","https://172.16.0.1/x",base.replace("//","//user:password@")+"/x"],"menu 295\nweb-idle\nreader-idle\nweb-states 222222")
    run("formats",["/svg","/stream"],"menu 295\nweb-idle\nweb-states 14")
    run("palette",["/retry"],"menu 36\ntype Load pictures\nchoices Load pictures\nkey 13 0\nweb-idle\nweb-states 5\nweb-button Try Again\nclick\nweb-idle\nweb-states 1")
    peak=0
    run("parallel",[f"/slow{i}" for i in range(12)],"menu 295\nweb-idle\nweb-states "+"1"*12)
    assert 1<peak<=6,peak
    run("count",[f"/count{i}" for i in range(201)],"menu 295\nweb-idle\nweb-states "+"1"*200)
    assert sum(p.startswith("/count") for p,_ in requests)==200
    other=root/"other.md"
    other.write_text("Other")
    for name,end in [("setting","web-off"),("address","menu 51\nSELECT_URL\ntype /new\nweb-idle\nweb-states 1"),("close",f"open {other}\nmenu 103\nmenu 101\nat Other")]:
        path="/wait-"+name
        run(name,[path],"reader-idle\nweb-states 0\n"+end+"\nreader-idle\nreader-idle",True)
        assert path in disconnects and time.monotonic()-disconnects[path]>.3,(name,disconnects)
    assert all(path!="/unsafe" for path,_ in requests)
    for _,headers in requests:
        assert headers["User-Agent"]=="ImageReader/1" and headers["Accept-Language"]=="*",headers
        assert set(map(str.lower,headers)) <= {"host","user-agent","accept-language","connection","accept","accept-encoding"},headers
    server.shutdown()
