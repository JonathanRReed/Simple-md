export const frontmatterFence = /---[^\S\r\n]*/.source;
const wholeFence = new RegExp(`^${frontmatterFence}$`);

export function isFrontmatterFence(line: string): boolean { return wholeFence.test(line); }
