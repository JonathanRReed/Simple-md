import { readFileSync } from "node:fs";
import { appDir, buildNative, currentNativePlan, run } from "./native.mjs";
import { localEnvironment } from "./local-pack.mjs";
import { releaseConfig, releaseVersion, windowsReleaseConfig, verifyWindowsPublisher } from "./release-config.mjs";
import { withLinuxCliHooks } from "./linux-cli.mjs";
import path from "node:path";
import YAML from "yaml";
import { releaseInventory, validateReleaseInventory } from "./release-metadata.mjs";

const version = releaseVersion(JSON.parse(readFileSync(path.join(appDir, "package.json"))).version);
if (process.env.GITHUB_REF_TYPE === "tag" && process.env.GITHUB_REF_NAME !== `v${version}`) throw new Error("Tag does not match package version.");
if (!["win32", "linux"].includes(process.platform) || process.arch !== "x64") throw new Error("CI release supports Windows and Linux x64.");
const windows = process.platform === "win32" ? windowsReleaseConfig(process.env) : undefined;
const clean = localEnvironment(process.env);
for (const key of Object.keys(process.env)) if (!(key in clean)) delete process.env[key];
Object.assign(process.env, clean);
run(process.execPath, ["run", "build"]);
const plan = currentNativePlan();
buildNative(plan);
const config = { ...releaseConfig(plan, "release"), forceCodeSigning: false, ...windows };
const { build, createTargets, Platform } = await import("electron-builder");
const options = { projectDir: appDir, targets: createTargets([Platform.current()], null, "x64"), config, publish: "never" };
if (process.platform === "linux") await withLinuxCliHooks(config, combined => build({ ...options, config: combined }));
else {
  let appOutDir;
  config.afterPack = context => { appOutDir = context.appOutDir; };
  await build(options);
  const updater = YAML.parse(readFileSync(path.join(appOutDir, "resources", "app-update.yml"), "utf8"));
  verifyWindowsPublisher(updater, windows);
}
validateReleaseInventory(path.join(appDir, "release"), releaseInventory(process.platform, version, process.arch));
