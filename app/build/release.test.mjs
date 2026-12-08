import { expect, test } from "bun:test";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import os from "node:os";
import YAML from "yaml";
import { macReleasePlan } from "./release-mac.mjs";
import { feed, releaseConfig, releaseVersion, windowsReleaseConfig, verifyWindowsPublisher } from "./release-config.mjs";
import { verifyWindowsSigner } from "./verify-windows-signer.mjs";
import { nativePlan, appDir } from "./native.mjs";
import { digest, releaseInventory, validateReleaseInventory, refreshUpdateMetadata, writeChecksums } from "./release-metadata.mjs";
import { generateManifests } from "../../packaging/generate.mjs";

const preflight = { version: "1.0.0", expected: "1.0.0", dirty: "", platform: "darwin", arch: "arm64" };
test("mac dry-run preflight refuses dirty trees, version mismatch, wrong host and identity", () => {
  for (const [patch, message] of [[{ dirty: "?? new.txt" }, "clean"], [{ expected: "2.0.0" }, "mismatch"],
    [{ platform: "linux" }, "Mac"], [{ arch: "ia32" }, "Mac"], [{ identity: "Developer ID Application: Other (OTHERTEAM)" }, "AJ9VWBRNZN"]]) {
    expect(() => macReleasePlan({ ...preflight, ...patch })).toThrow(message);
  }
  for (const version of [undefined, "v1.0.0", "1.0", "1.0.0-beta.1", "01.0.0", "1.0.0;whoami"]) expect(() => releaseVersion(version)).toThrow();
  const plan = macReleasePlan(preflight);
  expect(plan.keychainProfile).toBe("simplemd-notary");
  expect(plan.steps.join("\n")).toContain("Staple app");
  expect(plan.steps.join("\n")).toContain("latest-mac.yml");
  expect(plan.upload).toContain("gh release upload v1.0.0 --repo JonathanRReed/Simple-md");
});
test("electron-builder accepts the release feed, resources and artifact names", async () => {
  const { getConfig, validateConfiguration } = await import("app-builder-lib/out/util/config/config.js");
  const { DebugLogger } = await import("builder-util");
  const plan = nativePlan("aarch64-apple-darwin", "darwin", "arm64");
  const config = await getConfig(appDir, null, { ...releaseConfig(plan, "release/test"),
    forceCodeSigning: true, mac: { identity: "Owner (AJ9VWBRNZN)", notarize: false }, dmg: { sign: true } });
  await validateConfiguration(config, new DebugLogger(false));
  expect(config.publish).toEqual([feed]);
  expect(config.mac.target).toEqual(["dmg", "zip"]);
  expect(config.extraResources).toContainEqual({ from: "../LICENSE", to: "LICENSE" });
  expect(config.extraResources).toContainEqual({ from: plan.cliBinary, to: "native/simplemd" });
  expect(config.artifactName).toBe("SimpleMD-${version}-${os}-${arch}.${ext}");
}, 30_000);
test("release workflow publishes Windows assets and confines the signing credentials to SignPath", () => {
  const workflow = YAML.parse(readFileSync(path.join(appDir, "../.github/workflows/release.yml"), "utf8"));
  expect(workflow.on.push.tags).toEqual(["v*"]);
  expect(workflow.on).toHaveProperty("workflow_dispatch");
  expect(workflow.jobs.draft.if).toContain("github.event_name == 'push'");
  const steps = workflow.jobs.build.steps;
  expect(workflow.jobs.build.needs).toBe("qualify");
  expect(workflow.jobs.build["runs-on"]).toBe("windows-2025");
  expect(workflow.jobs.build.strategy).toBeUndefined();
  const qualify = workflow.jobs.qualify.steps[0];
  expect(qualify.env.CANDIDATE_SHA).toBe("${{ github.sha }}");
  expect(qualify.run).toContain("actions/workflows/desktop.yml/runs?head_sha=$CANDIDATE_SHA&status=success&event=push");
  expect(qualify.run).toContain('if [ "$count" -eq 0 ]');
  expect(qualify.run).toContain("exit 1");
  expect(workflow.on.workflow_dispatch.inputs.allow_unsigned_windows.default).toBe(false);
  const validate = steps.find(step => step.name === "Validate Windows signing configuration");
  for (const name of ["SIGNPATH_PROJECT_SLUG", "SIGNPATH_SIGNING_POLICY_SLUG", "SIGNPATH_ARTIFACT_CONFIGURATION_SLUG", "SIMPLEMD_WINDOWS_PUBLISHER"]) expect(validate.run).toContain(name);
  expect(validate.run).toContain("throw");
  expect(steps.find(step => step.name === "Sign Windows installer").if).toContain("env.ALLOW_UNSIGNED_WINDOWS_RELEASE != 'true'");
  expect(steps.find(step => step.name === "Report unsigned fallback").if).toContain("env.ALLOW_UNSIGNED_WINDOWS_RELEASE == 'true'");
  const verify = steps.find(step => step.name === "Verify signed Windows installer");
  expect(verify.if).toBe(steps.find(step => step.name === "Sign Windows installer").if);
  expect(verify.run).toContain("Get-AuthenticodeSignature");
  expect(verify.run).toContain('$env:SIMPLEMD_WINDOWS_SIGNER_SUBJECT = $signature.SignerCertificate.Subject');
  expect(verify.run).toContain("bun app/build/verify-windows-signer.mjs");
  expect(verify.run).toContain("if ($LASTEXITCODE -ne 0)");
  expect(verify.run).toContain("$signature.Status -ne 'Valid'");
  expect(verify.run).toContain("$signed.Count -ne 1");
  const sign = steps.find(step => step.name === "Sign Windows installer");
  expect(sign.with["output-artifact-directory"]).toBe("signed-installer");
  expect(sign.with["api-token"]).toBe("${{ secrets.SIGNPATH_API_TOKEN }}");
  expect(sign.with["organization-id"]).toBe("${{ secrets.SIGNPATH_ORGANIZATION_ID }}");
  expect(steps.indexOf(verify)).toBeGreaterThan(steps.findIndex(step => step.name === "Sign Windows installer"));
  expect(steps.findIndex(step => step.name === "Hash final bytes and refresh update metadata")).toBeGreaterThan(steps.indexOf(verify));
  const definition = JSON.stringify(workflow);
  expect(definition.match(/SIGNPATH_API_TOKEN/g)).toHaveLength(1);
  expect(definition.match(/SIGNPATH_ORGANIZATION_ID/g)).toHaveLength(1);
  expect(definition).not.toMatch(/APPLE_|CSC_LINK|notarytool|latest-linux|AppImage|\.deb\b/);
  expect(steps.find(step => step.with?.name === "release-Windows-x64").with.path.trim().split("\n")).toEqual([
    "app/release/*.exe", "app/release/latest.yml", "app/release/SHA256SUMS",
  ]);
  for (const job of Object.values(workflow.jobs)) {
    for (const step of job.steps.filter(step => step.uses)) expect(step.uses).toMatch(/@[a-f0-9]{40}$/);
  }
});
test("Windows installer publisher uses the updater's DN and common name comparisons", () => {
  const subject = 'CN=SimpleMD, O="Example, Inc.", C=US';
  expect(() => verifyWindowsSigner(subject, 'O="Example, Inc.", C=US, CN=SimpleMD')).not.toThrow();
  expect(() => verifyWindowsSigner(subject, 'O="Example, Inc.", CN=SimpleMD')).not.toThrow();
  expect(() => verifyWindowsSigner(subject, "SimpleMD")).not.toThrow();
  for (const publisher of ["simplemd", "CN=SimpleMD, O=Other", "OU=Example", ""]) {
    expect(() => verifyWindowsSigner(subject, publisher)).toThrow("publisher");
  }
  expect(() => verifyWindowsSigner(undefined, "SimpleMD")).toThrow("subject");
});
test("release inventory requires the exact artifacts and update references for each build", async () => {
  expect(() => releaseInventory("linux", "1.0.0", "x64")).toThrow("Unsupported release platform");
  for (const [platform, arch, artifacts, manifest, updates] of [
    ["darwin", "arm64", ["SimpleMD-1.0.0-mac-arm64.dmg", "SimpleMD-1.0.0-mac-arm64.zip", "SimpleMD-1.0.0-mac-arm64.zip.blockmap"],
      "latest-mac.yml", ["SimpleMD-1.0.0-mac-arm64.zip"]],
    ["win32", "x64", ["SimpleMD-1.0.0-win-x64.exe"], "latest.yml", ["SimpleMD-1.0.0-win-x64.exe"]],
  ]) {
    const dir = mkdtempSync(path.join(os.tmpdir(), "smd-release-"));
    try {
      const version = "1.0.0";
      const inventory = releaseInventory(platform, version, arch);
      const manifestPath = path.join(dir, manifest);
      const metadata = { version, path: updates[0], sha512: "old", files: updates.map(url => ({ url, sha512: "old", size: 1 })) };
      writeFileSync(path.join(dir, "SHA256SUMS"), "orphaned checksum");
      expect(() => validateReleaseInventory(dir, inventory)).toThrow("Missing");
      for (const name of artifacts) writeFileSync(path.join(dir, name), "signed artifact");
      expect(() => validateReleaseInventory(dir, inventory)).toThrow(manifest);
      for (const patch of [
        { version: "2.0.0" },
        { path: "../" + updates[0] },
        { files: [{ url: `https://example.com/${updates[0]}` }] },
        { files: [{ url: updates[0] }, { url: updates[0] }] },
        { files: [] },
      ]) {
        writeFileSync(manifestPath, YAML.stringify({ ...metadata, ...patch }));
        expect(() => validateReleaseInventory(dir, inventory)).toThrow("Invalid");
      }
      writeFileSync(manifestPath, YAML.stringify(metadata));
      for (const name of [artifacts[0].replace(/-(?:x64|arm64)\./, "-unsupported."), "latest-linux.yml", "SimpleMD.AppImage", "SimpleMD.deb"]) {
        const foreign = path.join(dir, name);
        writeFileSync(foreign, "unexpected artifact");
        expect(() => validateReleaseInventory(dir, inventory)).toThrow("Unexpected");
        rmSync(foreign);
      }
      await refreshUpdateMetadata(dir, inventory);
      await writeChecksums(dir, inventory);
      const checked = YAML.parse(readFileSync(manifestPath, "utf8"));
      expect(checked.sha512).toBe(await digest(path.join(dir, updates[0]), "sha512"));
      expect(checked.files[0]).toEqual({ url: updates[0], sha512: checked.sha512, size: 15 });
      const checksums = readFileSync(path.join(dir, inventory.checksums), "utf8");
      expect(checksums).toContain(`${await digest(manifestPath, "sha256")}  ${manifest}`);
    } finally { rmSync(dir, { recursive: true, force: true }); }
  }
});

