import { readFile, writeFile } from "node:fs/promises";
import { basename } from "node:path";
import { compactPage, compactScript } from "./pages.mjs";

// Loading pages.mjs exercises the same local tools as a real build.
if (process.argv.length === 3 && process.argv[2] === "--check") process.exit(0);

// Python owns the temporary build and sends only its generated pages and tape worker.
let before = 0;
let after = 0;
for (const file of process.argv.slice(2)) {
  const worker = basename(file) === "tapes-worker.js";
  if (!worker && !file.endsWith(".html")) throw new Error("Expected a generated page or tape worker");
  const source = await readFile(file, "utf8");
  try {
    const compact = await (worker ? compactScript(source) : compactPage(source));
    before += Buffer.byteLength(source);
    after += Buffer.byteLength(compact);
    await writeFile(file, compact);
  } catch (error) {
    throw new Error("Check generated code in " + file, { cause: error });
  }
}
const count = process.argv.length - 2;
console.log(count === 1 ? "Tape worker" : count + " pages", "· bytes before and after", before, after);
