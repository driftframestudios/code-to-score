import "../hosting/runtime.cjs";
// A second read of the five published films. Match the exact edition before sending sound.
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { ranked, studyClient } from "./cloud-study.mjs";

const films = {
  "slow-glass": "da9f2a2938e8f6ec88e862ab7de73b2e12a5de219cb6916438102ee2711e3736",
  "night-dye": "c9e4a5771a1f86f46df8add5c74570de0b1163810435a4e8c641f5a212d38510",
  cirrus: "269bc7fc485a8cabe049585461281ca5071981ebbf1a5b0ec70b913e56ef8bc2",
  slipstream: "c671437129647fda759331ace4ab42d142415b5ceccacb209ebeef377c235f26",
  "violet-hour": "3685658a7476425f24f3345a3b972c948d3bd4b4342c73020cfa0311b55886a2",
};

const criteria = { first: "First clip", second: "Second clip", same: "Same count of answer attacks" };

export function excerpts(directory, film) {
  const path = join(directory, "code-to-score-" + film, "v1.0.0", "movie.mp4");
  if (!Object.hasOwn(films, film) || statSync(path).size > 12 * 1024 ** 2)
    throw Error("Check the film edition.");
  const input = readFileSync(path);
  if (createHash("sha256").update(input).digest("hex") !== films[film]) {
    throw Error("Use the published v1.0.0 film.");
  }
  const wav = execFileSync(
    "ffmpeg",
    ["-v", "error", "-i", "pipe:0", "-vn", "-ac", "1", "-ar", "24000", "-f", "wav", "pipe:1"],
    { input, maxBuffer: 2 << 20 },
  );
  const header = wav.indexOf("data") + 8;
  if (header < 44 || header > 1024 || wav.length < header + 16 * 48000) throw Error("Check film audio.");
  return [8, 12].map((second) => {
    const start = header + second * 48000;
    const bytes = Buffer.concat([wav.subarray(0, header), wav.subarray(start, start + 192000)]);
    bytes.writeUInt32LE(bytes.length - 8, 4);
    bytes.writeUInt32LE(192000, header - 4);
    return "data:audio/wav;base64," + bytes.toString("base64");
  });
}

if (import.meta.main) {
  const [, , command, directory] = process.argv;
  if (!directory || command !== "--published") throw Error("Pass --published and the five-film directory.");
  const pairs = Object.keys(films).map((name) => [name, excerpts(directory, name)]);
  const api = studyClient(pairs.length);
  for (const [name, audio] of pairs) {
    const start = performance.now();
    const response = await api("/ai/run/@cf/cloudflare/clef-omni", {
      model: "clef-omni",
      state: "Two four-second clips have the same backing. The drums may change.",
      questions: {
        sparse: {
          type: "choice",
          instructions:
            "Which clip has fewer plucked lead answer attacks? Ignore the drum beat and count only pitched answers.",
          criteria,
        },
      },
      audio,
    });
    const { choice } = ranked(response.answers?.sparse, Object.keys(criteria));
    console.log(JSON.stringify({ name, choice, ms: Math.round(performance.now() - start) }));
  }
}
