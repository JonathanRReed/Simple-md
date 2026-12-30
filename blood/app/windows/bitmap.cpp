#include "common.h"
#include "../shared/original.h"
#include <wincodec.h>
#include <shlwapi.h>
#include <wrl/client.h>
using Microsoft::WRL::ComPtr;

extern "C" u8 *frame(u64, int *, int *, float *);

// Only create a new PNG. Never truncate an existing file.
extern "C" u64 blood_ui_screenshot(u64 host, const u8 *path, u64 n) {
    int w, h;
    float scale;
    auto pixels = frame(host, &w, &h, &scale);
    auto file = wide(path, n);
    if (!pixels || file.size() < 5 || file.find(L'\0') != wstring::npos ||
        file.substr(file.size() - 4) != L".png")
        return 0;
    ComPtr<IWICImagingFactory> factory;
    ComPtr<IWICBitmapEncoder> encoder;
    ComPtr<IWICBitmapFrameEncode> image;
    ComPtr<IStream> stream;
    WICPixelFormatGUID format = GUID_WICPixelFormat32bppBGRA;
    if (FAILED(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER,
                                IID_PPV_ARGS(&factory))) ||
        FAILED(factory->CreateEncoder(GUID_ContainerFormatPng, nullptr, &encoder)) ||
        FAILED(SHCreateStreamOnFileEx(file.c_str(), STGM_WRITE | STGM_SHARE_EXCLUSIVE | STGM_FAILIFTHERE,
                                      FILE_ATTRIBUTE_NORMAL, TRUE, nullptr, &stream)) ||
        FAILED(encoder->Initialize(stream.Get(), WICBitmapEncoderNoCache)) ||
        FAILED(encoder->CreateNewFrame(&image, nullptr)) || FAILED(image->Initialize(nullptr)) ||
        FAILED(image->SetSize(w, h)) || FAILED(image->SetPixelFormat(&format)) ||
        format != GUID_WICPixelFormat32bppBGRA || FAILED(image->WritePixels(h, w * 4, w * h * 4, pixels)) ||
        FAILED(image->Commit()) || FAILED(encoder->Commit()))
        return 0;
    return 1;
}

// Decoders see a bounded byte stream, never a path, URL, or embedded markup.
struct Apartment {
    HRESULT result = CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    ~Apartment() { if (SUCCEEDED(result)) CoUninitialize(); }
};
static constexpr size_t input_limit = 25 << 20;
vector<u8> picture_bytes(const wstring &,u64 &);
static vector<u8> load_image(const wstring &path, bool &blocked) {
    blocked = true;
    if (path.compare(0,4,L"web:")==0) {
        u64 id;
        return picture_bytes(path,id);
    }
    if (!local(path)) return {};
    auto parent = directory(parent_of(path));
    if (parent.empty()) {
        auto error = GetLastError();
        blocked = error != ERROR_PATH_NOT_FOUND && error != ERROR_FILE_NOT_FOUND;
        return {};
    }
    if (parent != parent_of(path)) return {};
    HANDLE h = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                           FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (h == INVALID_HANDLE_VALUE) {
        auto error = GetLastError();
        blocked = error != ERROR_PATH_NOT_FOUND && error != ERROR_FILE_NOT_FOUND;
        return {};
    }
    BY_HANDLE_FILE_INFORMATION info;
    vector<u8> data;
    if (GetFileType(h) == FILE_TYPE_DISK && GetFileInformationByHandle(h, &info) &&
        !(info.dwFileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY)) &&
        final_path(h,path) == path) {
        blocked = info.nFileSizeHigh || info.nFileSizeLow > input_limit;
        if (!blocked && info.nFileSizeLow) {
            data.resize(info.nFileSizeLow);
            DWORD got;
            if (!ReadFile(h, data.data(), data.size(), &got, nullptr) || got != data.size()) data.clear();
        }
    }
    CloseHandle(h);
    return data;
}
#include <cmath>
#include "ink.h"
#include "svg.inc"
struct Picture {
    Drawing drawing;
    Apartment com;
    ComPtr<IWICImagingFactory> factory;
    ComPtr<IWICBitmapFrameDecode> frame;
    UINT w = 0, h = 0;

