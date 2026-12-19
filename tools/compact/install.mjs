import "../../hosting/runtime.cjs";
import assert from "node:assert/strict";
import { readFileSync, realpathSync } from "node:fs";
import { join, sep } from "node:path";
import { fileURLToPath } from "node:url";

const root = import.meta.dirname;
const setup = "Run npm ci --prefix tools/compact --include=dev --ignore-scripts.";

function manifest(path) {
  const file = join(root, path, "package.json");
  assert.equal(realpathSync(file), file);
  return JSON.parse(readFileSync(file, "utf8"));
}

function checkInstall() {
  const { packages } = JSON.parse(readFileSync(join(root, "package-lock.json"), "utf8"));
  const { devDependencies } = manifest("");
  assert.deepEqual(devDependencies, packages[""].devDependencies);
  for (const [name, version] of Object.entries(devDependencies)) {
    assert.equal(packages[`node_modules/${name}`].version, version);
  }
  for (const [path, { version }] of Object.entries(packages)) {
    if (!path) continue;
    const installed = manifest(path);
    assert.equal(installed.name, path.split("node_modules/").at(-1));
    assert.equal(installed.version, version);
  }
  return devDependencies;
}

// Check once per process, only when needed. Snapshot recovery uses Node alone.
let installed;
export async function tool(id, method) {
  try {
    installed ??= checkInstall();
    const name = id.split("/")[0];
    assert.ok(Object.hasOwn(installed, name));
    // A leftover manifest doesn't prove that this entry belongs to the local package.
    const entry = import.meta.resolve(id);
    const directory = join(root, "node_modules", name);
    assert.ok(realpathSync(fileURLToPath(entry)).startsWith(directory + sep));
    const api = await import(entry);
    const operation = method.split(".").reduce((value, key) => value[key], api);
    assert.equal(typeof operation, "function");
    return operation;
  } catch {
    throw new Error(setup);
  }
}
