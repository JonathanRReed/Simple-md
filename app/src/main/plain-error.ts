import { DocumentDeadlineError } from "./document-deadline.js";
import { FileChangedDuringReadError, FileConflictError, FileEncodingError } from "./files.js";

// Messages SimpleMD writes itself already say what happened. Anything else is a code for the log.
const OURS = /^(?:This file|This folder|This volume|Could not restore|Export can replace|Config must|Choose |Move the original|Restore the original|The destination|The document changed|Save the file|The print |Only regular files|File exceeds)/;

/** One plain sentence for a failed file operation. The raw error goes to the log. */
export function fileErrorDetail(error: unknown, action: "open" | "write"): string {
  const code = error instanceof Error && "code" in error ? String(error.code) : "";
  if (code === "ENOENT" || code === "ENOTDIR") return action === "open" ? "The file is no longer there." : "The file or folder is missing.";
  if (code === "EACCES" || code === "EPERM" || code === "EROFS") return action === "open" ? "You don’t have permission to open this file." : "You don’t have permission to write to this location.";
  if (code === "EISDIR") return "That is a folder. Choose a file instead.";
  if (code === "ENOSPC") return "This volume is out of space.";
  if (code === "EIO") return "The volume could not complete the operation.";
  if (error instanceof DocumentDeadlineError || error instanceof FileConflictError || error instanceof FileEncodingError ||
      error instanceof FileChangedDuringReadError || error instanceof Error && OURS.test(error.message)) return error.message;
  console.error("simplemd: operation failed", error);
  return "SimpleMD could not complete the operation. Try again.";
}
