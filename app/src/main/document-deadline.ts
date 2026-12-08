export class DocumentDeadlineError extends Error {
  constructor() { super("The volume is taking too long to respond."); }
}

export async function documentDeadline<T>(operation: Promise<T>, abort?: AbortController, ms = 10_000): Promise<T> {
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
