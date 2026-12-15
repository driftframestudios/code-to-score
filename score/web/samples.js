/** Reverse the three differences from compact.planes separately for each channel.
 * @param {string} data
 * @returns {Promise<Map<string,string>>}
 */
async function readSamples(data) {
  const [index, body] = JSON.parse(data);
  const sounds = new Map();
  const raw = atob(body);
  const compressed = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; ++i) compressed[i] = raw.charCodeAt(i);
  const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream("deflate"));
  const bytes = new Uint8Array(await new Response(stream).arrayBuffer());
  let start = 0;
  for (const [key, channels, length] of index) {
    if (
      (channels !== 1 && channels !== 2) ||
      !Number.isSafeInteger(length) ||
      length <= 0 ||
      length % (2 * channels) ||
      start + length > bytes.length ||
      sounds.has(key)
    )
      throw new Error("Check the instrument bank");
    const output = new Uint8Array(length);
    const slope = [0, 0],
      step = [0, 0],
      sample = [0, 0];
    for (let i = 0; i < length / 2; i++) {
      const diff = bytes[start + i] + 256 * bytes[start + length / 2 + i];
      const ch = i % channels;
      slope[ch] = (slope[ch] + diff) & 65535;
      step[ch] = (step[ch] + slope[ch]) & 65535;
      const word = (sample[ch] = (sample[ch] + step[ch]) & 65535);
      output[2 * i] = word;
      output[2 * i + 1] = word >> 8;
    }
    let pcm = "";
    for (let i = 0; i < length; i += 8192) pcm += String.fromCharCode(...output.subarray(i, i + 8192));
    sounds.set(key, btoa(pcm));
    start += length;
  }
  if (start !== bytes.length) throw new Error("Incomplete sounds");
  return sounds;
}
