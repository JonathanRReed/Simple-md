import { realpath, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import type { DocumentId, DocumentLocation, OpenIntent } from "../shared/types.js";
import { linkLocation } from "../shared/link-location.js";
import { resolveAuthorUrl } from "../shared/url-resolver.js";
import { astroRouteFile, containedLocalFile, documentAuthorizationContext, isInsideFolder } from "./document-urls.js";
import { isMarkdown } from "./files.js";

export async function openDocumentLink(href: string, intent: OpenIntent, newTab: boolean, current: { path: string | null; logicalPath?: string; documentId: DocumentId }, actions: {
  external(url: string): Promise<unknown>;
  /** The link names something real that SimpleMD cannot show. */
  unsupported?(file: string, folder: boolean): void;
  open(file: string, intent: OpenIntent, inPlace: boolean, id: DocumentId, location?: DocumentLocation, logicalPath?: string): Promise<boolean>;
}): Promise<boolean> {
  if (/^(https?:|mailto:)/i.test(href)) { await actions.external(href); return false; }
  if (!current.path) return false;
  const urls = documentAuthorizationContext(current.path, current.logicalPath);
  const resolved = href.startsWith("file:") ? href : resolveAuthorUrl(href, "anchor", urls);
  if (!resolved || !resolved.startsWith("file:")) return false;
  try {
    const route = await astroRouteFile(resolved, urls);
    if (route) return actions.open(route, intent, !newTab, current.documentId, linkLocation(resolved));
    const canonical = await containedLocalFile(resolved, urls);
    let target = fileURLToPath(resolved);
    const info = await stat(canonical);
    // LICENSE and Makefile are text. A dotfile such as .env is not opened from a link.
    const text = (file: string) => isMarkdown(file) || !path.basename(file).includes(".");
    if (!info.isFile() || !text(target) || !text(canonical)) {
      actions.unsupported?.(canonical, info.isDirectory());
      return !!actions.unsupported;
    }
    const folder = path.dirname(current.path);
    if (urls.openedBaseUrl && isInsideFolder(folder, target)) {
      const opened = path.join(fileURLToPath(urls.openedBaseUrl), path.relative(folder, target));
      if (await realpath(opened).catch(() => null) === canonical) target = opened;
    }
    const location = linkLocation(resolved);
    return target === canonical
      ? actions.open(canonical, intent, !newTab, current.documentId, location)
      : actions.open(canonical, intent, !newTab, current.documentId, location, target);
  } catch { return false; }
}
