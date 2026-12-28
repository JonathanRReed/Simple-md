import AppKit

let samples = [
    ("Field notes.md", "# Field notes\n\nA pair of **barn owls** nested above the stable.\n\n## April 18\n\nThe first egg hatched before sunrise."),
    ("Garden.mdx", "---\ntags: garden\n---\nimport Seed from './seed'\n\n# In the garden\n\n<Seed />\n\nSow the peas after the last frost."),
    ("Plan.md", "A day on the river\n==================\n\n- Pack the tent\n- Meet at **North Landing**\n- Check the [forecast](weather.md)"),
    ("Snippet.md", "# Greeting\n\nTry it in the terminal.\n\n```sh\nname=Emi\necho \"Hello, $name\"\n```"),
    ("Snow.md", "# 札幌の雪\n\n雪の朝、駅まで歩きました。\n\n> The city was quiet."),
    ("Palette.md", "The first three colors are for the map.\n\n![Swatches](paint.dat)\n\n**Blue** marks the river.")
]

func picture(_ name: String, size: CGSize, draw: (CGContext) -> Void) throws {
    let context = CGContext(data: nil, width: Int(size.width)*2, height: Int(size.height)*2,
        bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    context.scaleBy(x: 2, y: 2)
    draw(context)
    let rep = NSBitmapImageRep(cgImage: context.makeImage()!)
    try rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "build/pictures/\(name).png"))
}
