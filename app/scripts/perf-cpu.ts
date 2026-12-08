import { dlopen, FFIType } from "bun:ffi";

type Counters = { started: bigint; cpuNs: bigint; instructions: bigint };
export type CpuSnapshot = { processes: Map<number, Counters>; reason?: undefined } | { processes?: undefined; reason: string };
export type CpuWork = { cpuMs: number; instructions: number | null; processes: number; reason?: undefined } |
  { cpuMs: null; instructions: null; processes: null; reason: string };

export function cpuSampler(): (pid: number) => CpuSnapshot {
  if (process.platform !== "darwin") return () => ({ reason: "Process-tree CPU snapshots are available on macOS." });
  try {
    const { symbols } = dlopen("/usr/lib/libSystem.B.dylib", {
      mach_timebase_info: { args: [FFIType.ptr], returns: FFIType.i32 },
      proc_listchildpids: { args: [FFIType.i32, FFIType.ptr, FFIType.i32], returns: FFIType.i32 },
      proc_pid_rusage: { args: [FFIType.i32, FFIType.i32, FFIType.ptr], returns: FFIType.i32 },
    });
    const timebase = new Uint32Array(2);
    if (symbols.mach_timebase_info(timebase) !== 0 || !timebase[0] || !timebase[1]) throw new Error("Invalid Mach timebase");
    const [numer, denom] = [BigInt(timebase[0]), BigInt(timebase[1])];
    // Darwin sys/resource.h: rusage_info_v4 is 16 UUID bytes and 35 uint64 fields.
    const usage = Buffer.alloc(296);
    const children = new Int32Array(256);
    return pid => {
      const processes = new Map<number, Counters>();
      const pending = [pid];
      for (const current of pending) {
        if (processes.has(current)) continue;
        const v4 = symbols.proc_pid_rusage(current, 4, usage) === 0;
        if (!v4 && symbols.proc_pid_rusage(current, 0, usage) !== 0) return { reason: `Could not read CPU counters for PID ${current}.` };
        processes.set(current, {
          started: usage.readBigUInt64LE(80),
          cpuNs: (usage.readBigUInt64LE(16) + usage.readBigUInt64LE(24)) * numer / denom,
          instructions: v4 && process.arch === "arm64" ? usage.readBigUInt64LE(248) : 0n,
        });
        const count = symbols.proc_listchildpids(current, children, children.byteLength);
        // libproc returns the number of PIDs, not the byte count returned by proc_listpids.
        if (count < 0 || count >= children.length) return { reason: `Could not enumerate children of PID ${current}.` };
        for (let i = 0; i < count; i++) if (children[i]! > 0) pending.push(children[i]!);
      }
      return { processes };
    };
  } catch (error) {
    return () => ({ reason: `Could not load macOS process counters: ${String(error)}` });
  }
}

export function cpuDelta(end: CpuSnapshot | undefined, start?: CpuSnapshot): CpuWork {
  const missing = (reason: string): CpuWork => ({ cpuMs: null, instructions: null, processes: null, reason });
  if (!end?.processes) return missing(end?.reason ?? "No CPU snapshot at first-readable.");
  if (start && !start.processes) return missing(start.reason);
  for (const [pid, before] of start?.processes ?? []) {
    if (end.processes.get(pid)?.started !== before.started) return missing(`PID ${pid} exited or changed during the sample.`);
  }
  let cpuNs = 0n, instructions = 0n, hasInstructions = true;
  for (const [pid, after] of end.processes) {
    const before = start?.processes?.get(pid);
    const cpu = after.cpuNs - (before?.cpuNs ?? 0n);
    const retired = after.instructions - (before?.instructions ?? 0n);
    if (cpu < 0n || retired < 0n) return missing(`CPU counters moved backwards for PID ${pid}.`);
    cpuNs += cpu;
    instructions += retired;
    hasInstructions &&= after.instructions > 0n && (!before || before.instructions > 0n);
  }
  return { cpuMs: Number(cpuNs) / 1e6, instructions: hasInstructions ? Number(instructions) : null, processes: end.processes.size };
}
