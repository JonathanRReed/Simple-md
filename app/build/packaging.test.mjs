import { describe, expect, test } from "bun:test";
import { mkdtempSync, readFileSync, rmSync, writeFileSync, chmodSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { appDir, nativePlan, currentNativePlan } from "./native.mjs";
import { localEnvironment, packageMode, unsignedConfig, packagingConfig } from "./local-pack.mjs";
import { releaseConfig } from "./release-config.mjs";
import { verifyExtensionDeclaration, verifyExtensionVersion } from "./quicklook-verify.mjs";
import { desktopEntry } from "../integrations/linux/desktop-entry.mjs";

describe("host-only packaging", () => {
  for (const [platform, arch, host] of [
    ["darwin", "arm64", "aarch64-apple-darwin"],
    ["darwin", "x64", "x86_64-apple-darwin"],
    ["win32", "x64", "x86_64-pc-windows-msvc"],
    ["win32", "arm64", "aarch64-pc-windows-msvc"],
    ["linux", "x64", "x86_64-unknown-linux-gnu"],
    ["linux", "arm64", "aarch64-unknown-linux-gnu"],
  ]) {
    test(`${platform}/${arch} packages the exact helper`, () => {
      const plan = nativePlan(host, platform, arch);
      expect(plan.args).toContain("--locked");
      expect(plan.args).not.toContain("--features");
      expect(plan.cliBinary).not.toContain("cli-tests");
      expect(plan.args[plan.args.indexOf("--target") + 1]).toBe(host);
      expect(plan.args[plan.args.indexOf("--target-dir") + 1]).toBe(path.join(appDir, "native", "target"));
      expect(plan.binary).toContain(path.join(host, "release", plan.executable));
      expect(plan.executable.endsWith(".exe")).toBe(platform === "win32");
      expect(plan.executable).toBe(platform === "win32" ? "simplemd-helper.exe" : "simplemd-helper");
      expect(unsignedConfig(plan).extraResources[1]).toEqual({ from: plan.cliBinary, to: `native/${plan.cliExecutable}` });
      expect(plan.cliExecutable).toBe(platform === "win32" ? "simplemd.exe" : "simplemd");
      expect(unsignedConfig(plan).extraResources[0]).toEqual({ from: plan.binary, to: `native/${plan.executable}` });
    });
  }
  test("local and release packages use the required Electron fuses", () => {
    for (const [platform, arch, host] of [
      ["darwin", "arm64", "aarch64-apple-darwin"],
      ["win32", "x64", "x86_64-pc-windows-msvc"],
      ["linux", "x64", "x86_64-unknown-linux-gnu"],
    ]) {
      const plan = nativePlan(host, platform, arch);
      const expected = {
        runAsNode: false,
        enableNodeOptionsEnvironmentVariable: false,
        enableNodeCliInspectArguments: false,
        enableEmbeddedAsarIntegrityValidation: platform !== "linux",
        onlyLoadAppFromAsar: true,
      };
      expect(unsignedConfig(plan).electronFuses).toEqual(expected);
      expect(releaseConfig(plan, "release").electronFuses).toEqual(expected);
    }
  });
  test("rejects mismatched toolchains and unsupported architectures", () => {
    expect(() => nativePlan("x86_64-apple-darwin", "darwin", "arm64")).toThrow("does not match");
    expect(() => nativePlan("i686-pc-windows-msvc", "win32", "ia32")).toThrow("does not match");
  });
  test("requires explicit signing identity and rejects publishing or foreign CLI targets", () => {
    const config = unsignedConfig(nativePlan("aarch64-apple-darwin", "darwin", "arm64"));
    expect(config.mac).toEqual({ identity: "-", notarize: false });
    expect(config.dmg.sign).toBe(false);
    expect(config.win.signExecutable).toBe(false);
    expect(config.forceCodeSigning).toBe(false);
    expect(config.publish).toBeNull();
    expect(packageMode([])).toBe("dir");
    expect(packageMode(["--dist", "--dry-run"])).toBe("dist");
    for (const flag of ["--publish=always", "--mac", "--x64", "--config.mac.identity=Developer ID"]) {
      expect(() => packageMode([flag])).toThrow("Usage");
    }
    expect(() => packageMode(["--dir", "--dist"])).toThrow("Usage");
    expect(localEnvironment({ PATH: "/bin", CSC_NAME: "private", CSC_LINK: "private", APPLE_ID: "private", WIN_CSC_LINK: "private", GH_TOKEN: "private", GITHUB_TOKEN: "private", AZURE_CLIENT_SECRET: "private", CSC_IDENTITY_AUTO_DISCOVERY: "true", csc_link: "private" }))
      .toEqual({ PATH: "/bin", CSC_IDENTITY_AUTO_DISCOVERY: "false", CSC_FOR_PULL_REQUEST: "true" });
    expect(localEnvironment({ CSC_FOR_PULL_REQUEST: "true" }, "Developer ID Application: Test").CSC_FOR_PULL_REQUEST).toBeUndefined();
  });
  test("keeps the bootstrap, worker chunks, and MIT license in package inputs", () => {
    const pkg = JSON.parse(readFileSync(path.join(appDir, "package.json"), "utf8"));
    expect(pkg.main).toBe("dist/main.mjs");
    expect(pkg.build.files).toContain("dist/**/*");
    expect(pkg.license).toBe("MIT");
    expect(pkg.build.extraResources).toContainEqual({ from: "../LICENSE", to: "LICENSE" });
    expect(pkg.build.linux.syncDesktopName).toBe(true);
    expect(pkg.build.linux.fileAssociations).toEqual(pkg.build.win.fileAssociations);
    expect(pkg.name).toBe("simplemd");
    expect(pkg.productName).toBe("SimpleMD");
    expect(pkg.build.productName).toBe("SimpleMD");
    expect(pkg.build.appId).toBe("com.jonathanreed.simplemd");
    expect(pkg.build.nsis.shortcutName).toBe("SimpleMD");
    expect(pkg.build.linux.executableName).toBe("simplemd-app");
    expect(pkg.desktopName).toBe("simplemd.desktop");
  });
  test("keeps JIT support without Apple Events permission", () => {
    const pkg = JSON.parse(readFileSync(path.join(appDir, "package.json"), "utf8"));
    const main = readFileSync(path.join(appDir, pkg.build.mac.entitlements), "utf8");
    const helpers = readFileSync(path.join(appDir, pkg.build.mac.entitlementsInherit), "utf8");
    expect(main).toContain("com.apple.security.cs.allow-jit");
    expect(main).not.toContain("com.apple.security.automation.apple-events");
    expect(pkg.build.mac.extendInfo.NSAppleEventsUsageDescription).toBeUndefined();
    expect(helpers).toContain("com.apple.security.cs.allow-jit");
    expect(helpers).not.toContain("com.apple.security.automation.apple-events");
    expect(main + helpers).not.toContain("com.apple.security.cs.allow-unsigned-executable-memory");
  });
  test("installed electron-builder accepts the merged unsigned configuration", async () => {
    const { getConfig, validateConfiguration } = await import("app-builder-lib/out/util/config/config.js");
    const { DebugLogger } = await import("builder-util");
    const { createTargets, Platform, Arch } = await import("electron-builder");
    const plan = nativePlan("aarch64-apple-darwin", "darwin", "arm64");
    const config = await getConfig(appDir, null, unsignedConfig(plan));
    await validateConfiguration(config, new DebugLogger(false));
    expect(config.extraResources).toEqual([
      { from: "../LICENSE", to: "LICENSE" },
      { from: "../THIRD_PARTY_NOTICES", to: "THIRD_PARTY_NOTICES" },
      ...unsignedConfig(plan).extraResources,
    ]);
    expect(config.mac.identity).toBe("-");
    expect(config.mac.notarize).toBe(false);
    expect(config.dmg.sign).toBe(false);
    expect(config.win.signExecutable).toBe(false);
    expect(config.publish).toBeNull();
    const noSign = await getConfig(appDir, null, packagingConfig(plan, null));
    await validateConfiguration(noSign, new DebugLogger(false));
    expect(noSign.mac.identity).toBeNull();
    expect(noSign.afterSign).toBeNull();
    expect(createTargets([Platform.MAC], "dir", "arm64").get(Platform.MAC).get(Arch.arm64)).toEqual(["dir"]);
    expect(createTargets([Platform.WINDOWS], null, "x64").get(Platform.WINDOWS).has(Arch.x64)).toBe(true);
    expect(createTargets([Platform.LINUX], null, "x64").get(Platform.LINUX).has(Arch.x64)).toBe(true);
  }, 30_000);
});

test.skipIf(process.platform !== "darwin")("PR packaging permits only credential-free ad-hoc signing", async () => {
  const { isSignAllowed } = await import("app-builder-lib/out/codeSign/macCodeSign.js");
  const saved = { ...process.env };
  try {
    delete process.env.CSC_FOR_PULL_REQUEST;
    process.env.GITHUB_BASE_REF = "main";
    expect(isSignAllowed(false)).toBe(false);
    Object.assign(process.env, localEnvironment(process.env));
    expect(isSignAllowed(false)).toBe(true);
    const clean = localEnvironment(process.env, "Developer ID Application: Test");
    delete process.env.CSC_FOR_PULL_REQUEST;
    Object.assign(process.env, clean);
    expect(isSignAllowed(false)).toBe(false);
  } finally {
    for (const key of Object.keys(process.env)) if (!(key in saved)) delete process.env[key];
    Object.assign(process.env, saved);
  }
});

describe("Linux launch integration", () => {
  test("portable registration escapes the executable and accepts files and SimpleMD links", () => {
    const entry = desktopEntry('/home/test/My "notes" $cash` %app\\.AppImage');
    expect(entry).toContain('Exec="/home/test/My \\\\"notes\\\\" \\\\$cash\\\\` %%app\\\\\\\\.AppImage" %U\n');
    expect(entry).toContain("MimeType=text/markdown;text/x-markdown;x-scheme-handler/simplemd;\n");
    expect(entry).toContain("Name=SimpleMD\n");
    expect(entry).toContain("StartupWMClass=simplemd\n");
    for (const invalid of [undefined, "relative.AppImage", "/tmp/app\nExec=bad", "/tmp/a\r", "/tmp/a\t", "/tmp/a\0", "/tmp/a\x7f"]) {
      expect(() => desktopEntry(invalid)).toThrow("absolute Linux");
    }
  });
  test("electron-builder's DEB and AppImage entries accept files and URLs", async () => {
    const require = createRequire(import.meta.url);
    const { LinuxTargetHelper } = require("app-builder-lib/out/targets/LinuxTargetHelper.js");
    const { default: AppImageTarget } = require("app-builder-lib/out/targets/appimage/AppImageTarget.js");
    const pkg = require("../package.json");
    const packager = {
      appInfo: { productName: pkg.productName, sanitizedProductName: pkg.productName, description: pkg.description, buildVersion: pkg.version },
      config: pkg.build,
      platformSpecificBuildOptions: structuredClone(pkg.build.linux),
      executableName: pkg.build.linux.executableName,
      fileAssociations: pkg.build.linux.fileAssociations,
      info: { metadata: pkg },
    };
    const helper = Object.assign(Object.create(LinuxTargetHelper.prototype), { packager });
    const appImage = new AppImageTarget(null, packager, helper, "/unused");
    const deb = await helper.computeDesktopEntry(packager.platformSpecificBuildOptions);
    const portable = await appImage.desktopEntry.value;
    expect(deb).toContain("Exec=/opt/SimpleMD/simplemd-app %U\n");
    expect(portable).toContain("Exec=AppRun %U\n");
    for (const entry of [deb, portable]) expect(entry).toMatch(/^MimeType=.*x-scheme-handler\/simplemd;/m);
  });
  test.skipIf(process.platform === "win32")("portable wrapper preserves file arguments and clears Electron's Node mode", () => {
    const dir = mkdtempSync(path.join(os.tmpdir(), "smd-launcher-"));
    try {
      const fake = path.join(dir, "fake app");
      writeFileSync(fake, '#!/bin/sh\nprintf "%s\\n" "${ELECTRON_RUN_AS_NODE-unset}" "$@"\n');
      chmodSync(fake, 0o755);
      const files = ["note with spaces.md", "note#1.md", "quote'$.md"];
      const result = spawnSync("sh", [path.join(appDir, "integrations/linux/simple-md-open"), ...files], { encoding: "utf8", env: { ...process.env, SIMPLE_MD_EXECUTABLE: fake, ELECTRON_RUN_AS_NODE: "1" } });
      expect(result.status).toBe(0);
      expect(result.stdout.trimEnd().split("\n")).toEqual(["unset", ...files]);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });
});

test("the package file filter excludes the browser render bundle from app.asar", async () => {
  const fs = await import("node:fs/promises");
  const { FileMatcher } = await import("app-builder-lib/out/fileMatcher.js");
  const { createPackageFromFiles, listPackage } = await import("@electron/asar");
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), "smd-package-filter-"));
  try {
    const source = path.join(dir, "app");
    await fs.mkdir(path.join(source, "dist"), { recursive: true });
    const names = ["dist/main.mjs", "dist/render-worker.mjs", "dist/render-core.js", "package.json"];
    for (const name of names) await fs.writeFile(path.join(source, name), "fixture");
    const pkg = JSON.parse(readFileSync(path.join(appDir, "package.json"), "utf8"));
    const filter = new FileMatcher(source, path.join(dir, "stage"), value => value, pkg.build.files).createFilter();
    const files = [];
    for (const name of names) {
      const file = path.join(source, name);
      if (filter(file, await fs.stat(file))) files.push(file);
    }
    const archive = path.join(dir, "app.asar");
    await createPackageFromFiles(source, archive, files);
    const packed = listPackage(archive).map(name => name.split(path.sep).join("/"));
    expect(packed).toContain("/dist/render-worker.mjs");
    expect(packed).not.toContain("/dist/render-core.js");
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});

