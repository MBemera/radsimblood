// Synthesise the boot bleed sound, timed to the frames: thick drips, a wet gush
// as the sheet falls, a splat at full cover, then a gurgling drain.
// usage: node sound.mjs OUT.wav [seed]
import fs from 'node:fs'
const SR = 48000, LEN = 2.9, n = Math.round(SR * LEN), L = new Float64Array(n), R = new Float64Array(n), TAU = 2 * Math.PI
let a = +(process.argv[3] ?? 7)
const rnd = () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
const uni = (x, y) => x + (y - x) * rnd(), clip = x => Math.min(1, Math.max(0, x)), ss = (p, q, x) => { const t = clip((x - p) / (q - p)); return t * t * (3 - 2 * t) }
const add = (i, v, pan) => { if (i >= 0 && i < n) { L[i] += v * Math.cos((pan + 1) * Math.PI / 4); R[i] += v * Math.sin((pan + 1) * Math.PI / 4) } }

// A bubble closing in thick liquid: a short decaying tone whose pitch rises.
function bubble(t, f, amp, pan, rise = .8, damp = 1) {
  const d = (.026 * 300 / f + .008) * damp, m = Math.round(d * 7 * SR); let ph = 0
  for (let i = 0; i < m; i++) { const s = i / SR; ph += TAU * f * (1 + rise * (1 - Math.exp(-s / d))) / SR
    add(Math.round(t * SR) + i, amp * Math.sin(ph) * Math.exp(-s / d) * ss(0, .004, s), pan) }
}
// State-variable band-pass over noise, with a moving centre and level.
function wet(from, to, centre, q, level, pan) {
  let lo = 0, bd = 0, slow = 0, tgt = 0, next = 0
  for (let i = Math.round(from * SR); i < Math.min(n, to * SR); i++) { const t = i / SR
    if (i >= next) { tgt = rnd() ** 1.6; next = i + SR * uni(.012, .05) } // lumpy: liquid folding on itself
    slow += (tgt - slow) * .0022
    const f = 2 * Math.sin(Math.PI * Math.min(5000, centre(t) * (.65 + .8 * slow)) / SR), x = uni(-1, 1)
    lo += f * bd; const hi = x - lo - bd / q; bd += f * hi
    add(i, bd * level(t) * (.25 + slow), pan) }
}
const bump = (p, q, r, s) => t => ss(p, q, t) * (1 - ss(r, s, t))

for (const [t, f] of [[.03, 310], [.13, 235], [.21, 390], [.31, 205], [.40, 275]]) { // first heavy drops
  bubble(t, f, .5, uni(-.7, .7), 1.1); bubble(t + .035, f * 1.55, .2, uni(-.5, .5), 1.3) }
for (let t = .42; t < 1.4; t += uni(.012, .045)) bubble(t, 110 * 2 ** uni(0, 2.3), uni(.05, .17), uni(-.9, .9), uni(.2, 1.1))
wet(.25, 1.55, t => 260 + 380 * ss(.3, 1.3, t), 2.6, t => .85 * bump(.25, 1.0, 1.3, 1.55)(t), -.45)
wet(.25, 1.55, t => 330 + 460 * ss(.4, 1.3, t), 2.2, t => .75 * bump(.3, 1.05, 1.3, 1.55)(t), .45)
wet(.35, 1.5, t => 1500 - 500 * ss(.5, 1.4, t), 1.4, t => .16 * bump(.4, .9, 1.25, 1.5)(t), 0) // slick top layer
wet(.4, 1.75, () => 85, 1.2, t => .8 * bump(.5, 1.2, 1.35, 1.75)(t), 0)                          // weight
{ let ph = 0; for (let i = 0; i < .4 * SR; i++) { const s = i / SR; ph += TAU * (48 + 62 * Math.exp(-s * 22)) / SR; add(Math.round(1.33 * SR) + i, .55 * Math.sin(ph) * Math.exp(-s * 11) * ss(0, .006, s), 0) } } // splat
wet(1.32, 1.62, t => 900 - 1900 * (t - 1.32), 1.1, t => .5 * ss(1.32, 1.335, t) * Math.exp(-(t - 1.32) * 17), 0)
wet(1.5, 2.4, t => 620 - 390 * ss(1.55, 2.3, t), 4.5, t => .62 * bump(1.5, 1.7, 2.0, 2.4)(t) * (.55 + .45 * Math.sin(TAU * 11 * t + 3 * Math.sin(TAU * 2.3 * t))), -.2) // drain
for (let t = 1.55; t < 2.3; t += uni(.03, .085)) bubble(t, 330 * 2 ** (-1.1 * (t - 1.55) / .75 + uni(-.3, .3)), uni(.12, .26), uni(-.6, .6), uni(.4, 1.2))
bubble(2.36, 260, .24, .3, 1.2); bubble(2.55, 340, .13, -.35, 1.3)

for (const c of [L, R]) { // small dark room, then roll off anything hissy
  const dry = c.slice(), k = c === L ? 0 : 1
  for (const [d, g] of [[1117 + 31 * k, .42], [1361 + 53 * k, .38], [1693 - 37 * k, .34]]) { const b = new Float64Array(n); let lp = 0
    for (let i = 0; i < n; i++) { const e = i >= d ? b[i - d] : 0; lp += (e - lp) * .22; b[i] = dry[i] + lp * g; c[i] += .16 * lp } }
  for (let p = 0, lp = 0; p < 2; p++, lp = 0) for (let i = 0; i < n; i++) { lp += (c[i] - lp) * .33; c[i] = lp }
}
let peak = 0; for (let i = 0; i < n; i++) { L[i] = Math.tanh(1.1 * L[i]); R[i] = Math.tanh(1.1 * R[i]); peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i])) }
const w = Buffer.alloc(44 + n * 4); w.write('RIFF'); w.writeUInt32LE(36 + n * 4, 4); w.write('WAVEfmt ', 8); w.writeUInt32LE(16, 16); w.writeUInt16LE(1, 20); w.writeUInt16LE(2, 22)
w.writeUInt32LE(SR, 24); w.writeUInt32LE(SR * 4, 28); w.writeUInt16LE(4, 32); w.writeUInt16LE(16, 34); w.write('data', 36); w.writeUInt32LE(n * 4, 40)
for (let i = 0; i < n; i++) { const g = .6 / peak * (1 - ss(LEN - .2, LEN, i / SR)) * 32767; w.writeInt16LE(Math.round(L[i] * g), 44 + i * 4); w.writeInt16LE(Math.round(R[i] * g), 46 + i * 4) }
fs.writeFileSync(process.argv[2], w)
