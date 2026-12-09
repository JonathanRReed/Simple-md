export class DocumentDeadlineError extends Error {
  constructor() { super("The volume is taking too long to respond."); }
}

const DOCUMENT_DEADLINE_MS = 10_000;

export function saveDeadlineMs(text: string, baseline = ""): number {
  const bytes = Math.max(Buffer.byteLength(text), Buffer.byteLength(baseline));
  return DOCUMENT_DEADLINE_MS + Math.min(64_000, Math.floor(bytes * 1000 / (1024 * 1024)));
}

export async function documentDeadline<T>(operation: Promise<T>, abort?: AbortController, ms = DOCUMENT_DEADLINE_MS): Promise<T> {
  let timeout: ReturnType<typeof setTimeout> | undefined;
  try {
    return await Promise.race([operation, new Promise<never>((_resolve, reject) => {
      timeout = setTimeout(() => {
        const error = new DocumentDeadlineError();
        abort?.abort(error);
        reject(error);
      }, ms);
    })]);
  } finally { clearTimeout(timeout); }
}
