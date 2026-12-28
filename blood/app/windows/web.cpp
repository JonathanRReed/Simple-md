// Download into a bounded memory buffer. Only the image decoder sees its bytes.
#include "common.h"
#include <winsock2.h>
#include <ws2tcpip.h>
#include <iphlpapi.h>
#include <atomic>
#include <memory>
#include <mutex>
#define CURL_STATICLIB
#include <curl/curl.h>

extern "C" void sm_wake();
extern "C" bool sm_private_pictures();
bool valid_picture(const vector<u8> &data);

static std::mutex transfers;
static size_t held;
struct Download {
    vector<u8> bytes;
    std::atomic<bool> cancelled{false};
    u32 state=0;
    bool blocked=false,full=false,drive=false,loopback=false;
    string url;
    void clear() {
        held-=bytes.size();
        vector<u8>().swap(bytes);
    }
};
using Transfer=std::shared_ptr<Download>;
static std::map<u64,Transfer> pictures;
static u64 sequence;
static unsigned pending;

// As on Linux, check the actual address selected for every connection.
// Exclude addresses on a directly connected network as well as private ranges.
static bool public_peer(const sockaddr *peer) {
    if (peer->sa_family==AF_INET) {
        u32 a=ntohl(((const sockaddr_in *)peer)->sin_addr.s_addr);
        if (!(a>>24) || a>>24==10 || a>>24==127 || a>>22==0x191 || a>>16==0xa9fe ||
            a>>20==0xac1 || a>>16==0xc0a8 || a>>16==0xc000 || a>>15==0x18c24 || a>>24>=224)
            return false;
    } else if (peer->sa_family==AF_INET6) {
        auto a=((const sockaddr_in6 *)peer)->sin6_addr.s6_addr;
        if ((a[0]&0xe0)!=0x20 || (a[0]==0x20 && (a[1]==2 || (a[1]==1 && !a[2])))) return false;
    } else return false;
    ULONG size=16384;
    vector<u8> info(size);
    ULONG result;
    do {
        info.resize(size);
        result=GetAdaptersAddresses(peer->sa_family,GAA_FLAG_INCLUDE_PREFIX,nullptr,
                                    (IP_ADAPTER_ADDRESSES *)info.data(),&size);
    } while (result==ERROR_BUFFER_OVERFLOW && size<=1024*1024);
    if (result!=NO_ERROR) return false;
    for (auto adapter=(IP_ADAPTER_ADDRESSES *)info.data();adapter;adapter=adapter->Next) {
        for (auto item=adapter->FirstUnicastAddress;item;item=item->Next) {
            auto addr=item->Address.lpSockaddr;
            if (!addr || addr->sa_family!=peer->sa_family) continue;
            int offset=peer->sa_family==AF_INET?offsetof(sockaddr_in,sin_addr):offsetof(sockaddr_in6,sin6_addr);
            auto a=(const u8 *)peer+offset,b=(const u8 *)addr+offset;
            int bits=item->OnLinkPrefixLength;
            if (bits<1 || bits>(peer->sa_family==AF_INET?32:128)) return false;
            int i=0;
            while (i<bits && !((a[i/8]^b[i/8])&(128>>(i%8)))) ++i;
            if (i==bits) return false;
        }
    }
    return true;
}
static curl_socket_t open_picture(void *ctx,curlsocktype,curl_sockaddr *dest) {
    auto &d=*(Download *)ctx;
    if (d.loopback ? dest->family!=AF_INET || ntohl(((sockaddr_in *)&dest->addr)->sin_addr.s_addr)!=INADDR_LOOPBACK
                   : !public_peer(&dest->addr)) {
        d.blocked=true;
        return CURL_SOCKET_BAD;
    }
    return socket(dest->family,dest->socktype,dest->protocol);
}
static size_t receive(char *ptr,size_t width,size_t count,void *ctx) {
    auto &d=*(Download *)ctx;
    size_t n=width*count;
    std::lock_guard<std::mutex> lock(transfers);
    if (n>20000000-d.bytes.size() || n>64*1024*1024-held) d.full=true;
    if (d.full || d.cancelled) return 0;
    held+=n;
    d.bytes.insert(d.bytes.end(),ptr,ptr+n);
    return n;
}
struct RequestHandles {
    CURL *easy=curl_easy_init();
    CURLM *multi=curl_multi_init();
    CURLU *url=curl_url();
    curl_slist *headers=nullptr;
    ~RequestHandles() {
        if (multi && easy) curl_multi_remove_handle(multi,easy);
        if (easy) curl_easy_cleanup(easy);
        if (multi) curl_multi_cleanup(multi);
        if (url) curl_url_cleanup(url);
        curl_slist_free_all(headers);
    }
    string part(CURLUPart key) {
        char *p=nullptr;
        if (curl_url_get(url,key,&p,0)) return {};
        string result(p);
        curl_free(p);
        return result;
    }
};
static u32 fetch(Download &d) {
    const auto deadline=GetTickCount64()+15000;
    for (int hop=0;hop<=5;hop++) {
        RequestHandles h;
        if (!h.easy || !h.multi || !h.url || d.cancelled) return 5;
        if (curl_url_set(h.url,CURLUPART_URL,d.url.c_str(),CURLU_DISALLOW_USER) ||
            _stricmp(h.part(CURLUPART_SCHEME).c_str(),"https")) return 2;
        auto host=h.part(CURLUPART_HOST);
        if (host.find_first_of(".:")==string::npos || host.find('%')!=string::npos ||
            (host.size()>=6 && !_stricmp(host.c_str()+host.size()-6,".local")) ||
            (host.size()>=7 && !_stricmp(host.c_str()+host.size()-7,".local."))) return 2;
        if (d.drive) {
            auto port=getenv("SIMPLEMD_BLOOD_TEST_PICTURE_PORT");
            auto cert=getenv("SIMPLEMD_BLOOD_TEST_PICTURE_CERT");
            if (!getenv("SIMPLEMD_BLOOD_EDIT_ONLY") || !port || !*port || !cert || !*cert ||
                host!="127.0.0.1" || h.part(CURLUPART_PORT)!=port) return 2;
            string pem="-----BEGIN CERTIFICATE-----\n"+string(cert)+"\n-----END CERTIFICATE-----\n";
            curl_blob ca{pem.data(),pem.size(),CURL_BLOB_COPY};
            if (curl_easy_setopt(h.easy,CURLOPT_CAINFO_BLOB,&ca)) return 5;
            d.loopback=true;
        }
        h.headers=curl_slist_append(nullptr,"Accept-Language: *");
        h.headers=curl_slist_append(h.headers,"Connection: close");
        curl_easy_setopt(h.easy,CURLOPT_HTTPHEADER,h.headers);
        curl_easy_setopt(h.easy,CURLOPT_USERAGENT,"ImageReader/1");
        curl_easy_setopt(h.easy,CURLOPT_URL,d.url.c_str());
        curl_easy_setopt(h.easy,CURLOPT_PROXY,"");
        curl_easy_setopt(h.easy,CURLOPT_PROTOCOLS_STR,"https");
        curl_easy_setopt(h.easy,CURLOPT_OPENSOCKETFUNCTION,open_picture);
        curl_easy_setopt(h.easy,CURLOPT_OPENSOCKETDATA,&d);
        curl_easy_setopt(h.easy,CURLOPT_WRITEFUNCTION,receive);
        curl_easy_setopt(h.easy,CURLOPT_WRITEDATA,&d);
        curl_easy_setopt(h.easy,CURLOPT_MAXFILESIZE_LARGE,curl_off_t(20000000));
        if (curl_multi_add_handle(h.multi,h.easy)) return 5;
        int running=1;
        while (running && !d.cancelled && GetTickCount64()<deadline) {
            if (curl_multi_perform(h.multi,&running)) return 5;
            if (running) curl_multi_poll(h.multi,nullptr,0,30,nullptr);
        }
        int count;
        auto msg=curl_multi_info_read(h.multi,&count);
        if (d.blocked) return 2;
        if (!msg || msg->data.result==CURLE_OPERATION_TIMEDOUT) return 6;
        if (d.full || msg->data.result==CURLE_FILESIZE_EXCEEDED) return 4;
        long status=0;
        curl_easy_getinfo(h.easy,CURLINFO_RESPONSE_CODE,&status);
        // A redirect needs only complete headers. Schannel can report a
        // receive error when an HTTP/1.0 peer closes without a body length.
        if (status==301 || status==302 || status==303 || status==307 || status==308) {
            curl_header *location=nullptr;
            if (curl_easy_header(h.easy,"Location",0,CURLH_HEADER,-1,&location) ||
                location->amount!=1 || strlen(location->value)>8192 ||
                curl_url_set(h.url,CURLUPART_URL,location->value,CURLU_DISALLOW_USER)) return 2;
            d.url=h.part(CURLUPART_URL);
            if (d.url.empty() || d.url.size()>8192) return 2;
            std::lock_guard<std::mutex> lock(transfers);
            d.clear();
            continue;
        }
        if (msg->data.result!=CURLE_OK || status!=200) return 5;
        return valid_picture(d.bytes)?1:7;
    }
    return 3;
}
static DWORD WINAPI read_picture(void *ctx) {
    std::unique_ptr<Transfer> job((Transfer *)ctx);
    auto &d=**job;
    u32 state=fetch(d);
    {
        std::lock_guard<std::mutex> lock(transfers);
        d.state=state;
        if (state!=1 || d.cancelled) d.clear();
        --pending;
    }
    sm_wake();
    return 0;
}
extern "C" u64 sm_picture_start(const u8 *raw,size_t n) {
    static auto initialized=curl_global_init(CURL_GLOBAL_DEFAULT);
    if (initialized || !n || n>8192 || memchr(raw,0,n)) return 0;
    std::lock_guard<std::mutex> lock(transfers);
    if (pending>=6) return 0;
    auto job=std::make_shared<Download>();
    job->url.assign((const char *)raw,n);
    job->drive=sm_private_pictures();
    auto ctx=new Transfer(job);
    if (!QueueUserWorkItem(read_picture,ctx,WT_EXECUTELONGFUNCTION)) { delete ctx; return 0; }
    ++pending;
    pictures[++sequence]=job;
    return sequence;
}
extern "C" u32 sm_picture_state(u64 token,u32 remove) {
    std::lock_guard<std::mutex> lock(transfers);
    auto i=pictures.find(token);
    if (i==pictures.end()) return 8;
    auto &job=*i->second;
    u32 state=job.state;
    if (remove) {
        job.cancelled=true;
        if (state) job.clear();
        pictures.erase(i);
    }
    return state;
}
vector<u8> picture_bytes(const wstring &path,u64 &id) {
    if (path.size()<=4 || path.compare(0,4,L"web:") || path.find_first_not_of(L"0123456789",4)!=wstring::npos) return {};
    id=wcstoull(path.c_str()+4,nullptr,10);
    std::lock_guard<std::mutex> lock(transfers);
    auto i=pictures.find(id);
    if (i==pictures.end() || i->second->state!=1) return {};
    return i->second->bytes;
}
