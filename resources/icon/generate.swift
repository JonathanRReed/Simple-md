#!/usr/bin/env swift
// Rebuilds every shipped icon from the SVGs in this folder. macOS only, opens no windows.
// Run from anywhere: swift resources/icon/generate.swift
import AppKit

let source = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
let resources = source.deletingLastPathComponent()
let assets = resources.deletingLastPathComponent().appendingPathComponent("app/assets")

func load(_ name: String) -> NSImage {
    guard let image = NSImage(contentsOf: source.appendingPathComponent(name)) else { fatalError("Cannot read \(name)") }
    return image
}
let large = load("icon.svg"), at32 = load("icon-32.svg"), at16 = load("icon-16.svg")
let template = load("tray-template.svg"), template16 = load("tray-template-16.svg")

// `crop` trims that many of the 1024 artboard units from each side. `shadow` is the macOS Dock shadow.
func png(_ image: NSImage, _ size: Int, crop: CGFloat = 0, shadow: Bool = false) -> Data {
    let context = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: 0,
                            space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    let unit = CGFloat(size) / (1024 - 2 * crop)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(cgContext: context, flipped: false)
    if shadow {
        context.setShadow(offset: CGSize(width: 0, height: -12 * unit), blur: 28 * unit, color: CGColor(gray: 0, alpha: 0.28))
        context.beginTransparencyLayer(auxiliaryInfo: nil)
    }
    image.draw(in: NSRect(x: -crop * unit, y: -crop * unit, width: 1024 * unit, height: 1024 * unit))
    if shadow { context.endTransparencyLayer() }
    NSGraphicsContext.restoreGraphicsState()
    return NSBitmapImageRep(cgImage: context.makeImage()!).representation(using: .png, properties: [:])!
}

// 16 and 32 px have their own pixel-snapped artwork.
func icon(_ pixels: Int, crop: CGFloat = 0, shadow: Bool = false) -> Data {
    switch pixels {
    case 16: return png(at16, 16)
    case 32: return png(at32, 32)
    default: return png(large, pixels, crop: crop, shadow: shadow)
    }
}
// macOS: icon.svg already sits on Apple's 824-of-1024 grid. Windows and Linux get less margin and no shadow.
func mac(_ pixels: Int) -> Data { icon(pixels, shadow: true) }
func flat(_ pixels: Int) -> Data { icon(pixels, crop: 68) }

let iconset = FileManager.default.temporaryDirectory.appendingPathComponent("simplemd-\(UUID().uuidString).iconset")
try FileManager.default.createDirectory(at: iconset, withIntermediateDirectories: true)
defer { try? FileManager.default.removeItem(at: iconset) }
for points in [16, 32, 128, 256, 512] {
    try mac(points).write(to: iconset.appendingPathComponent("icon_\(points)x\(points).png"))
    try mac(points * 2).write(to: iconset.appendingPathComponent("icon_\(points)x\(points)@2x.png"))
}
let iconutil = try Process.run(URL(fileURLWithPath: "/usr/bin/iconutil"),
    arguments: ["-c", "icns", iconset.path, "-o", resources.appendingPathComponent("icon0.icns").path])
iconutil.waitUntilExit()
guard iconutil.terminationStatus == 0 else { fatalError("iconutil failed") }

// ICO: a directory of PNG images, largest stored as size byte 0.
let sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
let images = sizes.map(flat)
var ico = Data()
func word(_ value: Int) { withUnsafeBytes(of: UInt16(value).littleEndian) { ico.append(contentsOf: $0) } }
func long(_ value: Int) { withUnsafeBytes(of: UInt32(value).littleEndian) { ico.append(contentsOf: $0) } }
word(0); word(1); word(sizes.count)
var offset = 6 + 16 * sizes.count
for (size, image) in zip(sizes, images) {
    ico.append(contentsOf: [UInt8(size % 256), UInt8(size % 256), 0, 0])
    word(1); word(32); long(image.count); long(offset)
    offset += image.count
}
images.forEach { ico.append($0) }
try ico.write(to: resources.appendingPathComponent("icon1.ico"))

try flat(512).write(to: resources.appendingPathComponent("icon2.png"))
// Electron picks the @2x file up by name.
try png(template16, 16).write(to: assets.appendingPathComponent("trayTemplate.png"))
try png(template, 32).write(to: assets.appendingPathComponent("trayTemplate@2x.png"))
try icon(16).write(to: assets.appendingPathComponent("tray.png"))
try icon(32).write(to: assets.appendingPathComponent("tray@2x.png"))
print("Wrote icon0.icns, icon1.ico, icon2.png and the tray images.")
