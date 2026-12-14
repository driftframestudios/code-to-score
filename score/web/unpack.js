// Expand the current room's score before handing control to its existing player.
{
  const pending = document.getElementById("preparing");
  const data = document.getElementById("data");
  const progress = pending?.querySelector("progress");
  const label = pending?.querySelector("p");
  if (!pending || !data || !progress || !label) throw new Error("Missing score");
  pending.dataset.loading = "true";
  try {
    /** @type {Map<string, string>} */
    const sounds = new Map();
    const banks = document.querySelectorAll("script[data-bank]");
    for (const [i, tag] of banks.entries()) {
      label.textContent = "Preparing sound bank " + (i + 1) + " of " + banks.length + "…";
      const [index, body] = JSON.parse(tag.getAttribute("data-bank") || "null");
      tag.remove();
      const raw = atob(body);
      const compressed = new Uint8Array(raw.length);
      for (let i = 0; i < raw.length; ++i) compressed[i] = raw.charCodeAt(i);
      const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream("deflate"));
      const bytes = new Uint8Array(await new Response(stream).arrayBuffer());
      let start = 0;
      for (const [key, channels, length] of index) {
        const output = new Uint8Array(length);
        const last = [0, 0];
        for (let i = 0; i < length / 2; i++) {
          const diff = bytes[start + i] + 256 * bytes[start + length / 2 + i];
          const word = (last[i % channels] = (last[i % channels] + diff) & 65535);
          output[2 * i] = word;
          output[2 * i + 1] = word >> 8;
        }
        let pcm = "";
        for (let i = 0; i < length; i += 8192) pcm += String.fromCharCode(...output.subarray(i, i + 8192));
        sounds.set(key, btoa(pcm));
        start += length;
      }
      if (start !== bytes.length) throw new Error("Incomplete sounds");
      progress.value++;
    }
    data.textContent = (data.textContent || "").replace(/"@pcm\/([0-9a-f]{64})"/g, (_, key) => {
      const clip = sounds.get(key);
      if (!clip) throw new Error("Missing sound");
      return '"' + clip + '"';
    });
    sounds.clear();
  } catch (error) {
    pending.dispatchEvent(new Event("bank-error"));
    throw error;
  }
  delete pending.dataset.loading;
}

export {};
