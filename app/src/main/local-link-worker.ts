import { parentPort, workerData } from "node:worker_threads";
import { checkLocalLinks } from "./local-links.js";

type LinkCheckRequest = {
  id: number;
  text: string;
  file: string | null;
  mdx: boolean;
  logicalPath?: string;
};

const port = parentPort;
if (!port) throw new Error("The local link worker requires a parent port");

if (workerData && typeof workerData === "object" && "text" in workerData) {
  const { text, file, mdx, logicalPath } = workerData as Omit<LinkCheckRequest, "id">;
  port.postMessage(await checkLocalLinks(text, file, mdx, logicalPath));
} else {
  port.on("message", async (request: LinkCheckRequest) => {
    try {
      const value = await checkLocalLinks(request.text, request.file, request.mdx, request.logicalPath);
      port.postMessage({ id: request.id, value });
    } catch (error) {
      port.postMessage({ id: request.id, error: error instanceof Error ? error.message : String(error) });
    }
  });
}
