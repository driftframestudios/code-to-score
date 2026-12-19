import "../hosting/runtime.cjs";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  chmodSync,
  cpSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  renameSync,
  rmSync,
  statSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const tool = fileURLToPath(new URL("../tools/source-view.mjs", import.meta.url));

function session(t) {
  const root = mkdtempSync(join(tmpdir(), "test source "));
  t.after(() => rmSync(root, { force: true, recursive: true }));
  function invoke(script, ...args) {
    return spawnSync(process.execPath, [script, ...args], {
      encoding: "utf8",
      cwd: root,
      env: { ...process.env, TMPDIR: root, TEMP: root, TMP: root },
    });
  }
  const run = (...args) => invoke(tool, ...args);
  function ok(...args) {
    const result = run(...args);
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim();
  }
  return { root, run, ok, invoke };
}

test("source views and builds reject incomplete, redirected and stale installs", (t) => {
  const { root, invoke } = session(t);
  const tools = join(root, "tools");
  const viewer = join(tools, "source-view.mjs");
  const build = join(tools, "compact/build.mjs");
  mkdirSync(join(root, "hosting"));
  cpSync(join(dirname(tool), "../hosting/runtime.cjs"), join(root, "hosting/runtime.cjs"));
  cpSync(tool, viewer);
  cpSync(join(dirname(tool), "compact"), join(tools, "compact"), { recursive: true });

  function ok(...args) {
    const result = invoke(...args);
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim();
  }
  function reject(...args) {
    const result = invoke(...args);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /npm ci --prefix tools\/compact --include=dev --ignore-scripts/);
    assert.equal(result.stdout, "");
  }
  function rejectBoth() {
    reject(viewer, "measure", "piece.js");
    reject(build, "--check");
  }

  const original = "const beat = 1;";
  writeFileSync(join(root, "piece.js"), original);
  const view = ok(viewer, "compact", "piece.js", "--edit");
  ok(build, "--check");

  // The exact packages are available, but only through a parent or a redirected path.
  const local = join(tools, "compact/node_modules");
  const ancestor = join(root, "node_modules");
  renameSync(local, ancestor);
  rejectBoth();
  assert.equal(readFileSync(ok(viewer, "pretty", view), "utf8"), original);
  writeFileSync(view, "const beat = 2;");
  reject(viewer, "pretty", view);
  assert.equal(readFileSync(ok(viewer, "restore", view), "utf8"), original);

  symlinkSync(ancestor, local, "junction");
  rejectBoth();
  rmSync(local);
  renameSync(ancestor, local);

  // A manifest alone can't start the minifier. Leave a real page untouched on failure.
  const entry = join(local, "terser/main.js");
  renameSync(entry, entry + ".saved");
  const page = "<script>const beat = 1;</script>";
  writeFileSync(join(root, "page.html"), page);
  reject(viewer, "compact", "piece.js");
  reject(build, "--check");
  reject(build, "page.html");
  assert.equal(readFileSync(join(root, "page.html"), "utf8"), page);
  renameSync(entry + ".saved", entry);

  // Empty files import successfully. The build must have actual callable exports.
  for (const [path, broken] of [
    ["terser/main.js", ""],
    ["parse5/dist/index.js", ""],
    ["csso/lib/index.js", ""],
    ["terser/main.js", "export const minify = 1;"],
  ]) {
    const file = join(local, path);
    const originalModule = readFileSync(file);
    writeFileSync(file, broken);
    reject(build, "--check");
    if (file === entry) reject(viewer, "measure", "piece.js");
    writeFileSync(file, originalModule);
  }
  ok(build, "--check");

  // Keep the correct name and version while resolving the entry outside its package.
  const manifest = join(local, "terser/package.json");
  const saved = readFileSync(manifest);
  writeFileSync(join(root, "hosting/other.mjs"), "export const minify = code => ({ code });");
  symlinkSync(join(root, "hosting"), join(local, "terser/other"), "junction");
  writeFileSync(manifest, JSON.stringify({ ...JSON.parse(saved), exports: "./other/other.mjs" }));
  rejectBoth();
  writeFileSync(manifest, saved);
  ok(build, "--check");

  const transitive = join(local, "acorn/package.json");
  writeFileSync(transitive, '{"name":"acorn","version":"0.0.0"}');
  rejectBoth();
});