    bool open(const vector<u8> &data) {
        if (data.size() < 8 || data.size() > input_limit) return false;
        const GUID *codec = nullptr;
        if (!memcmp(data.data(), "\x89PNG\r\n\x1a\n", 8)) codec = &CLSID_WICPngDecoder;
        else if (!memcmp(data.data(), "\xff\xd8\xff", 3)) codec = &CLSID_WICJpegDecoder;
        else if (!memcmp(data.data(), "GIF8", 4)) codec = &CLSID_WICGifDecoder;
        if (!codec) {
            if (!drawing.parse(data)) return false;
            w=drawing.width;
            h=drawing.height;
            return true;
        }
        ComPtr<IWICBitmapDecoder> decoder;
        ComPtr<IStream> stream;
        stream.Attach(SHCreateMemStream(data.data(), data.size()));
        if (!stream || FAILED(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER,
                                                IID_PPV_ARGS(&factory))) ||
            FAILED(CoCreateInstance(*codec, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&decoder))) ||
            FAILED(decoder->Initialize(stream.Get(), WICDecodeMetadataCacheOnDemand)) ||
            FAILED(decoder->GetFrame(0, &frame)) || FAILED(frame->GetSize(&w, &h))) return false;
        return w && h && w <= 32768 && h <= 32768 && u64(w) * h <= 32000000;
    }
    bool pixels(u32 width, u32 height, u8 *out, size_t cap) {
        if (!width || !height || width > 16384 || height > 16384 ||
            u64(width) * height > 32000000 || cap < 4ULL * width * height) return false;
        if (!drawing.ops.empty()) {
            float sx=float(width)/w, sy=float(height)/h;
            auto ops=drawing.ops;
            for (auto &op:ops) {
                op.x*=sx; op.y*=sy; op.w*=sx; op.h*=sy;
                op.a*=sx; op.b*=sy;
                op.line*=std::min(sx,sy);
            }
            return sm_chart(ops.data(),ops.size(),nullptr,0,width,height,1,out,cap);
        }
        ComPtr<IWICBitmapScaler> scale;
        ComPtr<IWICFormatConverter> converter;
        IWICBitmapSource *source = frame.Get();
        if (width != w || height != h) {
            if (FAILED(factory->CreateBitmapScaler(&scale)) ||
                FAILED(scale->Initialize(source, width, height, WICBitmapInterpolationModeLinear))) return false;
            source = scale.Get();
        }
        if (FAILED(factory->CreateFormatConverter(&converter)) ||
            FAILED(converter->Initialize(source, GUID_WICPixelFormat32bppBGRA, WICBitmapDitherTypeNone,
                                         nullptr, 0, WICBitmapPaletteTypeCustom)) ||
            FAILED(converter->CopyPixels(nullptr, width * 4, width * height * 4, out))) return false;
        for (size_t i = 0; i < 4ULL * width * height; i += 4) {
            std::swap(out[i], out[i+2]);
            for (int j = 0; j < 3; ++j) out[i+j] = (out[i+j] * out[i+3] + 127) / 255;
        }
        return true;
    }
};
bool valid_picture(const vector<u8> &data) {
    Picture image;
    u8 pixel[4];
    return image.open(data) && image.pixels(1,1,pixel,sizeof pixel);
}
extern "C" u32 smt_picture_size(const u8 *path, u64 n, float *size) {
    Picture image;
    bool blocked = false;
    bool ok = image.open(load_image(wide(path, n), blocked));
    size[0] = ok ? float(image.w) : blocked ? -1.f : 0.f;
    size[1] = ok ? float(image.h) : 0.f;
    return ok;
}
extern "C" u32 smt_picture_pixels(const u8 *path, u64 n, u32 w, u32 h, u8 *out, u64 cap) {
    Picture image;
    bool blocked = false;
    return image.open(load_image(wide(path, n), blocked)) && image.pixels(w, h, out, cap);
}