describe("Quick Look packaging", () => {
  test("uses explicit Developer ID or ad-hoc signing without notarization", () => {
    const plan = nativePlan("aarch64-apple-darwin", "darwin", "arm64");
    expect(packagingConfig(plan).mac.identity).toBe("-");
    const signed = packagingConfig(plan, "Developer ID Application: Jonathan Reed (AJ9VWBRNZN)");
    expect(signed.mac.identity).toBe("Jonathan Reed (AJ9VWBRNZN)");
    expect(signed.forceCodeSigning).toBe(true);
    expect(signed.mac.notarize).toBe(false);
    expect(() => packagingConfig(plan, "Apple Development: somebody")).toThrow("Developer ID");
  });
  test("builds extensions before outer signing and excludes PlugIns from Electron signing", () => {
    const pkg = JSON.parse(readFileSync(path.join(appDir, "package.json"), "utf8"));
    expect(pkg.build.afterPack).toBe("build/quicklook.mjs");
    expect(pkg.build.afterSign).toBe("build/quicklook-verify.mjs");
    expect(pkg.build.mac.signIgnore).toContain("/Contents/PlugIns/");
    expect(pkg.build.mac.minimumSystemVersion).toBe("13.0");
    const mdx = pkg.build.mac.extendInfo.UTExportedTypeDeclarations.find(type => type.UTTypeIdentifier === "com.jonathanreed.simplemd.mdx");
    expect(mdx.UTTypeTagSpecification["public.filename-extension"]).toContain("mdx");
    expect(mdx.UTTypeConformsTo).toEqual(["public.plain-text"]);
    const markdown = pkg.build.mac.extendInfo.UTImportedTypeDeclarations.find(type => type.UTTypeIdentifier === "net.daringfireball.markdown");
    expect(markdown.UTTypeConformsTo).toEqual(["public.plain-text"]);
    expect(markdown.UTTypeTagSpecification["public.filename-extension"]).toEqual(["md", "markdown", "mdown", "mkd"]);
  });
  test.skipIf(process.platform !== "darwin")("declares only Markdown and MDX, and App Sandbox only", async () => {
    const { readPlist } = await import("./quicklook-verify.mjs");
    const entitlements = readPlist(path.join(appDir, "native/quicklook/extension.entitlements"));
    expect(entitlements).toEqual({ "com.apple.security.app-sandbox": true });
    for (const kind of ["preview", "thumbnail"]) {
      const info = readPlist(path.join(appDir, `native/quicklook/${kind}/Info.plist`));
      verifyExtensionDeclaration(info, kind);
      expect(info.CFBundleIdentifier).toBe(`com.jonathanreed.simplemd.${kind}`);
      expect(info.LSMinimumSystemVersion).toBe("13.0");
      const attributes = info.NSExtension.NSExtensionAttributes;
      expect(attributes.QLSupportedContentTypes).toEqual([
        "net.daringfireball.markdown", "public.markdown", "com.jonathanreed.simplemd.mdx", "com.fluxmarkdown.mdx",
      ]);
      if (kind === "preview") expect(attributes.QLIsDataBasedPreview).toBe(true);
    }
  });
  test.skipIf(process.platform !== "darwin")("rejects thumbnail declarations that cannot reach the provider", async () => {
    const { readPlist } = await import("./quicklook-verify.mjs");
    const info = readPlist(path.join(appDir, "native/quicklook/thumbnail/Info.plist"));
    for (const [key, value, error] of [
      ["NSExtensionPointIdentifier", "com.apple.quicklook.preview", "extension point"],
      ["NSExtensionPrincipalClass", "MissingProvider", "principal class"],
    ]) {
      const changed = structuredClone(info);
      changed.NSExtension[key] = value;
      expect(() => verifyExtensionDeclaration(changed, "thumbnail")).toThrow(error);
    }
    const parentOnly = structuredClone(info);
    parentOnly.NSExtension.NSExtensionAttributes.QLSupportedContentTypes = ["public.plain-text"];
    expect(() => verifyExtensionDeclaration(parentOnly, "thumbnail")).toThrow("supported types");
    const highMinimum = structuredClone(info);
    highMinimum.NSExtension.NSExtensionAttributes.QLThumbnailMinimumDimension = 512;
    expect(() => verifyExtensionDeclaration(highMinimum, "thumbnail")).toThrow("minimum dimension");
  });
  test.skipIf(!process.env.SIMPLEMD_PACKAGED_APP)("verifies the exact packaged layout, signatures and entitlements", async () => {
    const { verifyQuickLook } = await import("./quicklook-verify.mjs");
    verifyQuickLook(process.env.SIMPLEMD_PACKAGED_APP);
  });
});

