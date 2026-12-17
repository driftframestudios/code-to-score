// The host supplies Node. Check it before the studio reads its inventory or starts a job.
// https://nodejs.org/en/blog/vulnerability/december-2026-json-parse-vulnerability
const version = process.versions.node;
const [major, minor, patch] = version.split(".").map(Number);
if (version.includes("-")) {
  throw new Error(`Node ${version} is a prerelease. Use the latest stable Node 22.x for the studio.`);
}
if (major === 26 && (minor < 15 || (minor === 15 && patch < 1))) {
  throw new Error(
    `Node ${version} is affected by CVE-2026-143945. Use the latest Node 22.x or update Node 26 to 26.15.1 or later.`,
  );
}