// Hold each parent without delete sharing until the exclusive create finishes.
struct Parents {
    vector<HANDLE> pins;
    ~Parents() { for (auto h : pins) CloseHandle(h); }
    bool pin(const wstring &name) {
        HANDLE h = CreateFileW(name.c_str(), FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE,
                               nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
        if (h == INVALID_HANDLE_VALUE) return false;
        pins.push_back(h);
        BY_HANDLE_FILE_INFORMATION info;
        auto real = final_path(h,name);
        return GetFileInformationByHandle(h, &info) && (info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) &&
               !(info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) && real == name;
    }
};
extern "C" u32 sm_asset(const u8 *root, size_t n, const u8 *relative, size_t m, const u8 *data, size_t len) {
    auto dir = wide(root, n), file = wide(relative, m);
    if (!local(dir) || !relative_name(file) || !len || len > input_limit) return 0;
    auto ext = file.rfind('.');
    if (ext == wstring::npos || (file.substr(ext) != L".png" && file.substr(ext) != L".jpg" &&
        file.substr(ext) != L".jpeg" && file.substr(ext) != L".gif")) return 0;
    Picture image;
    if (!image.open(vector<u8>(data, data + len))) return 0;
    Parents parents;
    if (!parents.pin(dir)) return 0;
    for (size_t start = 0;;) {
        auto slash = file.find('/', start);
        auto part = file.substr(start, slash - start);
        if (part.empty() || part.back() == '.' || part.back() == ' ') return 0;
        dir += L"/" + part;
        if (slash == wstring::npos) break;
        if (!CreateDirectoryW(dir.c_str(), nullptr) && GetLastError() != ERROR_ALREADY_EXISTS) return 0;
        if (!parents.pin(dir)) return 0;
        start = slash + 1;
    }
    HANDLE h = CreateFileW(dir.c_str(), GENERIC_WRITE | DELETE, 0, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (h == INVALID_HANDLE_VALUE) return 0;
    DWORD wrote;
    bool ok = WriteFile(h, data, len, &wrote, nullptr) && wrote == len && FlushFileBuffers(h);
    if (!ok) {
        FILE_DISPOSITION_INFO remove{TRUE};
        SetFileInformationByHandle(h, FileDispositionInfo, &remove, sizeof remove);
    }
    CloseHandle(h);
    return ok;
}

#include <wincrypt.h>
#include <set>
#include <cmath>
// Encode fresh pixels so that file metadata and embedded objects never leave
// the decoder. PDF sheets use the opaque RGB variant of the same encoder.
vector<u8> encode_png(u8 *data, UINT w, UINT h, bool opaque) {
    Apartment com;
    ComPtr<IWICImagingFactory> factory;
    ComPtr<IWICBitmapEncoder> encoder;
    ComPtr<IWICBitmapFrameEncode> image;
    ComPtr<IStream> stream;
    GUID desired = opaque ? GUID_WICPixelFormat24bppBGR : GUID_WICPixelFormat32bppBGRA;
    GUID format = desired;
    UINT stride = w * (opaque ? 3 : 4);
    if (FAILED(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&factory))) ||
        FAILED(factory->CreateEncoder(GUID_ContainerFormatPng, nullptr, &encoder)) ||
        FAILED(CreateStreamOnHGlobal(nullptr, TRUE, &stream)) ||
        FAILED(encoder->Initialize(stream.Get(), WICBitmapEncoderNoCache)) ||
        FAILED(encoder->CreateNewFrame(&image, nullptr)) || FAILED(image->Initialize(nullptr)) ||
        FAILED(image->SetSize(w,h)) || FAILED(image->SetPixelFormat(&format)) || format != desired ||
        FAILED(image->WritePixels(h,stride,h*stride,data)) || FAILED(image->Commit()) || FAILED(encoder->Commit()))
        return {};
    STATSTG info{};
    if (FAILED(stream->Stat(&info, STATFLAG_NONAME)) || info.cbSize.QuadPart > 128ULL << 20 ||
        FAILED(stream->Seek({}, STREAM_SEEK_SET,nullptr))) return {};
    vector<u8> result(info.cbSize.LowPart);
    ULONG got;
    if (FAILED(stream->Read(result.data(),result.size(),&got)) || got != result.size()) return {};
    return result;
}
#include "../shared/images.h"
static std::set<std::pair<DWORD,u64>> seen;
static string encoded;
using IdentityKey=std::pair<DWORD,u64>;
static std::map<IdentityKey,string> cache;
static std::map<wstring,IdentityKey> aliases;
extern "C" u32 sm_output_proof();
extern "C" u32 sm_image_budget(u32 reset) {
    if (reset) reset_images();
    seen.clear();
    cache.clear();
    aliases.clear();
    return !exceeded;
}
bool export_image(const u8 *path, size_t n, vector<u8> &data) {
    auto file = wide(path,n);
    if (exceeded) return false;
    if (file.compare(0,4,L"web:")==0) {
        u64 token;
        data=picture_bytes(file,token);
        if (data.empty()) return false;
        IdentityKey id={0,~token};
        aliases[file]=id;
        if (seen.insert(id).second) charge_image(data.size(),false);
        return !exceeded;
    }
    if (!local(file)) return false;
    HANDLE h = CreateFileW(file.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
                           FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if (h == INVALID_HANDLE_VALUE) return false;
    BY_HANDLE_FILE_INFORMATION info;
    bool blocked = false;
    if (GetFileInformationByHandle(h,&info) && !info.nFileSizeHigh && info.nFileSizeLow <= input_limit) {
        IdentityKey id={info.dwVolumeSerialNumber,(u64(info.nFileIndexHigh)<<32) | info.nFileIndexLow};
        aliases[file]=id;
        if (seen.insert(id).second)
            charge_image(info.nFileSizeLow,false);
        if (!exceeded) data = load_image(file,blocked);
    }
    CloseHandle(h);
    return !data.empty();
}
extern "C" u64 sm_encode_picture(const u8 *path, size_t n, float w, float h) {
    if (!(w > 0 && h > 0) || exceeded) return 0;
    auto file = wide(path,n);
    vector<u8> data;
    if (!aliases.count(file) && !export_image(path,n,data)) return 0;
    auto key=aliases.at(file);
    if (!cache.count(key)) {
        Picture image;
        if (data.empty() && !export_image(path,n,data)) return 0;
        if (!image.open(data)) return 0;
        const char *kind=file.compare(0,4,L"web:") && image.drawing.ops.empty() ?
            original_image(data.data(),data.size()) : nullptr;
        vector<u8> png;
        if (kind) png=std::move(data);
        else {
            float scale = picture_scale(w,h,image.w,image.h,!image.drawing.ops.empty());
            UINT width = std::max(1u, UINT(std::ceil(scale*image.w)));
            UINT height = std::max(1u, UINT(std::ceil(scale*image.h)));
            vector<u8> pixels(4ULL*width*height);
            if (!image.pixels(width,height,pixels.data(),pixels.size())) return 0;
            for (size_t i = 0; i < pixels.size(); i += 4) {
                std::swap(pixels[i], pixels[i+2]);
                if (pixels[i+3]) for (int j=0; j<3; ++j)
                    pixels[i+j] = std::min(255, pixels[i+j]*255/pixels[i+3]);
            }
            png = encode_png(pixels.data(),width,height,false);
        }
        DWORD length = 0, flags = CRYPT_STRING_BASE64 | CRYPT_STRING_NOCRLF;
        if (png.empty() || !CryptBinaryToStringA(png.data(),png.size(),flags,nullptr,&length) || !length) return 0;
        string value(length,0);
        if (!CryptBinaryToStringA(png.data(),png.size(),flags,value.data(),&length)) return 0;
        value.resize(length);
        while (!value.empty() && !value.back()) value.pop_back();
        if (kind) value=string("data:image/")+kind+";base64,"+value;
        cache.emplace(key,std::move(value));
    } else if (sm_output_proof()) fprintf(stderr,"reused raster\n");
    encoded = cache.at(key);
    if (!charge_image(encoded.size(),true)) {
        return 0;
    }
    return encoded.size();
}
extern "C" void sm_png_bytes(u8 *out, size_t cap) {
    copy_bytes(encoded,out,cap);
    encoded.clear();
}
bool decode_sheet(const vector<u8> &png, u32 w, u32 h, vector<u8> &pixels) {
    Picture picture;
    if (!picture.open(png)) return false;
    pixels.resize(4ULL * w * h);
    if (!picture.pixels(w,h,pixels.data(),pixels.size())) return false;
    for (size_t i = 0; i < pixels.size(); i += 4) std::swap(pixels[i],pixels[i+2]);
    return true;
}
