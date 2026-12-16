// Run from the project with three installed. No browser, accounts or video files.
import assert from 'node:assert/strict'
import * as T from 'three'
import { V } from './stage.mjs'
import { orbit, filmPlane } from './space.mjs'
import { spatialAudit } from './depth.mjs'
import { review } from './space-check.mjs'
import { gait } from './motion.mjs'

const close = (a, b) => assert.ok(a.distanceTo(b) < 1e-8, JSON.stringify([a, b]))
for (const aspect of [9 / 16, 16 / 9]) {
  const camera = new T.PerspectiveCamera(49, aspect, 0.035, 120)
  const scene = new T.Scene()
  for (const z of [-1, -8, -16]) {
    const b = new T.Mesh(new T.BoxGeometry(2.4, 2, 1.3), new T.MeshBasicMaterial())
    b.position.set(0, 1, z)
    scene.add(b)
  }
  const audit = ({ shot }) => ({ shot, eye: camera.position.toArray() })
  const check = spatialAudit({ camera, scene, audit })
  const art = new T.Mesh(
    new T.PlaneGeometry(1, 1),
    new T.MeshBasicMaterial({ map: new T.CanvasTexture(), alphaTest: 0.4 }),
  )
  const actors = { star: { card: art } }
  for (const rate of [24, 30, 60]) {
    const series = [],
      anchors = new Map()
    for (let i = 0; i < rate * 4; i++) {
      const u = i / (rate * 4 - 1),
        d = 3 * u
      const root = V(-0.5, 0, -1 + d)
      const rig = orbit([0, 1, 0], [-34, 41, 7.8], [29, 5, 5.3], u, { glide: 0.71 })
      camera.position.set(...rig.eye)
      camera.lookAt(...rig.target)
      camera.updateMatrixWorld()
      const legs = gait({ x0: 0, x: d, dir: 1, height: 1.8, stride: 1 })
      const marks = legs.map(({ foot }) => V(root.x, -foot[1], foot[0] - 1))
      const plane = filmPlane(camera, root, marks)
      art.quaternion.copy(plane.q)
      for (const [k, point] of marks.entries()) {
        const pixel = plane.project(point)
        const drawn = plane.world(pixel)
        close(plane.restore(pixel, plane.depth(point)), point)
        const a = drawn.clone().project(camera),
          b = point.clone().project(camera)
        assert.ok(Math.hypot(a.x - b.x, a.y - b.y) < 1e-8)
        assert.ok(drawn.y >= -1e-8, 'projected ankle cut by floor')
        if (legs[k].planted) {
          if (anchors.has(k)) close(anchors.get(k), point)
          anchors.set(k, point)
        } else anchors.delete(k)
      }
      const c = plane.world(V(0, 1, 0)).project(camera)
      const r = plane.world(V(0.28, 1, 0)).project(camera)
      const h = plane.world(V(0, 1.28, 0)).project(camera)
      assert.ok(Math.abs((r.x - c.x) * aspect - (h.y - c.y)) < 1e-8, 'face no longer round')
      series.push({ frame: i, audit: check({ shot: 0, actors }) })
    }
    const report = review(series, rate)
    assert.equal(report.issues.length, 0, JSON.stringify(report))
    const fake = series.map(({ frame, audit }) => ({ frame, audit: { ...audit, eye: [0, 1, 5] } }))
    assert.equal(review(fake, rate).moving, 0, 'pan/zoom counted as parallax')
    const cuts = series.map(({ frame, audit }) => ({ frame, audit: { ...audit, shot: frame } }))
    assert.equal(review(cuts, rate).moving, 0, 'cuts counted as travel')
    const first = series[0],
      late = series.at(-1)
    const freeze = series.map(({ frame }) => ({ frame, audit: frame === 0 ? first.audit : late.audit }))
    assert.ok(review(freeze, rate).issues.length > 0, 'one move cannot cover an extended hold')
    const bad = structuredClone(series)
    bad[0].audit.space.paper = false
    assert.ok(review(bad, rate).issues.some((i) => i.includes('actor')))
    const flat = series.map(({ frame, audit }) => ({
      frame,
      audit: { ...audit, space: { ...audit.space, far: audit.space.near } },
    }))
    assert.equal(review(flat, rate).deep, 0, 'backdrop counted as a solid set')
    assert.throws(() => review(series.slice(0, 5).concat(series.slice(7))))
  }
  art.geometry = new T.SphereGeometry(1)
  assert.equal(check({ shot: 0, actors }).space.paper, false)
  art.geometry = new T.PlaneGeometry(1, 1)
  art.material.depthTest = false
  assert.equal(check({ shot: 0, actors }).space.paper, false)
  assert.throws(() => filmPlane(camera, camera.position))
}
assert.throws(() => orbit([0, 0, 0], [0, 90, 4], [0, 0, 3], 0.3))
console.log(
  '3D camera, depth, cutout projection, planted contacts and negative controls OK (9:16 & 16:9, 24/30/60 fps)',
)
