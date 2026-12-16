// Absolute-time camera & 2D actors on a perspective stage. No sprite is drawn over the final frame.
import * as T from 'three'
import { actor } from './puppet.mjs'
import { ao, V } from './stage.mjs'
import { ease, gait } from './motion.mjs'

const mix = (a, b, t) => a + (b - a) * t
const clamp = (t) => Math.min(1, Math.max(0, t))
const checked = (v, n) => Array.isArray(v) && v.length === n && v.every(Number.isFinite)
const rad = Math.PI / 180

// [azimuth°, elevation°, radius in metres], angles measured from +Z.
// Track the actual moving subject, not a crop of the finished frame.
export function orbit(target, from, to, phase, { fov = 47, glide = 0 } = {}) {
  if (
    !checked(target, 3) ||
    !checked(from, 3) ||
    !checked(to, 3) ||
    ![phase, fov, glide].every(Number.isFinite) ||
    Math.min(from[2], to[2]) <= 0 ||
    Math.max(Math.abs(from[1]), Math.abs(to[1])) >= 89 ||
    fov <= 0 ||
    fov >= 160 ||
    glide < 0 ||
    glide > 1
  )
    throw Error('Invalid 3D camera move')
  const k = mix(ease(phase), clamp(phase), glide)
  const [yaw, pitch, d] = from.map((x, i) => mix(x, to[i], k))
  const r = d * Math.cos(pitch * rad)
  return {
    eye: [
      target[0] + r * Math.sin(yaw * rad),
      target[1] + d * Math.sin(pitch * rad),
      target[2] + r * Math.cos(yaw * rad),
    ],
    target,
    fov,
  }
}

// A rigid drawing at the depth of the nearer foot. The draw scale cancels the
// small depth correction exactly. This keeps both shoes above the ground and
// their projections on the planted world-space marks, even during a crane move.
export function filmPlane(camera, root, marks = []) {
  const eye = camera.position,
    forward = camera.getWorldDirection(V())
  const depth = (p) => p.clone().sub(eye).dot(forward)
  const d = depth(root),
    plane = Math.min(d, ...marks.map(depth))
  if (!(plane > camera.near)) throw Error('Actor behind camera or in the near clip')
  const scale = plane / d,
    q = camera.quaternion.clone(),
    inv = q.clone().invert()
  const origin = eye.clone().lerp(root, scale)
  function project(p) {
    const z = depth(p)
    if (!(z > camera.near)) throw Error('Anchor behind camera')
    const m = eye
      .clone()
      .lerp(p, plane / z)
      .sub(origin)
      .applyQuaternion(inv)
      .divideScalar(scale)
    return V(m.x, m.y, 0)
  }
  const world = (p) => p.clone().multiplyScalar(scale).applyQuaternion(q).add(origin)
  const restore = (p, z) => eye.clone().lerp(world(p), z / plane)
  return { origin, q, scale, world, project, depth, restore }
}

// Distance advances along a real XZ route. dir controls the drawing, not the route.
// Keep the route axis unchanged through a planted step, including an edit.
export function paperActor(st, style, scale = 1) {
  const layer = new T.Group()
  st.scene.add(layer)
  const ink = actor(layer, style, scale)
  for (const a of [...ink.contacts, ink.pool]) a.visible = false
  const feetShadow = [0, 1].map(() => ao(st.scene, 0, 0, 0, 0.26 * scale, 0.14 * scale))
  const shade = ao(st.scene, 0, 0, 0, 1.1 * scale, 0.59 * scale)
  function visible(on) {
    layer.visible = on
    for (const a of [...feetShadow, shade]) a.visible = on
  }
  function pose({
    root,
    axis = [1, 0],
    lane = 0.083 * scale,
    walk = null,
    dir = 1,
    wide = 47,
    floor = 0,
    localHands = [],
    kick = null,
    ...drawing
  }) {
    if (
      !checked(root, 3) ||
      !checked(axis, 2) ||
      Math.hypot(...axis) < 1e-6 ||
      !Number.isFinite(floor) ||
      drawing.hands ||
      drawing.ankles
    )
      throw Error('Use an XZ route and localHands on the drawing')
    if (kick && (!kick.every((p) => checked(p, 2)) || kick.length !== 2 || walk))
      throw Error('Use kick for a jump, not a planted walk')
    const p = V(...root),
      along = V(axis[0], 0, axis[1]).normalize()
    const legs = walk
      ? gait({
          x0: 0,
          x: walk.distance,
          dir: 1,
          height: 1.8 * scale,
          stride: walk.stride ?? 1.08,
          run: !!walk.run,
        })
      : null
    const marks = [0, 1].map((i) => {
      const [x, y] = legs ? legs[i].foot : [((2 * i - 1) * wide * scale) / 400, 0]
      return p
        .clone()
        .addScaledVector(along, x - (walk?.distance ?? 0))
        .add(V(0, -y, 0))
        .addScaledVector(V(along.z, 0, -along.x), walk ? (i * 2 - 1) * lane : 0)
    })
    const plane = filmPlane(st.camera, p, kick ? [] : marks)
    layer.position.copy(plane.origin)
    layer.quaternion.copy(plane.q)
    layer.scale.setScalar(plane.scale)
    layer.updateMatrixWorld(true)
    const ankles = kick ? kick.map(([x, y]) => V(x, y, 0)) : marks.map(plane.project)
    const hands = localHands.map((a) => (a ? V(a[0], a[1], 0) : null))
    const art = ink.pose({ ...drawing, root: [0, 0, 0], walk, dir, wide, hands, ankles })
    const feet = art.feet.map((foot, i) => {
      const at = kick ? plane.world(foot.at) : plane.restore(foot.at, plane.depth(marks[i]))
      feetShadow[i].position.set(at.x, floor + 0.003, at.z)
      feetShadow[i].material.opacity = 0.58 * clamp(1 - (at.y - floor) * 6)
      const down =
        !kick &&
        Math.abs(at.y - floor) < 0.001 &&
        (!walk || legs[i].planted || (walk.settle > 0 && Math.abs(legs[i].foot[1]) < 1e-6))
      return { at, down }
    })
    shade.position.set(p.x, floor + 0.002, p.z)
    shade.material.opacity = 0.29 * clamp(1 - (p.y - floor) * 0.86)
    return {
      feet,
      grips: art.grips.map(plane.world),
      shoulders: art.shoulders.map(plane.world),
      head: plane.world(art.head),
      crown: plane.world(art.crown),
      card: ink.card,
      layer,
    }
  }
  return { pose, visible, layer, card: ink.card }
}

// Compare planted feet in a moving support's coordinates without losing the world marks.
export function onSurface(body, support) {
  return { ...body, feet: body.feet.map((foot) => ({ ...foot, at: support.worldToLocal(foot.at.clone()) })) }
}
