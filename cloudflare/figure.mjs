import { turnGuide } from "./music.mjs";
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
  // Keep all 8^4 degree sequences reachable across seeds for a fixed call.
  // A wildcard that repeats one of the shapes makes room for a returning figure.
  const free = [0, 3, 6, 9].map(shift => 1 + (((song.seed ^ mask) >>> shift) & 7));
  const shapes = [
    [low, middle, upper, high], [high, upper, middle, low],
    [low, high, upper, middle], [middle, low, middle, upper],
    [high, low, high, tip], [low, low, neighbor, low],
    [upper, middle, high, high - 1], free, [middle, upper, middle, low],
  ];
  const phrase = [...new Set(shapes.map(row => row.join("")))].slice(0, 8);
  return { ...other, phrase };
}

export function expand({ phrase, ...other }) {
  const [a, b, c, d] = phrase;
  return { ...other, a, b, c, d };
}

export function state(evidence) {
  const tapeStyle = music.compose.song.styles[evidence.song.tape];
  return tapeStyle ? { ...evidence, tapeStyle } : evidence;
}

export function compactInstruction(evidence) {
  return "Choose a four-digit phrase, 1 low to 8 high. Fit the call and select the transition. " +
    (evidence.song.tape
      ? "Length is in bars. " + music.compose.song.studioInstruction
      : "Call and replySteps use eighths. Each bar gives the bass then four MIDI pitches." +
        (evidence.song.turn ? " " + turnGuide(evidence.song.turn) : ""));
}

const guidance = {
  transition: "Which transition matches the requested change?",
  route: "Which musical direction fits the brief, available parts and suggested view?",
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
      criteria["v" + i] = field === "transition" ? transitions[value] :
        field === "route" ? value + " — " + music.compose.drop.roles[evidence.song.turn.bars][value] : String(value);
    });
    const prompt = guidance[field] ?? "Which " + field + " best fits this musical request?";
    const ending = field === "phrase" && evidence.song.turn?.arp;
    questions[field] = {
      type: "choice", criteria,
      instructions: ending ? prompt + " " + music.compose.drop.arpGuide : prompt,
    };
  }
  return { model: "clef-flash", state: state(evidence), questions };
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
