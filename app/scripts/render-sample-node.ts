// The entry bundled for Node by nodeRenderSamples. It prints one render sample.
import { renderSample } from "./render-sample";

console.log(JSON.stringify(await renderSample()));
