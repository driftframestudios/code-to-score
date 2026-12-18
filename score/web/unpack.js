// A missing or unreadable bank leaves the recovery panel in charge.
async function unpackScore() {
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
      const encoded = tag.getAttribute("data-bank");
      if (!encoded) throw new Error("Missing sound bank");
      const clips = await readSamples(encoded);
      tag.remove();
      // Only portable JSON scores need text. Free Play uses the PCM bytes directly.
      for (const [key, bytes] of clips) {
        let pcm = "";
        for (let j = 0; j < bytes.length; j += 8192)
          pcm += String.fromCharCode(...bytes.subarray(j, j + 8192));
        sounds.set(key, btoa(pcm));
      }
      progress.value++;
    }
    data.textContent = (data.textContent || "").replace(/"@pcm\/([0-9a-f]{64})"/g, (_, key) => {
      const clip = sounds.get(key);
      if (!clip) throw new Error("Missing sound");
      return '"' + clip + '"';
    });
    sounds.clear();
    return true;
  } catch {
    pending.dispatchEvent(new Event("bank-error"));
    return false;
  } finally {
    delete pending.dataset.loading;
  }
}
