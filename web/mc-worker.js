/* On Numara Monte Carlo worker: 22 of 80 drawn, one fixed 10-number column scored.
   Runs off the main thread, reports progress, can be stopped by the page at any time.
   The generator is seeded (sfc32), so the same seed, column and trial count repeat exactly. */
'use strict';
function sfc32(a, b, c, d) {
  return function () {
    a >>>= 0; b >>>= 0; c >>>= 0; d >>>= 0;
    let t = (a + b) | 0; a = b ^ (b >>> 9); b = (c + (c << 3)) | 0; c = (c << 21) | (c >>> 11);
    d = (d + 1) | 0; t = (t + d) | 0; c = (c + t) | 0;
    return (t >>> 0) / 4294967296;
  };
}
function seeded(seed) {
  let h = 1779033703 ^ String(seed).length;
  const s = String(seed);
  for (let i = 0; i < s.length; i++) { h = Math.imul(h ^ s.charCodeAt(i), 3432918353); h = (h << 13) | (h >>> 19); }
  const next = () => { h = Math.imul(h ^ (h >>> 16), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return (h ^= h >>> 16) >>> 0; };
  const rand = sfc32(next(), next(), next(), next());
  for (let i = 0; i < 15; i++) rand();
  return rand;
}
self.onmessage = (event) => {
  const { trials, seed, column } = event.data || {};
  if (!Number.isInteger(trials) || trials < 1 || trials > 50000000) { self.postMessage({ type: 'error', message: 'Deneme sayısı 1 ile 50.000.000 arasında olmalı.' }); return; }
  if (!Array.isArray(column) || column.length !== 10 || new Set(column).size !== 10 || column.some(n => !Number.isInteger(n) || n < 1 || n > 80)) {
    self.postMessage({ type: 'error', message: 'Kolon 1–80 arasında 10 farklı sayı olmalı.' }); return;
  }
  const rand = seeded(seed), inColumn = new Uint8Array(81), inPool = new Uint8Array(81), deck = new Uint8Array(80);
  column.forEach(n => { inColumn[n] = 1; });
  for (let n = 5; n <= 41; n++) inPool[n] = 1;
  const hits = new Float64Array(11), pool = new Float64Array(23);
  const chunk = 200000, started = Date.now();
  let done = 0;
  while (done < trials) {
    const end = Math.min(trials, done + chunk);
    for (let t = done; t < end; t++) {
      for (let i = 0; i < 80; i++) deck[i] = i + 1;
      let h = 0, p = 0;
      for (let i = 0; i < 22; i++) {
        const j = i + Math.floor(rand() * (80 - i));
        const v = deck[j]; deck[j] = deck[i]; deck[i] = v;
        h += inColumn[v]; p += inPool[v];
      }
      hits[h]++; pool[p]++;
    }
    done = end;
    self.postMessage({ type: 'progress', done, trials, elapsed: Date.now() - started });
  }
  self.postMessage({ type: 'done', trials, seed, column, hits: Array.from(hits), pool: Array.from(pool), elapsed: Date.now() - started });
};
