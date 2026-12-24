// Blood height, coverage and shadow per frame for render.js.
// Ported from the blood-drip-video skill (blood_field.py), in 1920x1080 units.
// usage: node field.mjs OUT_DIR [seed]
import fs from 'node:fs'
const out = process.argv[2], seed = +(process.argv[3] ?? 11)
const W = 1920, H = 1080, w = 800, h = 450, N = 30, T1 = 3.1
export const STEP = 1 / 15, FIRST = 2 / 15, COUNT = 73
function prng(a) { return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 } }
const rnd = prng(seed), uni = (a, b) => a + (b - a) * rnd(), arr = f => Array.from({ length: N }, (_, i) => f(i))
const clip = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const X = arr(i => -20 + 1960 * i / (N - 1) + uni(-26, 26)), R = arr(() => uni(13, 34)), D = arr(() => uni(0, 1)), V = arr(() => uni(300, 560))
for (let k = 0; k < 5; k++) D[Math.floor(rnd() * N)] = 0
const D2 = arr(() => uni(0, .55)), L2 = arr(() => uni(80, 420)), R2 = arr(() => uni(5, 14))
const smin = (a, b, k) => { const q = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - q * q * k * .25 }
const prof = x => 30 * Math.sin(x * .0061 + .7) + 18 * Math.sin(x * .017 + 2)
const smooth = (a, b, x) => { const t = clip((x - a) / (b - a)); return t * t * (3 - 2 * t) }

function noise(sx, sy, s) { // periodic gaussian-filtered noise, unit variance
  const r = prng(s); let a = new Float32Array(w * h)
  for (let i = 0; i < a.length; i++) a[i] = Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(6.2831853 * r())
  const blur = (src, n, m, st, line, sig) => { // three box passes along one axis
    const rad = Math.min((n - 1) >> 1, Math.max(1, Math.round((Math.sqrt(4 * sig * sig + 1) - 1) / 2)))
    for (let p = 0; p < 3; p++) { const d = new Float32Array(src.length)
      for (let j = 0; j < m; j++) { const o = j * line; let sum = 0
        for (let k = -rad; k <= rad; k++) sum += src[o + ((k + n) % n) * st]
        for (let i = 0; i < n; i++) { d[o + i * st] = sum / (2 * rad + 1); sum += src[o + ((i + rad + 1) % n) * st] - src[o + ((i - rad + n) % n) * st] } }
      src = d }
    return src }
  a = blur(a, w, h, 1, w, sx * w / W); a = blur(a, h, w, w, 1, sy * h / H)
  let v = 0; for (const q of a) v += q * q; v = Math.sqrt(v / a.length); return a.map(q => q / v)
}
const n1 = noise(26, 150, 1), n2 = noise(60, 260, 2), n3 = noise(11, 60, 3)

function sdf(t) {
  const o = new Float32Array(w * h), e = clip((t - .9) / 2), base = -70 + 80 * clip(t / .8) + (H + 260) * e * e * (2 - e)
  const drops = arr(i => { const s = Math.max(0, t - .15 - D[i]); return { x: X[i], y: -60 + V[i] * s + 120 * s * s, r: R[i] * (.75 + .25 * Math.min(1, s)) } }).filter(d => d.y >= -55)
  const s = t - T1, top = -140 + 260 * s + 430 * s * s
  for (let j = 0; j < h; j++) { const gy = (j + .5) * H / h
    for (let i = 0; i < w; i++) { const gx = (i + .5) * W / w
      const x = gx + 6 * Math.sin(gy * .009 + gx * .004) + 3 * Math.sin(gy * .023 + 1.3)
      let d = gy - (base + prof(gx))
      for (const q of drops) { const ax = Math.abs(x - q.x); if (ax > 190) continue
        const dy = gy - q.y
        d = smin(d, smin(Math.max(ax - q.r * .72, dy), Math.hypot(ax, dy < 0 ? dy * .55 : dy) - q.r * 1.12, q.r * .9), 38) }
      if (s > 0) { let u = top + prof(W - gx) * 1.4 - gy
        for (let k = 0; k < N; k++) { const ax = Math.abs(x - X[k]); if (ax > 90) continue
          const yy = top - L2[k] * Math.min(1, s * 1.2) + 40 * Math.max(0, s - D2[k] * .5)
          u = smin(u, Math.max(ax - R2[k] * clip((gy - yy) / 200, .25, 1), yy - gy), 46) }
        d = Math.max(d, u) }
      o[j * w + i] = -d } }
  return o
}
for (let f = 0; f < COUNT; f++) {
  const t = FIRST + f * STEP, s = sdf(t), buf = new Float32Array(w * h * 3) // z, coverage, shadow
  const roll = sp => Math.round(t * sp * h / H) % h, r1 = roll(210), r2 = roll(120), r3 = roll(300)
  let z = new Float32Array(w * h)
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const p = j * w + i, k = clip(s[p] / 26), at = r => ((j - r + h) % h) * w + i
    z[p] = 15 * Math.sqrt(clip(1 - (1 - k) ** 2)) + (5.5 * n1[at(r1)] + 8 * n2[at(r2)] + .8 * n3[at(r3)]) * clip(s[p] / 60) }
  for (let pass = 0; pass < 2; pass++) { const q = z.slice()
    for (let j = 1; j < h - 1; j++) for (let i = 1; i < w - 1; i++) { const p = j * w + i
      q[p] = (4 * z[p] + 2 * (z[p - 1] + z[p + 1] + z[p - w] + z[p + w]) + z[p - w - 1] + z[p - w + 1] + z[p + w - 1] + z[p + w + 1]) / 16 }
    z = q }
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const p = j * w + i, q = Math.max(0, j - 7) * w + Math.max(0, i - 4)
    buf[p * 3] = z[p] / 100 * 1.5; buf[p * 3 + 1] = smooth(-1.2, 2.2, s[p]); buf[p * 3 + 2] = .5 * smooth(-24, 6, s[q]) }
  fs.writeFileSync(`${out}/${String(f).padStart(3, '0')}.bin`, Buffer.from(buf.buffer))
}
