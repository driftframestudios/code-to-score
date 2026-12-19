// Shared by Glyphs, the live editor and the background section mixer.
const tapeTones = (() => {
  const stringWeights = Array.from({ length: 12 }, (_, i) => Math.sin(0.78 * (i + 1)) / (i + 1));

  /** @param {[string,number]} spec @param {number} length @param {number[]} harmonics */
  function tone([name, midi], length, harmonics) {
    const { sin, exp, min, tanh, PI } = Math;
    const hz = 440 * 2 ** ((midi - 69) / 12),
      omega = 2 * PI * hz;
    const wave = new Float32Array(length),
      fade = name === "bell" ? 0 : min(Math.floor(length / 3), 1968);
    const finger = Array.from({ length: name === "finger" ? 12 : 0 }, (_, j) => {
      const n = j + 1;
      return stringWeights[j] / (1 + ((hz * n) / 1550) ** 2) ** 0.85;
    });
    let integral = 0,
      peak = 1;
    for (let i = 0; i < length; i++) {
      const t = i / 48000,
        w = omega * t,
        end = (length - i) / 48000;
      let x = 0;
      switch (name) {
        case "wash":
          x = (sin(w + 0.13 * sin(4 * t)) + 0.24 * sin(2.005 * w)) * min(1, t / 0.35);
          break;
        case "bell":
          // tools.scores.palette.bell has its own 1 ms attack and 40 ms release.
          x =
            tanh(1.7 * (sin(w) + 0.38 * sin(1.512 * w) + 0.25 * sin(3 * w) + 0.17 * sin(4.54 * w))) *
            exp(-6 * t) *
            (1 - exp(-1000 * t)) *
            min(1, end / 0.04);
          break;
        case "electric":
          x =
            0.85 *
            sin(w + 1.25 * sin(w * 2.001) * exp(-9 * t)) *
            min(1, t / 0.01) *
            exp(-3.7 * t) *
            min(1, (1.04 - 1 / 48000 - t) / 0.1);
          break;
        case "chime":
          x =
            0.8 *
            (sin(w + 1.45 * sin(2.01 * w) * exp(-34 * t)) + 0.42 * sin(w * 1.004) + 0.21 * sin(0.5 * w)) *
            min(1, t / 0.004) *
            exp(-2 * t) *
            min(1, (2 - 1 / 48000 - t) / 0.09);
          break;
        case "pad":
        case "pulsing pad": {
          const a = w + 0.16 * sin(2 * PI * 0.31 * t);
          x = (sin(a) + 0.2 * sin(2 * a) + 0.09 * sin(3 * a)) * min(1, t / 0.24) * min(1, end / 0.26);
          if (name === "pulsing pad") x *= 0.3 + 0.7 * (1 - exp(-(t % 0.5) * 12));
          peak = Math.max(peak, Math.abs(x));
          break;
        }
        case "round":
        case "sub": {
          const sub = name === "sub";
          const rise = sub ? 0.5 * exp(-18 * t) + 7 * exp(-52 * t) : exp(-16 * t);
          integral += (omega * 2 ** (rise / 12)) / 48000;
          const a = integral;
          x = sub
            ? tanh(1.15 * sin(a) + 0.25 * sin(2 * a) + 0.09 * sin(3 * a)) * exp(-0.64 * t) * (1 - exp(-105 * t))
            : tanh(1.5 * sin(a) + 0.24 * sin(2 * a) + 0.19 * sin(3 * a)) *
              min(t / 0.012, 1) *
              min(1, end / 0.068) *
              exp(-1.85 * t);
          break;
        }
        case "pluck": {
          const a = w + 0.12 * sin(2 * PI * 2.6 * t);
          // Each successive partial loses the same fraction at this instant.
          // Multiply by that ratio instead of evaluating exp for each partial.
          const loss = exp(-1.7 * t);
          let level = exp(-4 * t);
          for (let k = 1; k <= harmonics.length; k++) {
            level *= loss;
            x += harmonics[k - 1] * sin(k * a) * level;
          }
          x *= (1 - exp(-t * 330)) * min(1, end / 0.035);
          break;
        }
        case "finger": {
          const a = omega * (t + 0.00015 * (1 - exp(-95 * t)));
          const loss = exp(-0.7 * t);
          let level = exp(-1.6 * t);
          for (let k = 1; k <= 12; k++) {
            level *= loss;
            x += finger[k - 1] * sin(a * k * (1 + 0.000035 * k * k)) * level;
          }
          x *=
            1.3 *
            1.1 *
            (1 - 0.12 * exp(-32 * t)) *
            sin((min(t / 0.007, 1) * PI) / 2) ** 2 *
            min(1, (2 - 1 / 48000 - t) / 0.12);
          break;
        }
        case "gaze": {
          const a = w + 0.11 * sin(10 * t);
          const loss = exp(-1.75 * t);
          let left = 0,
            right = 0,
            level = 1;
          for (let k = 1; k <= 7; k++) {
            level *= loss;
            const g = stringWeights[k - 1] * level;
            left += sin(k * a * 1.003) * g;
            right += sin(k * a * 0.997) * g;
          }
          x = (tanh(2.3 * left) + tanh(2.3 * right)) * 0.55 * (1 - exp(-160 * t));
          break;
        }
        default:
          throw Error("Rebuild this tape and its player together.");
      }
      wave[i] = fade ? x * min(1, (length - 1 - i) / (fade - 1)) : x;
    }
    if (peak > 1) for (let i = 0; i < length; i++) wave[i] /= peak;
    return wave;
  }

  // The editor caches each generated note. A reply can play before its tape loads.
  const leadSeconds = new Map([
    ["Chime", 1.32],
    ["Gaze", 0.83],
    ["Finger", 0.85],
    ["Electric", 1.04],
    ["Pluck", 0.62],
    ["Bell", 0.4],
  ]);

  /** @param {string} name @param {number} midi @param {number[]} [harmonics] */
  function lead(name, midi, harmonics = []) {
    const duration = leadSeconds.get(name);
    if (!duration) return;
    if (!Number.isInteger(midi) || midi < 0 || midi > 127) throw RangeError("Use a MIDI note from 0 to 127.");
    const wave = tone([name.toLowerCase(), midi], Math.round(duration * 48000), harmonics);
    // Match freeplay.sample over one eighth note at 120 BPM.
    const eighth = 12000;
    let power = 0,
      peak = 0;
    for (let i = 0; i < wave.length; i++) {
      if (i < eighth) power += wave[i] * wave[i];
      peak = Math.max(peak, Math.abs(wave[i]));
    }
    if (!(power > 0)) throw Error("Rebuild the lead with its harmonics.");
    const gain = Math.min(0.24 / Math.sqrt(power / eighth), 0.97 / peak);
    for (let i = 0; i < wave.length; i++) wave[i] *= gain;
    return wave;
  }

  return { lead, tone };
})();
