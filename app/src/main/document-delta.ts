import type { RenderedBlock, RenderedBlocks } from "../shared/render-core.js";
import { blockDelta, type BlockDelta } from "../shared/block-delta.js";

let document: { id: number; blocks: RenderedBlock[] } | undefined;
export function documentDelta(id: number, result: RenderedBlocks, reset = false): BlockDelta {
  const synced = !reset && document?.id === id;
  const delta = blockDelta(synced ? document!.blocks : [], result);
  // The receiver may still hold blocks of this document from before another one was rendered.
  if (!synced) delta.reset = true;
  document = { id, blocks: result.blocks };
  return delta;
}

export function releaseDocumentDelta(id: number): void { if (document?.id === id) document = undefined; }
