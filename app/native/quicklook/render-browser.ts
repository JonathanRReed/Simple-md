import "../../src/shared/render-browser.js";
import { embedStaticImages } from "../../src/shared/static-images.js";
import { serialize, serializeOuter, defaultTreeAdapter as tree, type DefaultTreeAdapterTypes as P } from "parse5";

function utf8Bytes(text: string): number {
  let bytes = text.length;
  for (let i = 0; i < text.length; i++) {
    const unit = text.charCodeAt(i);
    if (unit >= 0xd800 && unit <= 0xdbff && (text.charCodeAt(i + 1) & 0xfc00) === 0xdc00) {
      bytes += 2;
      i++;
    } else if (unit >= 0x800) bytes += 2;
    else if (unit >= 0x80) bytes++;
  }
  return bytes;
}

function embedQuickLookImages(document: P.Document, resources: Record<string, string>, limit: number): string {
  const safeResources = new Map(Object.entries(resources).filter(([, data]) =>
    /^data:image\/(?:png|jpeg|gif|webp);base64,[A-Za-z0-9+/=]+$/.test(data)));
  if (!safeResources.size) return embedStaticImages(document, {});

  const candidates: { node: P.Element; parent: P.ParentNode; index: number; url: string; data: string }[] = [];
  const pending = [{ parent: document as P.ParentNode, index: 0 }];
  while (pending.length) {
    const entry = pending[pending.length - 1]!;
    if (entry.index >= entry.parent.childNodes.length) {
      pending.pop();
      continue;
    }
    const index = entry.index++;
    const node = entry.parent.childNodes[index]!;
    if (!tree.isElementNode(node)) continue;
    if (node.tagName === "img") {
      const url = node.attrs.find(attr => attr.name === "src")?.value;
      const data = url && safeResources.get(url);
      if (url && data) candidates.push({ node, parent: entry.parent, index, url, data });
    } else pending.push({ parent: node, index: 0 });
  }

  // Start with the exact UTF-8 cost of the document with all images as placeholders.
  const baseline = embedStaticImages(document, {});
  let remaining = limit - utf8Bytes(baseline);
  let embedded = false;
  const probe = tree.createDocumentFragment();
  const sample = "data:image/png;base64,AA==";
  for (const { node, parent, index, url, data } of candidates) {
    const placeholder = parent.childNodes[index]!;
    const placeholderBytes = utf8Bytes(serializeOuter(placeholder));
    if (data.length > remaining + placeholderBytes) continue;

    // Use the shared image rewriter for the final tag's attributes with a short data URL.
    tree.appendChild(probe, node);
    const imageBytes = utf8Bytes(embedStaticImages(probe, { [url]: sample })) - sample.length + data.length;
    tree.detachNode(node);
    const cost = imageBytes - placeholderBytes;
    if (cost > remaining) continue;

    node.attrs.find(attr => attr.name === "src")!.value = data;
    tree.insertBefore(parent, node, placeholder);
    tree.detachNode(placeholder);
    remaining -= cost;
    embedded = true;
  }
  return embedded ? serialize(document) : baseline;
}

Object.assign(Reflect.get(globalThis, "SimpleMDRenderCore"), { embedStaticImages: embedQuickLookImages });
