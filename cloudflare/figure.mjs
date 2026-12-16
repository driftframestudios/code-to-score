import { ranked } from "./rank.mjs";
import music from "./catalog.json" with { type: "json" };

export const transitions = {
  Roll: "An accelerating snare roll builds to the next beat.",
  Air: "The rhythm fades early, leaving the pitched parts exposed.",
  Echo: "The sound recedes into delayed repeats.",
  "Fake-out": "A sudden gap, one false entrance and a second gap.",
  Swell: "A rising wash of brushes with a dip in the middle.",
  "Half-time": "A slow backbeat replaces the drums.",
  Rewind: "The second half pulls the recorded sound backwards.",
  ...music.compose.song.profiles,
};

// Each pair spans a different quarter of the octave. The call and seed
// supply the variation. The musician still owns the chord and destination.
export function candidates({ song, call }, { a, b, c, d, ...other }) {
  const mask = call.reduce((bits, step) => bits | (1 << step), 0);
  const mixed = song.seed ^ (song.seed >>> 8) ^ mask;
  const pick = mixed ^ (mixed >>> 6);
  const low = 1 + (pick & 1);
  const middle = 3 + ((pick >> 1) & 1);
  const upper = 5 + ((pick >> 2) & 1);
  const high = 7 + ((pick >> 3) & 1);
  const neighbor = low + 1 + ((pick >> 4) & 1);
  const tip = high - 1 - ((pick >> 5) & 1);
  const phrase = [
    [low, middle, upper, high], [high, upper, middle, low],
    [low, high, upper, middle], [middle, low, middle, upper],
    [high, low, high, tip], [low, low, neighbor, low],
    [upper, middle, high, high - 1], [middle, upper, middle, low],
  ].map((row) => row.join(""));
  return { ...other, phrase };
}

export function expand({ phrase, ...other }) {
  const [a, b, c, d] = phrase;
  return { ...other, a, b, c, d };
}

const guidance = {
  transition: "Which transition matches the requested change?",
  phrase: "Which four degrees (1 low, 8 high) form the best response to the call?",
  length: "How many bars should the drop last?",
  contour: "How should the next hook move?",
  accent: "Choose a sound for the arrival or leave it unmarked.",
};

// Only validated, available options reach the decision model. Stable IDs
// also preserve the distinction between a numeric bar count and a string.
export function decision(evidence, options) {
  const questions = {};
  for (const [field, values] of Object.entries(options)) {
    const criteria = {};
    values.forEach((value, i) => {
      criteria["v" + i] = field === "transition" ? transitions[value] : String(value);
    });
    questions[field] = {
      type: "choice", criteria,
      instructions: guidance[field] ?? "Which " + field + " best fits this musical request?",
    };
  }
  const tapeStyle = music.compose.song.styles[evidence.song.tape];
  return { model: "clef-flash", state: tapeStyle ? { ...evidence, tapeStyle } : evidence, questions };
}

export function decode(answers, options) {
  if (!answers || Array.isArray(answers) || Object.keys(answers).length !== Object.keys(options).length) {
    throw Error("Incomplete answers.");
  }
  const result = {};
  for (const [field, values] of Object.entries(options)) {
    const ids = values.map((_, i) => "v" + i);
    const answer = answers[field];
    const { choice, alternative } = ranked(answer, ids);
    if (answer.probabilities[choice] === answer.probabilities[alternative]) throw Error("Tied choices.");
    result[field] = values[ids.indexOf(choice)];
  }
  return result;
}
