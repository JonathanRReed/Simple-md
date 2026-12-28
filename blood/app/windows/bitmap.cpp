#include "common.h"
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
static vector<u8> load_image(const wstring &path, bool &too_big) {
    if (!local(path)) return {};
    auto parent = directory(path.substr(0, path.rfind('/')));
    if (parent.empty() || parent.substr(2) != path.substr(0, path.rfind('/'))) return {};
    HANDLE h = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                           FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (h == INVALID_HANDLE_VALUE) return {};
    BY_HANDLE_FILE_INFORMATION info;
    vector<u8> data;
    if (GetFileType(h) == FILE_TYPE_DISK && GetFileInformationByHandle(h, &info) &&
        !(info.dwFileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY)) &&
        final_path(h).substr(0, parent.size()+1) == parent + L"/") {
        too_big = info.nFileSizeHigh || info.nFileSizeLow > input_limit;
        if (!too_big && info.nFileSizeLow) {
            data.resize(info.nFileSizeLow);
            DWORD got;
            if (!ReadFile(h, data.data(), data.size(), &got, nullptr) || got != data.size()) data.clear();
        }
    }
    CloseHandle(h);
    return data;
}
struct Picture {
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
        if (!codec) return false;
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
extern "C" u32 smt_picture_size(const u8 *path, u64 n, float *size) {
    Picture image;
    bool too_big = false;
    bool ok = image.open(load_image(wide(path, n), too_big));
    size[0] = ok ? float(image.w) : too_big ? -1.f : 0.f;
    size[1] = ok ? float(image.h) : 0.f;
    return ok;
}
extern "C" u32 smt_picture_pixels(const u8 *path, u64 n, u32 w, u32 h, u8 *out, u64 cap) {
    Picture image;
    bool too_big = false;
    return image.open(load_image(wide(path, n), too_big)) && image.pixels(w, h, out, cap);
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
        auto real = final_path(h);
        return GetFileInformationByHandle(h, &info) && (info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) &&
               !(info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) && real.size() > 2 && real.substr(2) == name;
    }
};
extern "C" u32 sm_asset(const u8 *root, size_t n, const u8 *relative, size_t m, const u8 *data, size_t len) {
    auto dir = wide(root, n), file = wide(relative, m);
    if (!local(dir) || !local(L"/" + file) || !len || len > input_limit) return 0;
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
