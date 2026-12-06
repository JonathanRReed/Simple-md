import fs from "node:fs";

export function readProfileFile(file: string, limit: number): Buffer {
  const fd = fs.openSync(file, fs.constants.O_RDONLY | fs.constants.O_NONBLOCK);
  try {
    const stat = fs.fstatSync(fd);
    if (!stat.isFile() || stat.size >= limit) throw new Error("Invalid profile file.");
    const bytes = Buffer.allocUnsafe(limit);
    let length = 0;
    while (length < limit) {
      const count = fs.readSync(fd, bytes, length, limit - length, null);
      if (!count) return bytes.subarray(0, length);
      length += count;
    }
    throw new Error("Profile file exceeds its size limit.");
  } finally { fs.closeSync(fd); }
}