test("only signed Windows releases require and package an owner-supplied publisher", () => {
  const publisher = "CN=Example Test Fixture, O=Example Test Fixture";
  expect(() => windowsReleaseConfig({})).toThrow("SIMPLEMD_WINDOWS_PUBLISHER");
  expect(() => windowsReleaseConfig({ SIMPLEMD_WINDOWS_PUBLISHER: "  " })).toThrow("SIMPLEMD_WINDOWS_PUBLISHER");
  const signed = windowsReleaseConfig({ SIMPLEMD_WINDOWS_PUBLISHER: publisher });
  expect(signed.win.signtoolOptions.publisherName).toEqual([publisher]);
  expect(signed.win.signExecutable).toBe(false);
  const unsigned = windowsReleaseConfig({ ALLOW_UNSIGNED_WINDOWS_RELEASE: "true", SIMPLEMD_WINDOWS_PUBLISHER: publisher });
  expect(unsigned.win.signtoolOptions).toBeUndefined();
  expect(unsigned.nsis.differentialPackage).toBe(false);
  expect(() => verifyWindowsPublisher({ publisherName: [publisher] }, signed)).not.toThrow();
  expect(() => verifyWindowsPublisher({ publisherName: ["Wrong"] }, signed)).toThrow("publisher");
  expect(() => verifyWindowsPublisher({}, signed)).toThrow("publisher");
  expect(() => verifyWindowsPublisher({}, unsigned)).not.toThrow();
});
const fakeRelease = () => ({ tag_name: "v1.2.3", draft: false, prerelease: false,
  assets: ["win-x64.exe", "mac-arm64.dmg"].map(suffix => ({
    name: `SimpleMD-1.2.3-${suffix}`, digest: `sha256:${"ab".repeat(32)}`,
    browser_download_url: `https://github.com/JonathanRReed/Simple-md/releases/download/v1.2.3/SimpleMD-1.2.3-${suffix}`,
  })) });
