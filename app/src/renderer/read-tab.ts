import type { RenderedBlock } from "../shared/render-core.js";
import type { SourceAnchor } from "./scroll-sync.js";

const TAB_BLOCK_LIMIT = 96;
const TAB_BYTE_LIMIT = 768 * 1024;
const blockBytes = (block: RenderedBlock) => 512 + 4 * block.html.length + 32 * (block.itemRanges?.length ?? 0);

export function readTabBlocks(blocks: RenderedBlock[], anchor: SourceAnchor, complete: boolean) {
  if (complete && blocks.length <= TAB_BLOCK_LIMIT && blocks.reduce((sum, block) => sum + blockBytes(block), 0) <= TAB_BYTE_LIMIT) {
    return { blocks, complete: true };
  }
  let at = 0;
  if (anchor.kind === "end") at = blocks.length - 1;
  else if (anchor.kind === "line") {
    at = anchor.block?.key ? blocks.findIndex(block => block.key === anchor.block!.key) : -1;
    if (at < 0) at = blocks.findIndex(block => block.sourceRange[1] > anchor.line);
  }
  const index = at < 0 ? Math.max(0, blocks.length - 1) : at;
  const nearby = blocks.slice(Math.max(0, index - 12), index + 24);
  if (nearby.reduce((sum, block) => sum + blockBytes(block), 0) <= TAB_BYTE_LIMIT) return { blocks: nearby, complete: false };

  // Keep the anchor and as much contiguous context as fits when nearby blocks are large.
  if (!blocks[index] || blockBytes(blocks[index]!) > TAB_BYTE_LIMIT) return { blocks: [], complete: false };
  let start = index, end = index + 1, bytes = blockBytes(blocks[index]!);
  while (end < Math.min(blocks.length, index + 24) && bytes + blockBytes(blocks[end]!) <= TAB_BYTE_LIMIT) bytes += blockBytes(blocks[end++]!);
  while (start > Math.max(0, index - 12) && bytes + blockBytes(blocks[start - 1]!) <= TAB_BYTE_LIMIT) bytes += blockBytes(blocks[--start]!);
  return { blocks: blocks.slice(start, end), complete: false };
}
