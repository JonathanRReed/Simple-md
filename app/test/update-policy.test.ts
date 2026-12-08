import { expect, test } from "bun:test";
import { updateDecision, updateInterval, type UpdateGate } from "../src/shared/update-policy.js";

const release: UpdateGate = { packaged: true, metadata: true, platform: "darwin", signed: true,
  enabled: true, manual: false, now: updateInterval * 3, lastCheck: 0 };
test("updates skip development and unsigned macOS, including manual requests", () => {
  for (const manual of [false, true]) {
    expect(updateDecision({ ...release, manual, packaged: false })).toBe("development");
    expect(updateDecision({ ...release, manual, signed: false })).toBe("unsigned");
  }
});
test("automatic checks respect preference and persisted daily limit", () => {
  expect(updateDecision(release)).toBe("check");
  expect(updateDecision({ ...release, enabled: false })).toBe("disabled");
  expect(updateDecision({ ...release, lastCheck: release.now - updateInterval + 1 })).toBe("recent");
  expect(updateDecision({ ...release, lastCheck: release.now - updateInterval })).toBe("check");
  expect(updateDecision({ ...release, lastCheck: release.now + 100 })).toBe("recent");
  expect(updateDecision({ ...release, enabled: false, lastCheck: release.now, manual: true })).toBe("check");
});
test("Windows requires a publisher, and Linux uses manual package management", () => {
  for (const manual of [false, true]) {
    expect(updateDecision({ ...release, platform: "win32", signed: false, manual })).toBe("unsigned");
    expect(updateDecision({ ...release, platform: "win32", manual })).toBe("check");
    expect(updateDecision({ ...release, platform: "linux", manual })).toBe("unsupported");
  }
});
test("packages without app-update.yml skip automatic and manual updates", () => {
  for (const platform of ["darwin", "win32"] as const) {
    for (const manual of [false, true]) {
      expect(updateDecision({ ...release, platform, metadata: false, manual })).toBe("unsupported");
      expect(updateDecision({ ...release, platform, metadata: true, manual })).toBe("check");
    }
  }
});
