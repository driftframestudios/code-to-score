import "../hosting/runtime.cjs";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  chmodSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  rmSync,
  statSync,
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
  function run(...args) {
    return spawnSync(process.execPath, [tool, ...args], {
      encoding: "utf8",
      cwd: root,
      env: { ...process.env, TMPDIR: root, TEMP: root, TMP: root },
    });
  }
  function ok(...args) {
    const result = run(...args);
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim();
  }
  return { root, run, ok };
}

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
