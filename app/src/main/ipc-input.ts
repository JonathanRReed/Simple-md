import { fileURLToPath } from "node:url";
import { localAbsolute } from "./cli-protocol.js";
import { MAX_DOCUMENT_BYTES } from "./files.js";

const MAX_PATH_LENGTH = 32_768;
const MAX_UPLOAD_BYTES = 25 * 1024 * 1024;

export function isDocumentText(value: unknown, maxBytes = MAX_DOCUMENT_BYTES): value is string {
  if (typeof value !== "string" || value.length > maxBytes) return false;
  // Most edits need only the O(1) UTF-16 length check.
  return value.length <= maxBytes / 3 || Buffer.byteLength(value, "utf8") <= maxBytes;
}

export function ipcText(value: unknown): string {
  if (!isDocumentText(value)) throw new TypeError("Expected document text within the 64 MiB limit.");
  return value;
}

export function ipcPath(value: unknown, platform = process.platform): string {
  const file = localAbsolute(value, platform);
  if (platform === "win32" && !/^[A-Za-z]:[\\/][^:\x00-\x1f]*$/.test(file)) throw new TypeError("Expected a local drive path.");
  return file;
}

export function ipcHref(value: unknown): string {
  if (typeof value !== "string" || value.length > MAX_PATH_LENGTH || value.includes("\0")) throw new TypeError("Invalid link URL.");
  if (value.startsWith("file:")) ipcPath(fileURLToPath(value));
  return value;
}

export function isImageUpload(bytes: unknown, ext: unknown): bytes is Uint8Array {
  return bytes instanceof Uint8Array && bytes.byteLength > 0 && bytes.byteLength <= MAX_UPLOAD_BYTES
    && typeof ext === "string" && /^\.?[a-z]{2,8}$/i.test(ext);
}
