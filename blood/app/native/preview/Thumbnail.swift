import AppKit
import QuickLookThumbnailing

@objc(ThumbnailProvider)
final class ThumbnailProvider: QLThumbnailProvider {
    override func provideThumbnail(for request: QLFileThumbnailRequest,
                                   _ handler: @escaping (QLThumbnailReply?, Error?) -> Void) {
        do {
            let (card, _) = try ThumbnailCard.read(request.fileURL)
            let size = request.maximumSize
            let scale = request.scale
            let dark = NSAppearance.currentDrawing().bestMatch(from:[.aqua, .darkAqua]) == .darkAqua
            let reply = QLThumbnailReply(contextSize: size) { context in
                context.saveGState()
                context.scaleBy(x: scale, y: scale)
                card.draw(in: context, size: size, dark: dark)
                context.restoreGState()
                return true
            }
            reply.extensionBadge = card.badge
            handler(reply, nil)
        } catch { handler(nil, error) }
    }
}
