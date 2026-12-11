import { stat } from "node:fs/promises";
import path from "node:path";
import { containedLocalFile } from "./document-urls.js";
import { readRegularFile } from "./files.js";
import { parseSrcset, type UrlContext } from "../shared/url-resolver.js";
import { defaultTreeAdapter as tree, parseFragment, serialize, type DefaultTreeAdapterTypes as P } from "parse5";

const IMAGE_MIME: Record<string, string> = {
  ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
  ".webp": "image/webp", ".svg": "image/svg+xml", ".avif": "image/avif", ".bmp": "image/bmp", ".ico": "image/x-icon",
};

export const MAX_IMAGE_BYTES = 25 * 1024 * 1024;
const EXPORT_IMAGE_BYTES = 64 * 1024 * 1024;
const EXPORT_ENCODED_IMAGE_BYTES = 128 * 1024 * 1024;
const IMAGE_CONCURRENCY = 4;

export async function embedLocalImages(sources: string[], context: UrlContext, warn: (message: string) => void = console.warn,
  { maxBytes = EXPORT_IMAGE_BYTES, read = readRegularFile }: { maxBytes?: number; read?: typeof readRegularFile } = {},
): Promise<string[]> {
  const local = [...new Set(sources.filter(source => /^file:/i.test(source)))];
  const bySource = new Map<string, string>();
  const byFile = new Map<string, Promise<string | null>>();
  let remaining = maxBytes;
  const skipped = (source: string, error: unknown) => {
    warn(`simplemd: skipped export image: ${source}: ${error instanceof Error ? error.message : String(error)}`);
  };
  for (let offset = 0; offset < local.length; offset += IMAGE_CONCURRENCY) {
    const group = await Promise.all(local.slice(offset, offset + IMAGE_CONCURRENCY).map(async source => {
      try {
        const file = await containedLocalFile(source, context);
        const ext = path.extname(file).toLowerCase();
        const mime = IMAGE_MIME[ext];
        if (!mime) throw new Error(`Cannot embed this image format: ${ext}`);
        const info = await stat(file);
        if (!info.isFile()) throw new Error("Only regular files can be opened.");
        if (info.size > MAX_IMAGE_BYTES) throw new Error("File exceeds the 25 MB read limit.");
        return { source, file, mime, size: info.size };
      } catch (error) {
        skipped(source, error);
        return null;
      }
    }));
    await Promise.all(group.map(async asset => {
      if (!asset) return;
      const { source, file, mime, size } = asset;
      let pending = byFile.get(file);
      if (!pending) {
        if (size > remaining) {
          skipped(source, "The 64 MiB aggregate export image budget was exceeded.");
          pending = Promise.resolve(null);
        } else {
          remaining -= size;
          pending = read(file, size, true).then(bytes => {
            remaining += size - bytes.byteLength;
            return `data:${mime};base64,${bytes.toString("base64")}`;
          }, error => {
            remaining += size;
            skipped(source, error);
            return null;
          });
        }
        byFile.set(file, pending);
      }
      const data = await pending;
      if (data) bySource.set(source, data + (/#gh-(?:light|dark)-mode-only$/.exec(source)?.[0] ?? ""));
    }));
  }
  return sources.map(source => bySource.get(source) ?? source);
}

export async function rewriteExportMedia(html: string, context: UrlContext, allowRemote: boolean, warn: (message: string) => void = console.warn) {
  const fragment = parseFragment(html);
  const stack = [...fragment.childNodes].reverse();
  const images: P.Element[] = [];
  let remoteMedia = false;
  const resources: { node: P.Element; attribute: "src" | "srcset"; candidates: ReturnType<typeof parseSrcset> }[] = [];
  while (stack.length) {
    const node = stack.pop()!;
    if (!tree.isElementNode(node)) continue;
    for (let i = node.childNodes.length - 1; i >= 0; i--) stack.push(node.childNodes[i]!);
    if (node.tagName === "img") images.push(node);
    const imageResource = node.tagName === "img" || node.tagName === "source";
    node.attrs = node.attrs.filter(attr => {
      if (node.tagName === "img" && attr.name === "loading") return false;
      if (imageResource && (attr.name === "src" || attr.name === "srcset")) {
        const candidates = attr.name === "srcset" ? parseSrcset(attr.value) : [{ url: attr.value, descriptor: "" }];
        resources.push({ node, attribute: attr.name, candidates });
        return false;
      }
      if (node.tagName === "video" && attr.name === "src") {
        if (!allowRemote || !/^https?:\/\//i.test(attr.value)) return false;
        remoteMedia = true;
      }
      return !/^file:/i.test(attr.value);
    });
  }
  const urls = [...new Set(resources.flatMap(({ candidates }) => candidates.map(({ url }) => url)))];
  const embedded = await embedLocalImages(urls, context, warn);
  const replacements = new Map(urls.map((url, i) => [url, embedded[i]!]));
  let remoteImages = false;
  let encodedBytes = 0;
  let omitted = 0;
  for (const { node, attribute, candidates } of resources) {
    const values: string[] = [];
    for (const { url, descriptor } of candidates) {
      const source = replacements.get(url) ?? "";
      const remote = /^https?:\/\//i.test(source);
      if (!/^data:image\//i.test(source) && !(allowRemote && remote)) continue;
      if (!remote) {
        if (encodedBytes + source.length > EXPORT_ENCODED_IMAGE_BYTES) { omitted++; continue; }
        encodedBytes += source.length;
      }
      remoteImages ||= remote;
      values.push(descriptor ? `${source} ${descriptor}` : source);
    }
    if (values.length) node.attrs.push({ name: attribute, value: values.join(", ") });
  }
  if (omitted) warn(`simplemd: skipped ${omitted} export image candidate(s): the 128 MiB encoded image budget was exceeded.`);
  for (const image of images) {
    if (image.attrs.some(attr => attr.name === "src" || attr.name === "srcset")) continue;
    const parent = image.parentNode;
    if (!parent) continue;
    if (tree.isElementNode(parent) && parent.tagName === "picture" && parent.childNodes.some(child =>
      tree.isElementNode(child) && child.tagName === "source" && child.attrs.some(attr => attr.name === "srcset"))) continue;
    const alt = image.attrs.find(attr => attr.name === "alt")?.value;
    tree.insertTextBefore(parent, alt ? `Image unavailable: ${alt}` : "Image unavailable", image);
    tree.detachNode(image);
  }
  return { html: serialize(fragment), remoteImages, remoteMedia };
}

export async function embedKatexFonts(css: string, readFont: (relativePath: string) => Promise<Buffer>): Promise<string> {
  const paths = new Set([...css.matchAll(/url\(["']?(fonts\/[^)"']+\.(?:woff2|woff|ttf))["']?\)/g)].map((match) => match[1]!));
  const fonts = new Map(await Promise.all([...paths].map(async (relativePath) => {
    const mime = relativePath.endsWith("woff2") ? "font/woff2" : relativePath.endsWith("woff") ? "font/woff" : "font/ttf";
    const data = await readFont(relativePath);
    return [relativePath, `url(data:${mime};base64,${data.toString("base64")})`] as const;
  })));
  return css.replace(/url\(["']?(fonts\/[^)"']+\.(?:woff2|woff|ttf))["']?\)/g, (url, relativePath: string) => fonts.get(relativePath) ?? url);
}

export const EXPORT_LIGHT_THEME = `
:root { color-scheme: light; --bg: #fff; --fg: #242426; --muted: #65656b; --rule: #dedee2; --accent: #315cc5; --code-bg: #f2f2f4; --tok-keyword: #cf222e; --tok-string: #0a3069; --tok-number: #0550ae; --tok-comment: #6e7781; --tok-name: #8250df; --tok-type: #953800; }
#stage { --bg: #fff; --fg: #242426; --muted: #454545; --rule: #dedee2; --code-bg: #f2f2f4; --link: #315cc5; --tok-keyword: #a51c30; --tok-string: #245e3b; --tok-number: #0550ae; --tok-comment: #59636e; --tok-name: #6b35b5; --tok-type: #953800; }
body { background: var(--bg); color: var(--fg); }
.shiki { color: var(--smd-foreground, var(--shiki-light)) !important; background-color: var(--smd-background, var(--code-bg)) !important; }
`;
