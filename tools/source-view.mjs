import "../hosting/runtime.cjs";
import { createHash } from "node:crypto";
import { lstat, mkdtemp, readFile, realpath, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { basename, dirname, extname, join } from "node:path";

const local = createRequire(new URL("./compact/package.json", import.meta.url));
const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");
const decode = (bytes) => new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes);
const usage = `node tools/source-view.mjs measure SOURCE
node tools/source-view.mjs compact SOURCE [--edit]
node tools/source-view.mjs pretty COMPACT_FILE
node tools/source-view.mjs restore COMPACT_FILE`;

function compactHtml(source) {
  // Only shorten indentation in whitespace-only text nodes. Keep inline scripts,
  // template markers, quoted attributes and preformatted material intact.
  const { html } = local("prettier/plugins/html").parsers;
  const chunks = [];
  let cursor = 0;
  function visit(node) {
    if (/^(pre|code|textarea|svg|math|script|style|template|title)$/i.test(node.name)) return;
    if (node.kind === "text") {
      const { start, end } = node.sourceSpan;
      const raw = source.slice(start.offset, end.offset);
      if (!/^[\t\r\n ]+$/.test(raw) || !/[\r\n]/.test(raw)) return;
      chunks.push(source.slice(cursor, start.offset), "\n");
      cursor = end.offset;
    }
    node.children?.forEach(visit);
  }
  visit(html.parse(source, {}));
  return chunks.join("") + source.slice(cursor);
}

function compactCss(source) {
  let output = "";
  local("csso").syntax.tokenize(source, (_, start, end) => {
    const text = source.slice(start, end);
    if (/^[\t\r\n\f ]+$/.test(text)) {
      // Leave a separator between selector terms, including before :hover.
      if (start && end < source.length && !/[{};,]/.test(source[start - 1] + source[end])) output += " ";
    } else output += text;
  });
  return output;
}

async function minify(extension, source) {
  switch (extension) {
    case ".js":
    case ".mjs":
    case ".cjs":
      return (
        await local("terser").minify(source, {
          ecma: 2022,
          module: extension === ".mjs",
          compress: false,
          mangle: false,
          format: { comments: "all", quote_style: 3, keep_numbers: true, keep_quoted_props: true },
        })
      ).code;
    case ".html":
      return compactHtml(source);
    case ".css":
      return compactCss(source);
    case ".json":
      // Validate, then keep original strings, duplicate keys and numeric spelling.
      JSON.parse(source);
      return source.replace(/"(?:\\.|[^"\\])*"|[ \n\t\r]+/gu, (text) => (text.startsWith('"') ? text : ""));
    default:
      throw new Error("Choose a .js, .mjs, .cjs, .css, .html or .json source.");
  }
}

async function read(file) {
  if (!(await lstat(file)).isFile()) throw new Error("Choose a regular file, excluding symlinks.");
  return readFile(file);
}

async function save(file, bytes, editable = false) {
  await writeFile(file, bytes, { flag: "wx", mode: editable ? 0o600 : 0o400 });
  if (!(await read(file)).equals(bytes)) throw new Error("Output verification failed. Start a new view.");
}

async function inspect(file, measureOnly, edit) {
  const extension = extname(file);
  const original = await read(file);
  const source = decode(original);
  const compact = Buffer.from(await minify(extension, source.replace(/^\uFEFF/, "")));
  const { encode } = local("gpt-tokenizer/encoding/o200k_base");
  const tokens = (text) => encode(text, { disallowedSpecial: new Set() }).length;
  const before = tokens(source);
  const after = tokens(decode(compact));
  const delta = after <= before ? `${before - after} saved` : `${after - before} extra`;
  const result = `o200k_base tokens ${before} → ${after} (${delta}), UTF-8 bytes ${original.length} → ${compact.length}`;
  if (measureOnly) return result;
  console.error(result);
  const folder = await mkdtemp(join(tmpdir(), "score-source-"));
  const output = join(folder, "compact" + extension);
  const hashes = { extension, edit, original: sha256(original), compact: sha256(compact) };
  await save(join(folder, "original"), original);
  await save(join(folder, "hashes.json"), Buffer.from(JSON.stringify(hashes)));
  await save(output, compact, edit);
  return output;
}

async function expand(file, restore) {
  const folder = dirname(file);
  const extension = extname(file);
  if (
    !/^compact\.(?:[cm]?js|css|html|json)$/.test(basename(file)) ||
    !basename(folder).startsWith("score-source-") ||
    !(await lstat(folder)).isDirectory() ||
    dirname(await realpath(folder)) !== (await realpath(tmpdir()))
  )
    throw new Error("Pass the compact file path printed by compact.");
  const hashes = JSON.parse(decode(await read(join(folder, "hashes.json"))));
  const original = await read(join(folder, "original"));
  if (extension !== hashes.extension || sha256(original) !== hashes.original)
    throw new Error("Original snapshot failed verification. Use the source.");
  if (!restore) {
    const current = await read(file);
    if (sha256(current) !== hashes.compact) {
      if (hashes.edit !== true)
        throw new Error("Read-only view changed. Use restore to recover the original.");
      const draft = await local("prettier").format(decode(current), { filepath: file });
      const output = join(folder, "draft" + extension);
      await save(output, Buffer.from(draft), true);
      console.error(
        "Edited view. Review the formatted draft against the source. Use restore for the original.",
      );
      return output;
    }
  }
  const output = join(folder, (restore ? "restored" : "pretty") + extension);
  await save(output, original);
  console.error("Verified byte-for-byte against the original snapshot.");
  return output;
}

async function main([mode, file, ...options]) {
  if (!file || (options.length && !(mode === "compact" && options.length === 1 && options[0] === "--edit")))
    throw new Error(usage);
  if (mode === "compact" || mode === "measure")
    return inspect(file, mode === "measure", options.length > 0);
  if (mode === "pretty" || mode === "restore") return expand(file, mode === "restore");
  throw new Error(usage);
}

try {
  console.log(await main(process.argv.slice(2)));
} catch (error) {
  if (error.code === "MODULE_NOT_FOUND")
    console.error("Run npm ci --prefix tools/compact --ignore-scripts.");
  else if (error.code === "EEXIST") console.error("Output exists. Keep it and start a fresh view.");
  else console.error(error.message);
  process.exitCode = 1;
}