test("measuring leaves only the source, untouched views expand byte for byte", (t) => {
  const { root, ok } = session(t);
  const source = join(root, "original score.js");
  const bytes = Buffer.from('\uFEFF// F♯\r\nfunction cue() {\r\n  return "tide";\r\n}');
  writeFileSync(source, bytes);
  assert.match(ok("measure", source), /o200k_base tokens \d+ → \d+ .*UTF-8 bytes/);
  assert.deepEqual(readdirSync(root), ["original score.js"]);
  const view = ok("compact", source);
  if (process.platform !== "win32") assert.equal(statSync(view).mode & 0o222, 0);
  assert.match(readFileSync(view, "utf8"), /\/\/ F♯\nfunction cue\(\)\{/);
  assert.deepEqual(readFileSync(ok("pretty", view)), bytes);
  assert.deepEqual(readFileSync(source), bytes);
});

test("edited view becomes a draft, restore recovers the snapshot and leaves newer work alone", (t) => {
  const { root, ok, run } = session(t);
  const source = join(root, "piece.json");
  const original = '{ "bar": 9007199254740993, "beat": 3, "beat": 4, "text": "x  y" }';
  writeFileSync(source, original);
  const view = ok("compact", source, "--edit");
  assert.equal(readFileSync(view, "utf8"), '{"bar":9007199254740993,"beat":3,"beat":4,"text":"x  y"}');
  writeFileSync(view, '{"beat":7}');
  writeFileSync(source, '{"beat":8}');
  const draft = ok("pretty", view);
  assert.match(draft, /draft\.json$/);
  assert.equal(readFileSync(draft, "utf8"), '{ "beat": 7 }\n');
  writeFileSync(draft, "Keep this draft");
  assert.equal(run("pretty", view).status, 1);
  assert.equal(readFileSync(draft, "utf8"), "Keep this draft");
  assert.equal(readFileSync(ok("restore", view), "utf8"), original);
  assert.equal(readFileSync(source, "utf8"), '{"beat":8}');
});

test("rejects unsupported syntax and refuses a damaged snapshot", (t) => {
  const { root, ok, run } = session(t);
  const source = join(root, "data.py");
  writeFileSync(source, "pass\n");
  assert.equal(run("compact", source).status, 1);
  assert.deepEqual(readdirSync(root), ["data.py"]);
  const html = join(root, "page.html");
  writeFileSync(html, '<div>\n  <pre>  x\n   y</pre><script>const s = "   ";</script>\n</div>');
  const view = ok("compact", html);
  assert.equal(
    readFileSync(view, "utf8"),
    '<div>\n<pre>  x\n   y</pre><script>const s = "   ";</script>\n</div>',
  );
  chmodSync(view, 0o600);
  writeFileSync(view, "unexpected edit");
  assert.match(run("pretty", view).stderr, /Read-only view changed/);
  const original = join(dirname(view), "original");
  chmodSync(original, 0o600);
  writeFileSync(original, "changed");
  for (const mode of ["pretty", "restore"]) {
    const result = run(mode, view);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /snapshot failed verification/);
  }
});

test("CSS preserves the selector separator, comments and string content", (t) => {
  const { root, ok } = session(t);
  const source = join(root, "queue.css");
  writeFileSync(source, '.queue :hover {\n  /* a   b */ content: "  x  ";\n}\n');
  const view = ok("compact", source);
  assert.equal(readFileSync(view, "utf8"), '.queue :hover{/* a   b */ content: "  x  ";}');
  assert.deepEqual(readFileSync(ok("pretty", view)), readFileSync(source));
});
