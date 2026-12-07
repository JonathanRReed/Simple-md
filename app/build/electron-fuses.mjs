import assert from "node:assert/strict";
import { FuseV1Options, getCurrentFuseWire } from "@electron/fuses";

export function electronFuses(platform) {
  return {
    runAsNode: false,
    enableNodeOptionsEnvironmentVariable: false,
    enableNodeCliInspectArguments: false,
    enableEmbeddedAsarIntegrityValidation: platform === "darwin" || platform === "win32",
    onlyLoadAppFromAsar: true,
  };
}

export async function verifyElectronFuses(executable, platform) {
  const wire = await getCurrentFuseWire(executable);
  const actual = {};
  for (const [key, enabled] of Object.entries(electronFuses(platform))) {
    const name = key[0].toUpperCase() + key.slice(1);
    const state = String.fromCharCode(wire[FuseV1Options[name]]);
    assert.equal(state, enabled ? "1" : "0", "Unexpected packaged Electron fuse " + name);
    actual[key] = state === "1";
  }
  return actual;
}