test("local build verifies its final app even when the builder skips afterSign", async () => {
  const { buildAndVerify } = await import('./local-pack.mjs');
  const events = [];
  const app = '/tmp/final/SimpleMD.app';
  await buildAndVerify(async () => { events.push('build'); }, {}, () => app,
    target => { expect(target).toBe(app); events.push('verify'); });
  expect(events).toEqual(['build', 'verify']);
  await expect(buildAndVerify(async () => {}, {}, () => app, () => { throw Error('unsigned'); })).rejects.toThrow('unsigned');
});

test("Quick Look identity comes from the explicit full identity", async () => {
  const { quickLookIdentity } = await import('./quicklook.mjs');
  expect(quickLookIdentity({})).toBe('-');
  expect(quickLookIdentity({ SIMPLEMD_SIGN_IDENTITY: 'Developer ID Application: Jonathan Reed (AJ9VWBRNZN)' }))
    .toBe('Developer ID Application: Jonathan Reed (AJ9VWBRNZN)');
  expect(() => quickLookIdentity({ SIMPLEMD_SIGN_IDENTITY: 'Jonathan Reed' })).toThrow('Developer ID');
});

test("Linux CLI hooks retain builder launcher and sandbox setup and clean their temporary scripts", async () => {
  const { withLinuxCliHooks } = await import("./linux-cli.mjs");
  let generated;
  await withLinuxCliHooks({}, async config => {
    generated = config.deb.afterInstall;
    const install = readFileSync(config.deb.afterInstall, "utf8");
    const remove = readFileSync(config.deb.afterRemove, "utf8");
    expect(install).toContain("update-alternatives --install");
    expect(install).toContain("chrome-sandbox");
    expect(install).toContain("apparmor_parser");
    expect(install).toContain("resources/native/simplemd");
    expect(remove).toContain("update-alternatives --remove");
    expect(remove).toContain("resources/native/simplemd");
  });
  const { existsSync } = await import("node:fs");
  expect(existsSync(generated)).toBe(false);
});

