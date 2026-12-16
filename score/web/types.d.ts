type Hit = [offset: number, key: string, left: number, right: number];
type Voice = "guitar" | "pluck";
type Lane = "guitar" | "plucks";
type Branch = "if" | "elif";
type Pattern = { guitar: number[]; plucks: number[]; branch: Branch };
type Patch = Pattern & { attack: number; level: number; echoes?: Hit[] };
type Bar = { edges: number[]; name: string; guitar: string[]; plucks: string[]; drums: Hit[]; bed: Hit[] };
type Score = {
  returnBars?: number;
  proposal?: { source: number; origin: string; slots: number[]; level: number; attack: number };
  rate: number;
  meter: [number, number];
  drive: number;
  form: [number, string][];
  bars: Bar[];
  patterns: Pattern[];
  bank: Record<string, string | Uint8Array>;
  gains: Record<Voice, Hit[]>;
  rules: Record<Branch, { body: string; outcomes: Voice[][] }>;
};
type StudioPart = {
  label: string; settings: string; rate: number; left: Float32Array; right: Float32Array;
  attacks: number[]; palette?: string;
  guides?: { label: string; steps: number[] }[];
};
type Take = { original?: StudioPart; bar: number; patch: Patch; solo: boolean; dry: boolean };
type Prepared = { take: Take; audio: AudioBuffer };
type Cue = Prepared & {
  sequence: number;
  at: number;
  end: number;
  seek: number;
  locked: boolean;
  source: AudioBufferSourceNode;
  gain: GainNode;
};
