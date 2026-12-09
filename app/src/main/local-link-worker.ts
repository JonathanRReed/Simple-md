import { parentPort, workerData } from "node:worker_threads";
import { checkLocalLinks } from "./local-links.js";

const { text, file, mdx, logicalPath } = workerData;
parentPort!.postMessage(await checkLocalLinks(text, file, mdx, logicalPath));
