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
