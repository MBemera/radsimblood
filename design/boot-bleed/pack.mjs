// Pack RGBA frames into palette PNGs with per-colour alpha (PNG8 + tRNS).
// usage: node pack.mjs IN_DIR OUT_DIR   (needs ImageMagick to decode)
import fs from 'node:fs'; import zlib from 'node:zlib'; import { execFileSync } from 'node:child_process'
const [, , src, dst] = process.argv, w = 960, h = 540
const crc = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0 })
const chunk = (t, d) => { const b = Buffer.concat([Buffer.from(t), d]); let c = ~0; for (const x of b) c = crc[(c ^ x) & 255] ^ (c >>> 8)
  const l = Buffer.alloc(4), e = Buffer.alloc(4); l.writeUInt32BE(d.length); e.writeUInt32BE(~c >>> 0); return Buffer.concat([l, b, e]) }
for (const f of fs.readdirSync(src).filter(f => /^\d+\.png$/.test(f)).sort()) {
  const px = execFileSync('magick', [`${src}/${f}`, '-depth', '8', 'rgba:-'], { maxBuffer: 1 << 26 })
  for (const [y, from] of [[0, 2], [1, 2], [h - 2, h - 3], [h - 1, h - 3]]) px.copyWithin(y * w * 4, from * w * 4, (from + 1) * w * 4) // antialiased mesh border
  const hist = new Map(), keys = new Uint32Array(w * h) // premultiplied, 6 bits a channel
  for (let p = 0; p < keys.length; p++) { const a = px[p * 4 + 3], q = c => Math.round(px[p * 4 + c] * a / 255) >> 2
    const k = keys[p] = (q(0) << 18) | (q(1) << 12) | (q(2) << 6) | (a >> 2); hist.set(k, (hist.get(k) ?? 0) + 1) }
  const comp = k => [k >> 18 & 63, k >> 12 & 63, k >> 6 & 63, k & 63]
  let boxes = [[...hist].map(([k, n]) => ({ k, n: Math.sqrt(n), c: comp(k) }))]
  const score = b => { let best = [0, 0]; for (let i = 0; i < 4; i++) { let s = 0, m = 0, v = 0; for (const e of b) { s += e.n; m += e.n * e.c[i] } m /= s
    for (const e of b) v += e.n * (e.c[i] - m) ** 2; if (v > best[0]) best = [v, i, m] } return best }
  let sc = [score(boxes[0])]
  while (boxes.length < 256) { let j = 0; for (let i = 1; i < sc.length; i++) if (sc[i][0] > sc[j][0]) j = i
    if (!sc[j][0]) break; const [, ax, m] = sc[j], A = boxes[j].filter(e => e.c[ax] <= m), B = boxes[j].filter(e => e.c[ax] > m)
    boxes[j] = A; sc[j] = score(A); boxes.push(B); sc.push(score(B)) }
  const idx = new Map(), pal = boxes.map((b, i) => { let s = 0, t = [0, 0, 0, 0]; for (const e of b) { idx.set(e.k, i); const n = hist.get(e.k); s += n; e.c.forEach((v, c) => t[c] += v * n) }
    const v = t.map(x => x / s / 63 * 255), a = v[3]; return a < 2 ? [0, 0, 0, 0] : [...v.slice(0, 3).map(x => Math.min(255, Math.round(x * 255 / a))), Math.round(a)] })
  const raw = Buffer.alloc((w + 1) * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) raw[y * (w + 1) + 1 + x] = idx.get(keys[y * w + x])
  const hd = Buffer.alloc(13); hd.writeUInt32BE(w, 0); hd.writeUInt32BE(h, 4); hd[8] = 8; hd[9] = 3
  fs.writeFileSync(`${dst}/${f}`, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', hd), chunk('PLTE', Buffer.from(pal.flatMap(c => c.slice(0, 3)))), chunk('tRNS', Buffer.from(pal.map(c => c[3]))), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]))
}
