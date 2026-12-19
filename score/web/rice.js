// R1 covers only signed 16-bit words. A new reader owns each bank's history.
// A copy points to a previously decoded block in that bank, including its padding.
/** @param {string} encoded */
function soundBytes(encoded) {
  const from = /** @type {any} */ (Uint8Array).fromBase64;
  if (from) return /** @type {Uint8Array<ArrayBuffer>} */ (from(encoded));
  const source = atob(encoded);
  const bytes = new Uint8Array(source.length);
  for (let i = 0; i < bytes.length; ++i) bytes[i] = source.charCodeAt(i);
  return bytes;
}

/** @param {Uint8Array} bytes */
function soundText(bytes) {
  if (typeof /** @type {any} */ (bytes).toBase64 === "function")
    return /** @type {string} */ (/** @type {any} */ (bytes).toBase64());
  let text = "";
  for (let i = 0; i < bytes.length; i += 8192)
    text += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return btoa(text);
}

/** @param {string} encoded @param {number} blocks */
function pcmReader(encoded, blocks) {
  const block = 256;
  function damaged() { return new Error("Check the instrument bank"); }
  if (!Number.isSafeInteger(blocks) || blocks < 0 || blocks > 139264 ||
      typeof encoded !== "string" || encoded.length > 4 * Math.ceil((6 + blocks * 513) / 3))
    throw damaged();
  const data = soundBytes(encoded);
  const end = data.length - 4;
  if (end < 2 + 5 * blocks || data[0] !== 82 || data[1] !== 49) throw damaged();
  const view = new DataView(data.buffer, data.byteOffset, data.byteLength);
  // Adler-32 catches a truncated or altered transfer before allocating the history.
  let a = 1, b = 0;
  for (let i = 0; i < end; ) {
    const limit = Math.min(i + 4096, end);
    for (; i < limit; i++) {
      a += data[i];
      b += a;
    }
    a %= 65521;
    b %= 65521;
  }
  if (view.getUint32(end, true) !== b * 65536 + a) throw damaged();
  const history = new Int16Array(blocks * block);
  let cursor = 2, next = 0;

  /** @param {number} count */
  function lane(count) {
    const start = next;
    const stop = start + Math.ceil(count / block) * block;
    if (!Number.isSafeInteger(count) || count <= 0 || stop > history.length) throw damaged();
    for (; next < stop; next += block) {
      if (cursor >= end) throw damaged();
      const tag = data[cursor++];
      if (tag === 254) {
        const source = view.getUint32(cursor, true) * block;
        cursor += 4;
        if (source >= next || cursor > end) throw damaged();
        history.copyWithin(next, source, source + block);
        continue;
      }
      if (tag === 255) {
        if (cursor + 2 * block > end) throw damaged();
        for (let i = 0; i < block; i++, cursor += 2) history[next + i] = view.getInt16(cursor, true);
        continue;
      }
      const order = tag >> 4, k = tag & 15;
      const bytes = view.getUint16(cursor, true);
      cursor += 2;
      let run = cursor * 8;
      cursor += bytes;
      const boundary = cursor * 8;
      const width = 1 << k;
      cursor += 32 * k;
      if (order > 4 || bytes < 32 || bytes + 32 * k > 509 || cursor > end) throw damaged();
      // Binomial prediction for orders 0..4 uses only this lane's previous words.
      const p = order, q = p * (p - 1) / 2, r = p * (p - 1) * (p - 2) / 6, s = +(p === 4);
      let x = next === start ? 0 : history[next - 1], y = next === start ? 0 : history[next - 2];
      let z = next === start ? 0 : history[next - 3], w = next === start ? 0 : history[next - 4];
      for (let i = 0, tail = boundary; i < block; ++i, tail += k) {
        const begin = run;
        let word = view.getUint32(run >>> 3, true) >>> (run & 7);
        while (!word) {
          run += 24;
          if (run >= boundary) throw damaged();
          word = view.getUint32(run >>> 3, true) >>> (run & 7);
        }
        run += 31 - Math.clz32(word & -word);
        if (run >= boundary) throw damaged();
        const low = (view.getUint32(tail >>> 3, true) >>> (tail & 7)) & (width - 1);
        const folded = (run++ - begin) * width + low;
        if (folded > 65535) throw damaged();
        const residual = (folded >>> 1) ^ -(folded & 1);
        const sample = residual + p * x - q * y + r * z - s * w;
        w = z; z = y; y = x; x = (sample << 16) >> 16;
        history[next + i] = x;
      }
      if (Math.ceil(run / 8) * 8 !== boundary || ((run & 7) && data[(boundary >>> 3) - 1] >> (run & 7)))
        throw damaged();
    }
    for (let i = start + count; i < stop; i++) if (history[i]) throw damaged();
    return history.subarray(start, start + count);
  }
  function finish() {
    if (cursor !== end || next !== history.length) throw damaged();
  }
  return { lane, finish };
}