test("release CLI contains no test-only environment overrides", () => {
  const binary = readFileSync(currentNativePlan().cliBinary);
  for (const name of ["SMD_CLI_RUNTIME", "SMD_CLI_APP", "SMD_CLI_APP_ROOT", "SMD_CLI_STARTUP_MS"]) expect(binary.includes(Buffer.from(name))).toBe(false);
});

describe("Windows preview packaging", () => {
  test("ships the embedded renderer DLL and per-user scripts with NSIS", () => {
    const plan = nativePlan("x86_64-pc-windows-msvc", "win32", "x64");
    const resources = unsignedConfig(plan).extraResources;
    expect(resources).toContainEqual({
      from: path.join(appDir, "native/windows-preview/target", plan.host, "release/simplemd_windows_preview.dll"),
      to: "native/preview/simplemd_windows_preview.dll",
    });
    for (const name of ["install.ps1", "uninstall.ps1", "paths.ps1"]) {
      expect(resources).toContainEqual({ from: path.join(appDir, "native/windows-preview", name), to: `native/preview/${name}` });
    }
    const pkg = JSON.parse(readFileSync(path.join(appDir, "package.json"), "utf8"));
    expect(pkg.build.nsis.perMachine).toBe(false);
    expect(pkg.build.nsis.allowElevation).toBe(false);
    expect(pkg.build.nsis.runAfterFinish).toBe(false);
    expect(pkg.build.nsis.include).toBe("build/cli-installer.nsh");
    const install = readFileSync(path.join(appDir, "native/windows-preview/install.ps1"), "utf8");
    for (const ext of pkg.build.win.fileAssociations.flatMap(item => item.ext)) expect(install).toContain(`'.${ext}'`);
  });

  test("NSIS installer and uninstaller guard HKCU Environment Path reads against 1024-char truncation", () => {
    const nsis = readFileSync(path.join(appDir, "build/cli-installer.nsh"), "utf8").replaceAll("\r\n", "\n");
    const installSection = nsis.slice(nsis.indexOf("!macro customInstall\n"), nsis.indexOf("!macro customUnInstall\n"));
    const uninstallSection = nsis.slice(nsis.indexOf("!macro customUnInstall\n"));
    for (const section of [installSection, uninstallSection]) {
      expect(section).toMatch(/ClearErrors\s+ReadRegStr \$0 HKCU "Environment" "Path"\s+IfErrors /);
      expect(section).toContain("${NSIS_MAX_STRLEN}");
    }
  });
});

