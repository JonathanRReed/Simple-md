import { nativeResources } from "./native-resources.mjs";
import { electronFuses } from "./electron-fuses.mjs";

export const feed = { provider: "github", owner: "JonathanRReed", repo: "Simple-md" };
export const repository = `${feed.owner}/${feed.repo}`;
export const releaseVersion = value => {
  if (typeof value !== "string" || !/^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(value)) throw new Error("Use a stable version such as 1.0.0.");
  return value;
};
export function releaseConfig(plan, output) {
  return {
    directories: { output },
    artifactName: "SimpleMD-${version}-${os}-${arch}.${ext}",
    publish: [feed],
    extraResources: nativeResources(plan),
    electronFuses: electronFuses(plan.platform),
  };
}

export function windowsReleaseConfig(env) {
  const unsigned = env.ALLOW_UNSIGNED_WINDOWS_RELEASE ?? "false";
  if (unsigned !== "true" && unsigned !== "false") throw new Error("ALLOW_UNSIGNED_WINDOWS_RELEASE must be true or false.");
  const win = { signExecutable: false };
  if (unsigned === "false") {
    const publisher = env.SIMPLEMD_WINDOWS_PUBLISHER?.trim();
    if (!publisher || /[\x00-\x1f\x7f]/.test(publisher)) {
      throw new Error("Set SIMPLEMD_WINDOWS_PUBLISHER to the expected signing certificate publisher.");
    }
    win.signtoolOptions = { publisherName: [publisher] };
  }
  return { win, nsis: { differentialPackage: false } };
}

export function verifyWindowsPublisher(metadata, config) {
  const expected = config.win.signtoolOptions?.publisherName;
  const actual = metadata?.publisherName;
  if (!metadata || (expected ? !Array.isArray(actual) || actual.length !== 1 || actual[0] !== expected[0] : actual != null)) {
    throw new Error("Packaged updater publisher differs from the Windows release configuration.");
  }
}
