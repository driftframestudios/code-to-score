import { tool } from "./install.mjs";

const parse = await tool("parse5", "parse");
const css = await tool("csso", "minify");
const javascript = await tool("terser", "minify");

export async function compactScript(input, module = false) {
  const { code } = await javascript(input, {
    ecma: 2022,
    module,
    compress: false,
    mangle: false,
    format: { comments: "some", inline_script: true, quote_style: 3, keep_numbers: true },
  });
  return code;
}

// Use HTML locations to replace only the two kinds of executable source.
// Serializing the DOM would also rewrite examples, entities and whitespace.
function* blocks(node) {
  const { tagName, attrs, sourceCodeLocation: location } = node;
  if (tagName === "script" || tagName === "style") {
    const type = attrs.find((attr) => attr.name === "type")?.value.trim().toLowerCase();
    if (tagName === "script") {
      if (attrs.some((attr) => attr.name === "src")) return;
      if (type && !["module", "text/javascript", "application/javascript"].includes(type)) return;
    } else if (type && type !== "text/css") return;
    if (!location?.endTag) throw new Error("Missing closing tag for <" + tagName + ">");
    yield { start: location.startTag.endOffset, end: location.endTag.startOffset, tagName, type };
    return;
  }
  for (const child of node.childNodes ?? []) yield* blocks(child);
}

export async function compactPage(source) {
  const document = parse(source, { sourceCodeLocationInfo: true });
  let cursor = 0;
  const parts = [];
  for (const { start, end, tagName, type } of [...blocks(document)].sort((a, b) => a.start - b.start)) {
    const input = source.slice(start, end);
    const output = tagName === "style"
      ? css(input, { restructure: false, forceMediaMerge: false, comments: "exclamation" }).css
      : await compactScript(input, type === "module");
    // A new raw-text end tag could expose the rest of the block as markup.
    if (start < cursor || (tagName === "style" ? /<\/style\b/i : /<\/script\b/i).test(output)) {
      throw new Error("Unsafe inline " + tagName + " boundary");
    }
    parts.push(source.slice(cursor, start), output);
    cursor = end;
  }
  return parts.join("") + source.slice(cursor);
}
