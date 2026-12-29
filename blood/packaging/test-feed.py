"""Run the production C client against a disposable TLS origin and fresh keys."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import ssl
import subprocess
import tempfile
import threading
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from feed import body


class Origin(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        requests.append((self.path,set(self.headers.keys())))
        feed = self.path=="/feed"
        data = signed if feed else payload
        if mode=="slow":
            time.sleep(1)
            return
        if mode=="redirect" or mode=="redirect-file" and not feed:
            self.send_response(302)
            self.send_header("Location","https://localhost:1/unrelated")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data[:-1] if mode=="partial" and not feed else data)


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    exe = folder/"client"
    subprocess.run(["cc","-std=c17","-Wall","-Wextra","-Werror","packaging/feed-test.c",
                    "-lcurl","-lsodium","-o",exe],check=True)
    cert = folder/"server.crt"
    tls = folder/"server.key"
    subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
                    "-subj","/CN=localhost","-addext","subjectAltName=IP:127.0.0.1",
                    "-keyout",tls,"-out",cert],check=True,stderr=subprocess.PIPE)
    origin = ThreadingHTTPServer(("127.0.0.1",0),Origin)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert,tls)
    origin.socket = ctx.wrap_socket(origin.socket,server_side=True)
    threading.Thread(target=origin.serve_forever,daemon=True).start()
    url = f"https://127.0.0.1:{origin.server_port}"
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
    for name, data in [("SimpleMD-Blood-macOS-arm64.zip",b"apple"), ("SimpleMD-Blood-Windows-x64-Setup.exe",b"win32"),
                       ("SimpleMD-Blood-Linux-x64.deb",b"linux")]:
        (folder/name).write_bytes(data)
    for mode,system,result in [
        ("good",0,4), ("good",1,4), ("good",2,5), ("partial",1,11), ("short",0,11),
        ("swapped",0,11), ("oversize",0,11), ("bad-key",1,7), ("tamper",0,7),
        ("old",0,8), ("current",1,3), ("suffix",0,7), ("extra",0,7),
        ("redirect",1,10), ("redirect-file",0,10), ("slow",1,9)
    ]:
        version = {"old":"0.0.9","current":"0.1.0","suffix":"0.10.0-rc"}.get(mode,"0.10.0")
        message = body(version,folder)+(b"extra" if mode=="extra" else b"")
        signed = (Ed25519PrivateKey.generate() if mode=="bad-key" else key).sign(message)+message
        if mode=="tamper":
            signed = signed.replace(b"0.10.",b"0.11.")
        payload = {"short":b"a","swapped":b"win32","oversize":b"apple!"}.get(mode,[b"apple",b"win32",b""][system])
        requests = []
        print(mode,system,flush=True)
        subprocess.run([exe,cert,url,public,str(system),str(result)],check=True,timeout=4)
        assert requests[0][0]=="/feed" and all(headers=={"Host","Accept"} for _,headers in requests),requests
        assert len(requests)==(2 if result in (4,11) or mode=="redirect-file" else 1)
    # Run simultaneous readers of one profile through the real Linux worker.
    client = folder/"linux-client"
    flags = subprocess.check_output(["pkg-config","--cflags","--libs","gtk+-3.0","poppler-glib"],text=True).split()
    subprocess.run(["clang","-Werror","-O2","-ffunction-sections","-fdata-sections","-Wl,--gc-sections",
                    "packaging/linux-check.c","-o",client,*flags,"-lm","-licui18n","-licuuc"],check=True)
    mode = "good"
    requests = []
    args = [client,cert,url,public,folder]
    readers = [subprocess.Popen([*args,"0"]) for _ in range(8)]
    assert sorted(p.wait(timeout=6) for p in readers)==[0]+[2]*7
    assert len(requests)==1
    subprocess.run([*args,"1"],timeout=6,check=True)
    assert len(requests)==2 and all(path=="/feed" for path,_ in requests)
    print("Eight readers shared one automatic check. A manual check fetched only the feed.")
    origin.shutdown()
