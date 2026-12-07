import { withLinuxCliHooks } from "./linux-cli.mjs";
import afterPack, { packagedApp, quickLookIdentity } from "./quicklook.mjs";
import { verifyQuickLook } from "./quicklook-verify.mjs";
import { appDir, buildNative, currentNativePlan, run } from "./native.mjs";
import { nativeResources } from "./native-resources.mjs";
import { electronFuses } from "./electron-fuses.mjs";
import { readFileSync } from "node:fs";
import path from "node:path";

export function unsignedConfig(plan) {
  return {
    forceCodeSigning: false,
    publish: null,
    extraResources: nativeResources(plan),
    electronFuses: electronFuses(plan.platform),
    mac: { identity: "-", notarize: false },
    dmg: { sign: false },
    win: { signExecutable: false },
  };
}

export function packagingConfig(plan, identity) {
  const config = unsignedConfig(plan);
  if (identity === null) {
    if (plan.platform !== "darwin") throw new Error("--no-sign is for macOS directory packaging.");
    config.mac.identity = null;
    // The macOS packager can still emit afterSign when identity is null.
    config.afterSign = null;
    config.npmRebuild = false;
    config.electronDist = path.join(appDir, "node_modules/electron/dist");
  } else if (identity) {
    if (!identity.startsWith("Developer ID Application: ")) throw new Error("Supply a Developer ID Application identity.");
    config.mac.identity = identity.slice("Developer ID Application: ".length);
    config.forceCodeSigning = true;
  }
  return config;
}

export function localEnvironment(env, identity = "-") {
  return {
    ...Object.fromEntries(Object.entries(env).filter(([key]) => !/^(?:CSC_|WIN_CSC_|APPLE_|AZURE_|GH_TOKEN$|GITHUB_TOKEN$)/i.test(key))),
    CSC_IDENTITY_AUTO_DISCOVERY: "false",
    // PR builds still need complete ad-hoc signatures. Credentials are stripped
    // above, and certificate signing keeps electron-builder's PR restriction.
    ...(identity === "-" ? { CSC_FOR_PULL_REQUEST: "true" } : {}),
  };
}

export function packageMode(args) {
  const allowed = new Set(["--dir", "--dist", "--dry-run", "--no-sign"]);
  if (args.some((arg) => !allowed.has(arg)) || (args.includes("--dist") && (args.includes("--dir") || args.includes("--no-sign")))) {
    throw new Error("Usage: bun build/local-pack.mjs [--dir | --dist] [--dry-run] [--no-sign]. Only the current platform and architecture are supported.");
  }
  return args.includes("--dist") ? "dist" : "dir";
}

// Verify after build() returns, including when electron-builder skips afterSign.
export async function buildAndVerify(build, options, finalApp, verify = verifyQuickLook) {
  await build(options);
  const app = finalApp();
  if (!app) throw new Error("Missing final macOS app path");
  verify(app);
}

if (import.meta.main) {
  const args = process.argv.slice(2);
  const mode = packageMode(args);
  const plan = currentNativePlan();
  const identity = args.includes("--no-sign") ? null : quickLookIdentity();
  const config = packagingConfig(plan, identity === "-" ? undefined : identity);
  if (args.includes("--dry-run")) {
    const pkg = JSON.parse(readFileSync(path.join(appDir, "package.json"), "utf8"));
    console.log(JSON.stringify({ productName: pkg.build.productName, platform: process.platform, arch: process.arch, mode, native: plan, config, publish: "never" }, null, 2));
  } else {
    const clean = localEnvironment(process.env, identity ?? "-");
    for (const key of Object.keys(process.env)) if (!(key in clean)) delete process.env[key];
    Object.assign(process.env, clean);
    run(process.execPath, ["run", "build"]);
    buildNative(plan);
    const { build, createTargets, Platform } = await import("electron-builder");
    let finalApp;
    if (process.platform === "darwin") config.afterPack = async context => {
      await afterPack(context, identity);
      finalApp = packagedApp(context);
    };
    const options = {
      projectDir: appDir,
      targets: createTargets([Platform.current()], mode === "dir" ? "dir" : null, process.arch),
      config,
      publish: "never",
    };
    if (process.platform === "darwin" && identity !== null) await buildAndVerify(build, options, () => finalApp);
    else if (process.platform === "linux") await withLinuxCliHooks(config, combined => build({ ...options, config: combined }));
    else await build(options);
  }
}