test("local and release resources match, including every NSIS script dependency", async () => {
  const { getConfig } = await import("app-builder-lib/out/util/config/config.js");
  for (const [host, platform, arch] of [
    ["aarch64-apple-darwin", "darwin", "arm64"],
    ["x86_64-pc-windows-msvc", "win32", "x64"],
    ["x86_64-unknown-linux-gnu", "linux", "x64"],
  ]) {
    const plan = nativePlan(host, platform, arch);
    const local = await getConfig(appDir, null, unsignedConfig(plan));
    const release = await getConfig(appDir, null, releaseConfig(plan, "release"));
    expect(release.extraResources).toEqual(local.extraResources);
    if (platform !== "win32") continue;
    const shipped = new Set(release.extraResources.map(resource => resource.to));
    const nsis = readFileSync(path.join(appDir, release.nsis.include), "utf8");
    const calls = [...nsis.matchAll(/\$INSTDIR\\resources\\([^"\r\n]+\.ps1)/g)];
    expect(calls).toHaveLength(2);
    for (const [, file] of calls) expect(shipped.has(file.replaceAll("\\", "/"))).toBe(true);
    for (const resource of release.extraResources.filter(resource => resource.to.endsWith(".ps1"))) {
      const script = readFileSync(resource.from, "utf8");
      for (const [, file] of script.matchAll(/Join-Path \$PSScriptRoot ['"]([^'"]+)['"]/g)) {
        expect(shipped.has(`native/preview/${file}`)).toBe(true);
      }
    }
  }
});

test("Quick Look versions must match both host version fields", () => {
  const host = { CFBundleShortVersionString: "2.3.4", CFBundleVersion: "2.3.4.9" };
  expect(() => verifyExtensionVersion(host, { ...host })).not.toThrow();
  for (const key of Object.keys(host)) {
    expect(() => verifyExtensionVersion(host, { ...host, [key]: "0.1.0" })).toThrow(key);
    expect(() => verifyExtensionVersion({}, host)).toThrow();
  }
});

test("electron-builder emits Default Markdown, MDX and extension-only document declarations", async () => {
  const { getConfig } = await import("app-builder-lib/out/util/config/config.js");
  await import("electron-builder");
  const { createMacApp } = await import("app-builder-lib/out/electron/electronMac.js");
  const { MacPackager } = await import("app-builder-lib/out/macPackager.js");
  const { PlatformPackager } = await import("app-builder-lib/out/platformPackager.js");
  const { parsePlistFile, savePlistFile } = await import("app-builder-lib/out/util/plist.js");
  const { mkdirSync } = await import("node:fs");
  const dir = mkdtempSync(path.join(os.tmpdir(), "smd-plist-"));
  try {
    const contents = path.join(dir, "Electron.app/Contents");
    const helper = path.join(contents, "Frameworks/Electron Helper.app/Contents");
    mkdirSync(path.join(contents, "MacOS"), { recursive: true });
    mkdirSync(path.join(helper, "MacOS"), { recursive: true });
    writeFileSync(path.join(contents, "MacOS/Electron"), "fixture");
    writeFileSync(path.join(helper, "MacOS/Electron Helper"), "fixture");
    await savePlistFile(path.join(contents, "Info.plist"), {});
    await savePlistFile(path.join(helper, "Info.plist"), {});
    const config = await getConfig(appDir, null, unsignedConfig(nativePlan("aarch64-apple-darwin", "darwin", "arm64")));
    const packager = {
      config, platformSpecificBuildOptions: config.mac,
      appInfo: { productFilename: "SimpleMD", sanitizedProductName: "SimpleMD", productName: "SimpleMD",
        macBundleIdentifier: config.appId, version: "0.1.0", buildVersion: "0.1.0" },
      info: { framework: { distMacOsAppName: "Electron.app" } },
      applyCommonInfo: MacPackager.prototype.applyCommonInfo,
      get fileAssociations() { return Object.getOwnPropertyDescriptor(PlatformPackager.prototype, "fileAssociations").get.call(this); },
      getIconPath: async () => null, getResource: async () => null,
    };
    await createMacApp(packager, dir, null, false);
    const info = await parsePlistFile(path.join(dir, "SimpleMD.app/Contents/Info.plist"));
    expect(info.CFBundleDocumentTypes).toHaveLength(2);
    expect(info.CFBundleDocumentTypes[1]).toEqual({ CFBundleTypeName: "Markdown document", CFBundleTypeRole: "Editor", LSHandlerRank: "Default", CFBundleTypeExtensions: ["mdown", "mkd"] });
    expect(info.CFBundleDocumentTypes[0]).toEqual({
      CFBundleTypeName: "Markdown document", CFBundleTypeRole: "Editor", LSHandlerRank: "Default",
      CFBundleTypeExtensions: ["md", "markdown", "mdown", "mkd", "mdx"],
      LSItemContentTypes: ["net.daringfireball.markdown", "public.markdown", "com.jonathanreed.simplemd.mdx", "com.fluxmarkdown.mdx"],
    });
    expect(info.CFBundleIdentifier).toBe("com.jonathanreed.simplemd");
    expect(info.UTExportedTypeDeclarations[0].UTTypeIdentifier).toBe("com.jonathanreed.simplemd.mdx");
    expect(info.CFBundleURLTypes[0].CFBundleURLSchemes).toEqual(["simplemd"]);
  } finally { rmSync(dir, { recursive: true, force: true }); }
}, 30_000);


test("macOS ships the arm64 default-app helper built with Command Line Tools", () => {
  const plan = nativePlan("aarch64-apple-darwin", "darwin", "arm64");
  expect(unsignedConfig(plan).extraResources).toContainEqual({ from: plan.defaultAppBinary, to: "native/simplemd-default-app" });
  const script = readFileSync(path.join(appDir, "native/default-app/build-helper.sh"), "utf8");
  expect(script).toContain("xcrun swiftc"); expect(script).toContain("arm64-apple-macos13.0"); expect(script).not.toContain("xcodebuild");
  const helper = readFileSync(path.join(appDir, "native/default-app/DefaultApp.swift"), "utf8");
  expect(helper).toContain("NSWorkspace.shared.setDefaultApplication"); expect(helper).toContain("urlForApplication(toOpen:");
  expect(helper).toContain('--query');
  expect(helper).toContain('supported.contains(type.identifier) && type.isDeclared');
  expect(helper).toContain('extensions.contains(ext) && type.isDynamic');
});

test.skipIf(process.platform !== "linux")("Linux CLI hooks preserve a foreign command and manage their own link", () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), "smd-deb-hook-"));
  const command = path.join(directory, "simplemd");
  const target = "/opt/SimpleMD/resources/native/simplemd";
  const hook = name => {
    const script = readFileSync(path.join(appDir, "build", `linux-after-${name}.sh`), "utf8")
      .replaceAll("/usr/bin/simplemd", command);
    return spawnSync("sh", ["-c", script], { encoding: "utf8" });
  };
  try {
    writeFileSync(command, "foreign");
    expect(hook("install").status).toBe(0);
    expect(hook("remove").status).toBe(0);
    expect(readFileSync(command, "utf8")).toBe("foreign");
    rmSync(command);
    expect(hook("install").status).toBe(0);
    expect(spawnSync("readlink", [command], { encoding: "utf8" }).stdout.trim()).toBe(target);
    expect(hook("install").status).toBe(0);
    expect(hook("remove").status).toBe(0);
    expect(spawnSync("readlink", [command], { encoding: "utf8" }).status).not.toBe(0);
  } finally { rmSync(directory, { recursive: true, force: true }); }
});

