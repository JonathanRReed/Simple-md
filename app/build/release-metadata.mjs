import { createHash } from "node:crypto";
import { createReadStream, readFileSync, readdirSync, writeFileSync, lstatSync } from "node:fs";
import path from "node:path";
import YAML from "yaml";
import { releaseVersion } from "./release-config.mjs";
import { appDir } from "./native.mjs";

export async function digest(file, algorithm) {
  const hash = createHash(algorithm);
  for await (const chunk of createReadStream(file)) hash.update(chunk);
  return hash.digest(algorithm === "sha512" ? "base64" : "hex");
}

export function releaseInventory(platform, version, arch) {
  releaseVersion(version);
  const osName = { darwin: "mac", win32: "win", linux: "linux" }[platform];
  if (!osName || arch !== (platform === "darwin" ? "arm64" : "x64")) throw new Error("Unsupported release platform or architecture.");
  const stem = `SimpleMD-${version}-${osName}-${arch}`;
  // electron-builder's artifact macro uses target-specific Linux architecture names.
  const artifacts = {
    darwin: [`${stem}.dmg`, `${stem}.zip`, `${stem}.zip.blockmap`],
    win32: [`${stem}.exe`],
    linux: [`SimpleMD-${version}-linux-x86_64.AppImage`, `SimpleMD-${version}-linux-amd64.deb`],
  }[platform];
  return {
    version,
    artifacts,
    manifest: { darwin: "latest-mac.yml", win32: "latest.yml", linux: "latest-linux.yml" }[platform],
    updateFiles: platform === "darwin" ? [`${stem}.zip`] : artifacts,
    checksums: platform === "darwin" ? `SHA256SUMS-mac-${arch}` : "SHA256SUMS",
  };
}

export function validateReleaseInventory(directory, inventory) {
  const expected = [...inventory.artifacts, inventory.manifest];
  for (const name of expected) {
    const info = lstatSync(path.join(directory, name), { throwIfNoEntry: false });
    if (!info?.isFile() || !info.size) throw new Error(`Missing or empty release file: ${name}`);
  }
  for (const name of readdirSync(directory)) {
    if (/\.(dmg|zip|exe|AppImage|deb|blockmap)$|^latest.*\.yml$/.test(name) && !expected.includes(name)) {
      throw new Error(`Unexpected release file: ${name}`);
    }
  }
  const metadata = YAML.parse(readFileSync(path.join(directory, inventory.manifest), "utf8"));
  if (metadata?.version !== inventory.version || !Array.isArray(metadata.files) ||
      metadata.files.length !== inventory.updateFiles.length || !inventory.updateFiles.includes(metadata.path) ||
      !inventory.updateFiles.every(file => metadata.files.some(entry => entry?.url === file))) {
    throw new Error(`Invalid version or artifact references in ${inventory.manifest}`);
  }
  return metadata;
}

// Signing or stapling changes the bytes electron-builder originally hashed.
export async function refreshUpdateMetadata(directory, inventory) {
  const metadata = validateReleaseInventory(directory, inventory);
  for (const entry of metadata.files) {
    const asset = path.join(directory, entry.url);
    entry.sha512 = await digest(asset, "sha512");
    entry.size = lstatSync(asset).size;
  }
  metadata.sha512 = metadata.files.find(entry => entry.url === metadata.path).sha512;
  writeFileSync(path.join(directory, inventory.manifest), YAML.stringify(metadata));
}

export async function writeChecksums(directory, inventory) {
  validateReleaseInventory(directory, inventory);
  const files = [...inventory.artifacts, inventory.manifest].sort();
  const lines = [];
  for (const file of files) lines.push(`${await digest(path.join(directory, file), "sha256")}  ${file}`);
  writeFileSync(path.join(directory, inventory.checksums), lines.join("\n") + "\n");
}

if (import.meta.main) {
  const version = JSON.parse(readFileSync(path.join(appDir, "package.json"), "utf8")).version;
  const inventory = releaseInventory(process.platform, version, process.arch);
  await refreshUpdateMetadata(process.argv[2], inventory);
  await writeChecksums(process.argv[2], inventory);
}
