import assert from 'node:assert/strict'
import { camera, gait, trace, attach, writeFrame, cutaway } from './motion.mjs'
import { marks } from './probe.mjs'
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-6, `${a} vs ${b}`)
for (const run of [false, true]) {
  const plant = new Map()
  for (let f = 0; f <= 240; f++) {
    const x = 480 * (f / 240) ** 2
    const pass = (dir) => gait({ x0: 0, x: dir * x, dir, run })
    const right = pass(1),
      left = pass(-1)
    right.forEach((limb, i) => {
      for (const joint of ['hip', 'knee', 'foot', 'shoulder', 'elbow', 'hand']) {
        near(limb[joint][0], -left[i][joint][0])
        near(limb[joint][1], left[i][joint][1])
      }
      assert.ok((limb.foot[0] - x) * (limb.hand[0] - x) <= 1e-7)
      for (const [a, b, c, sign, len] of [
        ['hip', 'knee', 'foot', 1, 0.17],
        ['shoulder', 'elbow', 'hand', -1, 0.158],
      ]) {
        const [start, mid, end] = [limb[a], limb[b], limb[c]]
        const crossed =
          (mid[0] - start[0]) * (end[1] - start[1]) - (mid[1] - start[1]) * (end[0] - start[0])
        assert.ok(sign * crossed > 0, b + ' bending in the wrong direction')
        for (const p of [start, end]) near(Math.hypot(p[0] - mid[0], p[1] - mid[1]), len * 180)
      }
      if (limb.planted) {
        near(limb.foot[1], 0)
        if (plant.has(i)) near(plant.get(i), limb.foot[0])
        plant.set(i, limb.foot[0])
      } else plant.delete(i)
    })
  }
}
const leg = gait({ x0: 0, x: 0, dir: 1 })[0]
assert.ok(leg.foot[0] > 0 && leg.hand[0] < 0)
assert.throws(() => gait({ x0: 0, x: -1, dir: 1 }))
const cfg = { eye: [1, 2, 5], target: [0, 1, 0] }
let last = 5
for (let i = 0; i <= 120; i++) {
  assert.deepEqual(camera(cfg, i / 120), camera(cfg, 0))
  const shot = camera({ ...cfg, push: 0.07 }, i / 120)
  assert.ok(shot.eye[2] <= last)
  last = shot.eye[2]
  near(shot.roll, 0)
}
assert.throws(() => camera({ ...cfg, push: 0.1, move: [1, 0, 0] }, 0.5))
let lifts = 0,
  previous
for (let i = 0; i <= 400; i++) {
  const t = i / 400,
    s = trace(marks, t)
  let transform, point
  const c = {
    save() {},
    restore() {},
    beginPath() {},
    stroke() {},
    moveTo() {},
    lineTo(...p) {
      point = p
    },
    transform(...m) {
      transform = m
    },
  }
  writeFrame(c, marks, t, () => {})
  if (s.contact) {
    near(transform[4], point[0])
    near(transform[5], point[1])
  } else {
    lifts++
    if (previous && !previous.contact) assert.deepEqual(s.ink, previous.ink)
  }
  previous = s
}
assert.ok(lifts > 0)
assert.deepEqual(previous.ink, marks)
const [a, b, c, d, e, f] = attach([18, 30], [-15, 8], 0.74, 2)
near(-15 * a + 8 * c + e, 18)
near(-15 * b + 8 * d + f, 30)
for (const [t, w] of [
  [0, 0],
  [0.6, 100],
  [1, 0],
]) {
  let width = 0,
    inside = false
  cutaway(
    {
      save() {},
      restore() {},
      beginPath() {},
      rect(x, y, v) {
        width = v
      },
      clip() {},
      strokeRect() {},
    },
    [10, 10, 100, 50],
    t,
    () => {},
    () => {
      inside = true
    },
  )
  near(width, w)
  assert.equal(inside, !!w)
}
console.log('Camera, walk, run, contact, pencil and cutaway OK')