test("desktop CI packages Windows once and gates on packaged and deterministic checks", async () => {
  const { default: YAML } = await import("yaml");
  const workflow = YAML.parse(readFileSync(path.join(appDir, "../.github/workflows/desktop.yml"), "utf8"));
  expect(workflow.permissions).toEqual({ contents: "read" });
  expect(workflow.env.RUST_VERSION).toMatch(/^\d+\.\d+\.\d+$/);
  const desktop = workflow.jobs.desktop;
  const lanes = desktop.strategy.matrix.include;
  expect(lanes.filter(lane => lane.package).map(lane => lane.os)).toEqual(["macos-15", "ubuntu-24.04"]);
  // The lanes of a platform must add up to the whole suite: 1/n to n/n, each once.
  for (const os of ["macos-15", "ubuntu-24.04"]) {
    const shards = lanes.filter(lane => lane.os === os && lane.shards).flatMap(lane => lane.shards.split(" "));
    expect(shards.length).toBeGreaterThan(0);
    expect(shards).toEqual(shards.map((_, index) => `${index + 1}/${shards.length}`));
  }
  const testSteps = desktop.steps.filter(step => step.run?.includes('bun run test --shard="$shard" || status=1'));
  expect(testSteps.map(step => step.if)).toEqual(["matrix.shards && runner.os != 'Linux'", "matrix.shards && runner.os == 'Linux'"]);
  const windowsTests = workflow.jobs["windows-tests"];
  expect(windowsTests.strategy.matrix.shard).toEqual(["1/2", "2/2"]);
  expect(windowsTests.steps.some(step => step.run === "bun run test --shard=${{ matrix.shard }}")).toBe(true);
  const windows = workflow.jobs["windows-preview"].steps;
  const installer = windows.findIndex(step => step.run === "bun run dist");
  expect(windows.filter(step => step.run === "bun run dist")).toHaveLength(1);
  expect(windows.findIndex(step => step.run?.includes("verify-install.ps1"))).toBeGreaterThan(installer);
  expect(windows.findIndex(step => step.run?.includes("test:asar"))).toBeGreaterThan(installer);
  expect(desktop.steps.some(step => step.run?.includes("cargo clippy --locked") && step.run.includes("--all-targets -- -D warnings"))).toBe(true);
  const perf = desktop.steps.find(step => step.name === "Compile and test the performance harness");
  expect(perf["continue-on-error"]).toBeUndefined();
  expect(perf.run).toContain("bun build bench.ts");
  expect(perf.run).toContain("test/performance.test.ts");
  expect(desktop.steps.some(step => step.run === "bun run test:cli")).toBe(true);
  expect(desktop.steps.filter(step => step.run?.includes("test:asar"))).toHaveLength(2);
});

test("desktop ASAR checks pass paths relative to the root script's app cwd", async () => {
  const { default: YAML } = await import("yaml");
  const workflow = YAML.parse(readFileSync(path.join(appDir, "../.github/workflows/desktop.yml"), "utf8"));
  const root = JSON.parse(readFileSync(path.join(appDir, "../package.json"), "utf8"));
  expect(root.scripts["test:asar"]).toBe("bun run --cwd app test:asar");
  const steps = [...workflow.jobs["windows-preview"].steps, ...workflow.jobs.desktop.steps];
  // The Windows runner does not run Electron's install script, so its ASAR check installs the binary first.
  const windowsAsar = workflow.jobs["windows-preview"].steps.find(step => step.run?.includes("test:asar"));
  expect(windowsAsar.run).toContain("node app/node_modules/electron/install.js");
  expect(steps.flatMap(step => step.run?.match(/bun run test:asar (.+)$/m)?.[1] ?? [])).toEqual([
    "release/win-unpacked/resources/app.asar",
    "release/mac-arm64/SimpleMD.app/Contents/Resources/app.asar",
    "release/linux-unpacked/resources/app.asar",
  ]);
});
