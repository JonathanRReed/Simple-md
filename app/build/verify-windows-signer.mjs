import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const updaterRequire = createRequire(require.resolve("electron-updater"));
const { parseDn } = updaterRequire("builder-util-runtime");

// Use the same DN fields and case-sensitive comparison as electron-updater.
export function verifyWindowsSigner(subject, publisher) {
  const expected = publisher?.trim();
  if (!subject || !expected) throw new Error("Missing Windows signer subject or configured publisher.");
  const signer = parseDn(subject);
  const dn = parseDn(expected);
  const matches = dn.size ? [...dn].every(([key, value]) => signer.get(key) === value) : signer.get("CN") === expected;
  if (!matches) throw new Error("The installer publisher differs from SIMPLEMD_WINDOWS_PUBLISHER.");
}

if (import.meta.main) {
  verifyWindowsSigner(process.env.SIMPLEMD_WINDOWS_SIGNER_SUBJECT, process.env.SIMPLEMD_WINDOWS_PUBLISHER);
}
