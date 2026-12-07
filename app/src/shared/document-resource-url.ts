import { isDocumentId, type DocumentId } from "./types.js";

const scope = /[?&]simplemd-document=(\d+)$/;

// The renderer appends its own scope after resolving and sanitizing the source URL.
export function scopeDocumentResource(value: string, documentId: DocumentId): string {
  if (!value.startsWith("file:")) return value;
  const url = new URL(value);
  url.search += (url.search ? "&" : "?") + "simplemd-document=" + documentId;
  return url.href;
}

export function resourceDocumentId(url: URL): DocumentId | undefined {
  const match = scope.exec(url.search);
  const id = match && Number(match[1]);
  return isDocumentId(id) ? id : undefined;
}

export function unscopedDocumentResource(value: string): string {
  if (!value.startsWith("file:")) return value;
  const url = new URL(value);
  url.search = url.search.replace(scope, "");
  return url.href;
}