test("generates winget and Homebrew from a fake release without publishing", () => {
  const files = generateManifests(fakeRelease());
  expect(Object.keys(files)).toHaveLength(4);
  const installer = YAML.parse(files["winget/SimpleMD.installer.yaml"]);
  expect(installer.PackageVersion).toBe("1.2.3");
  expect(installer.Installers[0].InstallerSha256).toBe("ab".repeat(32));
  expect(files["homebrew/simplemd.rb"]).toContain('binary "#{appdir}/SimpleMD.app/Contents/Resources/native/simplemd"');
  expect(files["homebrew/simplemd.rb"]).toContain("depends_on arch: :arm64");
  expect(Object.values(files).join("\n")).not.toContain("{{");
  for (const patch of [{ draft: true }, { prerelease: true }, { assets: [] }, { tag_name: "v1.2.3\nmalicious" }]) expect(() => generateManifests({ ...fakeRelease(), ...patch })).toThrow();
  const release = fakeRelease(); release.assets[0].browser_download_url = "https://example.com/app.exe";
  expect(() => generateManifests(release)).toThrow("trusted");
  release.assets[0].browser_download_url = fakeRelease().assets[0].browser_download_url;
  release.assets[0].digest = "sha256:nope";
  expect(() => generateManifests(release)).toThrow("SHA-256");
});

test("the notary keychain profile can be overridden", () => {
  const base = { version: "1.0.0", expected: "1.0.0", dirty: "", platform: "darwin", arch: "arm64" };
  expect(macReleasePlan(base).keychainProfile).toBe("simplemd-notary");
  expect(macReleasePlan({ ...base, keychainProfile: "jrbar-notary" }).keychainProfile).toBe("jrbar-notary");
});
