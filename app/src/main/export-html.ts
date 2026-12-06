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

export async function embedLocalImages(sources: string[], context: UrlContext, warn: (message: string) => void = console.warn): Promise<string[]> {
  return Promise.all(sources.map(async (source) => {
    if (!source.startsWith("file:")) return source;
    try {
      const file = await containedLocalFile(source, context);
      const mime = IMAGE_MIME[path.extname(file).toLowerCase()];
      if (!mime) throw new Error(`Cannot embed this image format: ${path.extname(file)}`);
      const fragment = /#gh-(?:light|dark)-mode-only$/.exec(source)?.[0] ?? "";
      return `data:${mime};base64,${(await readRegularFile(file, MAX_IMAGE_BYTES)).toString("base64")}${fragment}`;
    } catch (error) {
      warn(`simplemd: skipped export image: ${source}: ${error instanceof Error ? error.message : String(error)}`);
      return source;
    }
  }));
}

export async function rewriteExportMedia(html: string, context: UrlContext, allowRemote: boolean, warn?: (message: string) => void) {
  const fragment = parseFragment(html);
  const stack = [...fragment.childNodes].reverse();
  const images: P.Element[] = [];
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
      return !/^file:/i.test(attr.value) && (allowRemote || node.tagName !== "video" || attr.name !== "src");
    });
  }
  const urls = [...new Set(resources.flatMap(({ candidates }) => candidates.map(({ url }) => url)))];
  const embedded = await embedLocalImages(urls, context, warn);
  const replacements = new Map(urls.map((url, i) => [url, embedded[i]!]));
  let remoteImages = false;
  for (const { node, attribute, candidates } of resources) {
    const values: string[] = [];
    for (const { url, descriptor } of candidates) {
      const source = replacements.get(url) ?? "";
      const remote = /^https?:\/\//i.test(source);
      if (!/^data:image\//i.test(source) && !(allowRemote && remote)) continue;
      remoteImages ||= remote;
      values.push(descriptor ? `${source} ${descriptor}` : source);
    }
    if (values.length) node.attrs.push({ name: attribute, value: values.join(", ") });
  }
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
  return { html: serialize(fragment), remoteImages };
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
.shiki { color: var(--smd-foreground, var(--shiki-light)) !important; background-color: var(--shiki-light-bg) !important; }
`;
