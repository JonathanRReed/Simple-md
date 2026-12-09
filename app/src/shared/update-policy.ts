export const updateInterval = 24 * 60 * 60 * 1000;
export type UpdateGate = {
  packaged: boolean;
  metadata: boolean;
  platform: NodeJS.Platform;
  signed: boolean;
  enabled: boolean;
  manual: boolean;
  now: number;
  lastCheck: number;
};
export function updateDecision(gate: UpdateGate): "check" | "development" | "unsigned" | "unsupported" | "disabled" | "recent" {
  if (!gate.packaged) return "development";
  if (gate.platform !== "darwin" && gate.platform !== "win32") return "unsupported";
  if (!gate.metadata) return "unsupported";
  if (!gate.signed) return "unsigned";
  if (gate.manual) return "check";
  if (!gate.enabled) return "disabled";
  if (gate.lastCheck > 0 && gate.now - gate.lastCheck < updateInterval) return "recent";
  return "check";
}
