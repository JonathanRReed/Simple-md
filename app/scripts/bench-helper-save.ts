import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

assert(process.platform === "darwin", "The save metadata benchmark requires macOS.");
const runs = Number(process.argv[2] ?? 20);
assert(Number.isSafeInteger(runs) && runs >= 1 && runs <= 1000, "Use 1 to 1000 iterations.");
const binary = process.env.SMD_BENCH_HELPER ?? path.resolve(import.meta.dir, "../native/target/release/simplemd-helper");
assert(fs.existsSync(binary), "Build the native helper first.");
const directory = fs.mkdtempSync(path.join(os.tmpdir(), "smd-helper-bench-"));
const original = path.join(directory, "original.md");
const replacement = path.join(directory, "replacement.md");
const attribute = "com.simplemd.benchmark";
const results = [];

try {
  for (const bytes of [4096, 2 * 1024 * 1024, 20 * 1024 * 1024]) {
    const before = Buffer.alloc(bytes, "a"), after = Buffer.alloc(bytes, "b");
    for (const extendedAttribute of [false, true]) {
      const samples: number[] = [];
      for (let i = 0; i < runs + 3; i++) {
        fs.writeFileSync(original, before, { flag: "wx" });
        fs.writeFileSync(replacement, after, { flag: "wx" });
        if (extendedAttribute) assert.equal(Bun.spawnSync(["/usr/bin/xattr", "-w", attribute, "save benchmark", original]).exitCode, 0);
        const start = performance.now();
        const child = Bun.spawn([binary, "--exchange-with-metadata", replacement, original], { stdout: "pipe", stderr: "pipe" });
        const timer = setTimeout(() => child.kill("SIGKILL"), 10_000);
        const exit = await child.exited.finally(() => clearTimeout(timer));
        const elapsed = performance.now() - start;
        assert.equal(exit, 0, await new Response(child.stderr).text());
        assert.equal(await new Response(child.stdout).text(), "", "Metadata copy failed.");
        if (i === 0) {
          assert(fs.readFileSync(original).equals(after) && fs.readFileSync(replacement).equals(before));
          const xattr = Bun.spawnSync(["/usr/bin/xattr", "-p", attribute, original]);
          assert.equal(xattr.exitCode === 0, extendedAttribute);
        }
        if (i >= 3) samples.push(elapsed);
        fs.unlinkSync(original);
        fs.unlinkSync(replacement);
      }
      samples.sort((a, b) => a - b);
      const pick = (p: number) => Number(samples[Math.ceil(p * samples.length) - 1]!.toFixed(3));
      results.push({ bytes, extendedAttribute, p50: pick(0.5), p95: pick(0.95) });
    }
  }
  console.log(JSON.stringify({ runs, warmups: 3, binary, filesystemType: fs.statfsSync(directory).type, unit: "ms", results }, null, 2));
} finally {
  fs.rmSync(directory, { recursive: true, force: true });
}
