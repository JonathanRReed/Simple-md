import AppKit
import QuickLookUI

@main struct PreviewCheck {
    static func main() throws {
        let file = URL(fileURLWithPath: CommandLine.arguments[1])
        let raw = "# Heading\n\nA **bold** [link](https://example.invalid) and 雪.\n\n![plot](http://127.0.0.1:8080/img)\n\n<script>alert(1)</script>\n"
        try Data(raw.utf8).write(to:file)
        let data = try BloodPreview.render(file)
        let text = try NSAttributedString(data:data, options:[.documentType:NSAttributedString.DocumentType.rtf],documentAttributes:nil)
        precondition(text.string.contains("Heading") && text.string.contains("A bold link and 雪."))
        precondition(!text.string.contains("127.0.0.1") && !text.string.contains("example.invalid"))
        text.enumerateAttributes(in:NSRange(location:0,length:text.length)) { attrs,_,_ in
            precondition(attrs[.link] == nil && attrs[.attachment] == nil)
        }
        _ = try BloodPreview.reply(file)
        try Data([0]).write(to:file)
        precondition((try? BloodPreview.render(file)) == nil)
        precondition((try? BloodPreview.render(URL(string:"https://example.invalid")!)) == nil)
        print("Static RTF, markup, link and image isolation, binary rejection and preview reply passed")
    }
}
