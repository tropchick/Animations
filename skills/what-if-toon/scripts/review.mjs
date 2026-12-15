// Checks telemetry emitted by example.mjs. Test the actual render as well.
import { readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { strict as assert } from 'node:assert'
const dir = process.argv[2]
assert(dir, 'node review.mjs <example frame directory>')
let last,
  plant = [],
  samples = 0,
  peakHold = 0,
  peakInk = 0,
  peakFoot = 0
const delta = (a, b, n = 2) => Math.hypot(...a.slice(0, n).map((v, i) => v - b[i]))
for (let f = 0; f < 222; f++) {
  const path = join(dir, String(f).padStart(6, '0'))
  const d = JSON.parse(readFileSync(path + '.json', 'utf8')),
    context = (s) => 'frame ' + f + ' ' + s
  const { width: w, height: h } = d
  const safe = ([x, y, z], r = 0.02) =>
    z >= -1 && z <= 1 && x >= w * r && x <= w * (1 - r) && y >= h * r && y <= h * (1 - r)
  assert(statSync(path + '.jpg').size > 1000 && f === d.frame, context('missing or wrong frame'))
  assert(d.shot === (f < 59 ? 0 : f < 111 ? 1 : 2), context('shot boundary'))
  if (d.shot !== 1) {
    assert(safe(d.center, 0.1) && safe(d.upper), context('head cropped'))
    if (f > 121) assert(safe(d.star, 0.09), context('star cropped'))
  }
  assert(d.clearance >= -1e-6, context('tip through paper'))
  const hand = delta(d.grip, d.hand)
  assert(d.holdError < 1e-5 && hand < 1, context('hand detached'))
  peakHold = Math.max(peakHold, hand)
  if (f > 59 && f <= 107) {
    assert(d.touch && d.depthError < 1e-5 && delta(d.tip, d.ink) < 1, context('tip / line mismatch'))
    assert(safe(d.tip, 0.06) && safe(d.hand, 0.035), context('stroke cropped'))
    peakInk = Math.max(peakInk, delta(d.tip, d.ink))
    samples++
  }
  d.feet.forEach((v, i) => {
    if (v[3]) {
      assert(Math.abs(v[1]) < 1e-6, context('floating foot'))
      if (plant[i]) {
        const drift = delta(v, plant[i], 3)
        assert(drift < 1e-5, context('sliding foot'))
        peakFoot = Math.max(peakFoot, drift)
      } else plant[i] = v
    } else plant[i] = null
  })
  if (last?.shot === d.shot) {
    assert(Math.abs(last.eye[1] - d.eye[1]) < 1e-6, context('camera bounce'))
    assert(d.eye[0] >= last.eye[0] - 1e-6, context('track reversal'))
    if (d.shot === 1) assert(delta(last.landmark, d.landmark) < 0.01, context('insert drift'))
  }
  last = d
}
console.log('222 frames OK.', samples, 'ink frames. Max errors:', {
  handPx: peakHold,
  tipPx: peakInk,
  footMetres: peakFoot,
})
