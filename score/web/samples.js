/** Restore signed little-endian bytes. The JSON index counts bytes, not frames.
 * @param {string} data
 * @param {Record<string, number>} [monoBytes] Expected PCM lengths for a Free Play kit.
 * @returns {Promise<Map<string, Uint8Array>>}
 */
async function readSamples(data, monoBytes) {
  const [index, body] = JSON.parse(data);
  if (!Array.isArray(index) || !index.length || index.length > 4096 ||
      (monoBytes && index.length !== Object.keys(monoBytes).length)) throw Error("Incomplete kit");
  const keys = new Set();
  let blocks = 0, size = 0;
  for (const [key, channels, length] of index) {
    if (
      typeof key !== "string" || !key || keys.has(key) ||
      (channels !== 1 && channels !== 2) ||
      (monoBytes && (channels !== 1 || monoBytes[key] !== length)) ||
      !Number.isSafeInteger(length) || length <= 0 || length % (2 * channels)
    ) throw Error("Check the instrument bank");
    keys.add(key);
    size += length;
    blocks += channels * Math.ceil(length / (512 * channels));
  }
  if (size > 64 * 1024 * 1024) throw Error("Check the instrument bank");
  const bank = pcmReader(body, blocks);
  const sounds = new Map();
  for (const [key, channels, length] of index) {
    const frames = length / (2 * channels);
    const left = bank.lane(frames);
    const side = channels === 2 ? bank.lane(frames) : null;
    const output = new Uint8Array(length);
    const view = new DataView(output.buffer);
    for (let i = 0; i < frames; ++i) {
      view.setInt16(i * 2 * channels, left[i], true);
      if (side) view.setInt16(i * 4 + 2, left[i] - side[i], true);
    }
    sounds.set(key, output);
  }
  bank.finish();
  return sounds;
}
