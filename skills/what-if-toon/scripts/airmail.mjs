// "Above the fare" — 360 frames, 30 fps. A real street, a rising bunch
// of balloons, a moving roof, and people painted on transparent planes.
import * as T from 'three'
import { stage, expose, V, mesh, diffuse, ao } from './stage.mjs'
import { wardrobe } from './puppet.mjs'
import { ease } from './motion.mjs'
import { paperActor, orbit, onSurface } from './space.mjs'
import { spatialAudit } from './depth.mjs'
import { avenue, traffic } from './avenue.mjs'

const mix = (a, b, t) => a + (b - a) * t
const fast = (x, y, k) => x.map((a, i) => mix(a, y[i], k))
const cuts = [0, 78, 150, 239, 289, 360]
const shotAt = (f) => cuts.findIndex((a, i) => f >= a && f < cuts[i + 1])
function cluster(scene, solo = false) {
  const origin = new T.Group()
  scene.add(origin)
  const shape = new T.SphereGeometry(1, 28, 21)
  const p = shape.getAttribute('position')
  for (let i = 0; i < p.count; i++) {
    const scale = 1 + 0.206 * p.getY(i)
    p.setXYZ(i, p.getX(i) * scale, p.getY(i) * 1.23, p.getZ(i) * scale)
  }
  shape.computeVertexNormals()
  const items = solo
    ? [[0, 1.64, 0.01, 0.59, 0xff8829]]
    : [
        [0, 1.53, 0.14, 0.338, 0xff2249],
        [-0.384, 1.18, -0.099, 0.288, 0xffa009],
        [0.382, 1.284, -0.162, 0.26, 0x04cfc2],
        [-0.186, 1.784, -0.377, 0.271, 0x07d0c8],
        [0.364, 1.93, -0.068, 0.279, 0xffbd17],
        [-0.521, 1.74, 0.146, 0.235, 0xf44479],
        [0.538, 1.663, 0.245, 0.199, 0xff7954],
      ]
  const wires = diffuse(0x513045)
  const bunch = items.map(([x, y, z, r, color]) => {
    const body = new T.Group()
    origin.add(body)
    mesh(body, shape, diffuse(color))
    mesh(body, new T.ConeGeometry(0.108, 0.204, 9), diffuse(color), 0, -1.271, 0)
    const glint = mesh(
      body,
      new T.SphereGeometry(1, 11, 8),
      new T.MeshBasicMaterial({ color: 0xfff9df }),
      -0.47,
      0.65,
      0.803,
      false,
      false,
    )
    glint.scale.set(0.115, 0.19, 0.055)
    glint.rotation.set(-0.42, -0.49, -0.47)
    const line = mesh(origin, new T.CylinderGeometry(0.0085, 0.0085, 1, 6), wires)
    return { body, line, x, y, z, r }
  })
  const loop = mesh(origin, new T.TorusGeometry(0.049, 0.016, 8, 18), diffuse(0xff9d22))
  const up = V(0, 1, 0)
  return function pose(position, f, grow) {
    origin.position.copy(position)
    for (const [i, { body, line, x, y, z, r }] of bunch.entries()) {
      const amount = i === 0 ? 1 : ease((grow - 2.7 * i) / 16)
      line.visible = body.visible = amount > 0.005
      if (!body.visible) continue
      const pulse = amount + 0.095 * Math.sin(Math.PI * amount)
      const sway = 0.078 * Math.sin(f * 0.058 + i * 0.52) + 0.051 * Math.sin(0.033 * f)
      const at = V(x * amount + sway, y * amount + 0.046 * Math.cos(f * 0.073 + i), z * amount - 0.11)
      if (!i && !solo) at.y -= 0.5 * (1 - ease(grow / 22))
      body.position.copy(at)
      body.scale.setScalar(r * pulse)
      body.quaternion.setFromUnitVectors(up, at.clone().normalize())
      const tip = at.clone().multiplyScalar(1 - (1.26 * r * pulse) / at.length())
      line.position.copy(tip).multiplyScalar(0.5)
      line.scale.y = tip.length()
      line.quaternion.setFromUnitVectors(up, tip.normalize())
    }
    return loop.getWorldPosition(V())
  }
}

export function setup(options) {
  const st = stage({ ...options, shadows: options.width > 720 ? 2048 : 1024 })
  const { scene, screen, lens } = st
  avenue(st)
  const measure = spatialAudit(st)
  const tram = traffic(scene, { tram: true, color: 0x087d92 })
  const cars = [0xf6432d, 0xffbc28, 0x2868c8, 0xda3053].map((color) => traffic(scene, { color }))
  const hero = paperActor(st, {
    ...wardrobe.oat,
    top: '#ffbc27',
    stripe: '#c34a31',
    shoes: true,
    edge: '#ffe1ad6b',
  })
  const passenger = paperActor(st, { ...wardrobe.florist, top: '#a0366c', edge: '#ffe1ad6b' }, 0.91)
  const crowd = [paperActor(st, wardrobe.courier, 0.94), paperActor(st, wardrobe.vendor, 0.96)]
  const lift = cluster(scene),
    lift2 = cluster(scene, true)
  const wide = options.width > options.height
  const shade = ao(scene, 0, tram.roof, 0, 1.1, 0.69, 0.36)
  const limits = (f) => [cuts[shotAt(f)], cuts[shotAt(f) + 1]]
  function pose(f) {
    const E = (a, b) => ease((f - a) / (b - a)),
      P = (a, b) => Math.sin(Math.PI * E(a, b))
    const shot = shotAt(f),
      [start, end] = limits(f)
    const phase = (f - start) / (end - start - 1)
    const tramZ = -10 + 0.103 * (f - 96)
    tram.pose(-1.5, tramZ)
    for (const [i, car] of cars.entries()) car.pose(1.47, -4.73 + i * 14.8 - f * 0.124, -1)
    const flight = E(52, 119),
      land = E(161, 208),
      release = E(213, 232)
    const x = mix(3.75, -1.5, E(59, 184))
    const y = 4.18 * flight + (tram.roof - 4.18) * land + 0.138 * P(102, 164)
    const z = f < 52 ? -10 : f < 140 ? -10 + (0.103 * (f - 52) ** 2) / 176 : tramZ
    const base = V(x, y, z),
      crouch = 29 * P(23, 59) + 43 * P(199, 226)
    const second = V(
      0.34 + 0.68 * E(300, 351),
      3.14 + 0.14 * Math.sin(f * 0.113),
      tramZ - 6.8 + 9.3 * E(280, 358),
    )
    // Separate framing for the landscape version: same route and cue times.
    let rig
    const move = (target, from, to, fov, glide = 0) => orbit(target, from, to, phase, { fov, glide })
    if (shot === 0) {
      const k = E(7, 76)
      rig = move(
        [x + 0.11, y + 1.414 + 0.31 * k, z],
        [-41, 2, wide ? 4.01 : 3.64],
        [-10, 22, wide ? 6.7 : 6.62],
        49,
        0.22,
      )
    } else if (shot === 1) {
      rig = move(
        [x + 0.14, y + 1.12 - 0.75 * P(78, 149), z - 0.29],
        [-12, 47, 10.76],
        [15, 5, 6.53],
        49,
        0.57,
      )
    } else if (shot === 2) {
      rig = move(
        [x + 0.15, y + 1.13 - 0.61 * E(162, 211), z + 0.34],
        [34, 1, 6.78],
        [12, 21, wide ? 7.04 : 6.4],
        50,
        0.61,
      )
    } else if (shot === 3) {
      rig = move([x + 0.05, y + 1.14, z], [34, 6, wide ? 3.14 : 3.36], [5, 1, wide ? 2.94 : 2.79], 45, 0.72)
    } else {
      const k = E(289, 347)
      rig = move(
        [x + 0.46 + 0.803 * k, y + 0.84 - 0.09 * k, z + 0.56 * k],
        [4, 2, wide ? 5.55 : 6.85],
        [11, 22, wide ? 9.35 : 10.2],
        50,
        0.39,
      )
    }
    lens(rig.eye, rig.target, rig.fov)
    const up = E(36, 58),
      wow = E(49, 60) - E(123, 150),
      wave = P(240, 277)
    const hold = [0.443 + 0.066 * P(14, 48), 1.146 + 0.37 * up - crouch / 400]
    let hand = hold
    hand = fast(hand, [0.286, 0.681], release)
    hand = fast(hand, [0.58, 1.097], E(314, 335))
    const left = fast([-0.31, 0.655], [-0.47, 0.982], wow)
    left[1] += 0.802 * wave
    left[0] -= 0.17 * wave + 0.154 * Math.sin(Math.PI * wave)
    const hang = E(52, 77) - E(185, 208)
    const legs =
      hang > 0
        ? [
            [-0.1175 - 0.204 * hang, 0.173 * hang * (1 + 0.66 * Math.sin(0.265 * f))],
            [0.1175 + 0.076 * hang, 0.151 * hang * (1 - 0.66 * Math.sin(0.265 * f))],
          ]
        : null
    const body = hero.pose({
      root: base.toArray(),
      localHands: [left, hand],
      armBend: [-1, 1],
      kick: legs,
      floor: f >= 182 ? tram.roof : 0,
      lean: 11 * P(15, 48) + 13 * up - 19 * wow - 14 * land + 14 * E(266, 281),
      tilt: -0.162 + 0.142 * land + 0.22 * E(265, 286) - 0.174 * P(63, 96),
      blink: (f >= 36 && f < 39) || (f >= 203 && f < 207) || (f >= 264 && f < 267),
      mood:
        f < 22
          ? 'smirk'
          : f < 51
            ? 'focus'
            : f < 82
              ? 'alarm'
              : f < 152
                ? 'wow'
                : f < 201
                  ? 'happy'
                  : f < 213
                    ? 'focus'
                    : f < 277
                      ? 'smirk'
                      : 'wow',
      crouch,
      look: [0.94, -0.84 + 1.49 * E(112, 157) - 1.33 * E(265, 283)],
      light: 0.58,
    })
    shade.visible = f >= 171
    shade.position.set(x, tram.roof + 0.004, z)
    shade.material.opacity = 0.34 * E(171, 209)
    const hook = hero.layer.localToWorld(V(...hold, 0))
    if (f > 213) hook.add(V(-0.012 * (f - 213), 0.01 * (f - 213) ** 1.53, 0))
    const loop = lift(hook, f, f - 16)
    const people = { hero: body }
    const contact = f <= 213 ? { loop: [body.grips[1], loop] } : {}
    if (f >= 208) {
      // Check the moving support in tram-local space, not against the pavement.
      body.feet.forEach((foot, i) => {
        const mark = tram.group.localToWorld(V((i ? 1 : -1) * 0.1175, tram.roof, 0))
        contact['roof' + i] = [foot.at, mark]
      })
      people.hero = onSurface(body, tram.group)
    }
    const show = f >= 273
    passenger.visible(show)
    if (show) {
      const hand2 = [-0.335, 1.369]
      const other = passenger.pose({
        root: second.toArray(),
        dir: -1,
        mood: f < 321 ? 'smirk' : 'happy',
        light: 0.64,
        localHands: [null, hand2],
        tilt: 0.164,
        kick: [
          [-0.178, 0.167 + 0.104 * Math.sin(f * 0.24)],
          [0.21, 0.146 - 0.1 * Math.sin(f * 0.24)],
        ],
      })
      const loop2 = lift2(passenger.layer.localToWorld(V(...hand2, 0)), f, 1)
      people.passenger = other
      contact.fellow = [other.grips[1], loop2]
    } else lift2(V(0, -18, 0), f, 1)
    for (const [i, walker] of crowd.entries()) {
      const distance = f * 0.039
      const location = V(i ? -3.797 : 3.79, 0, (i ? -5.7 : -18.4) + distance)
      const front = st.camera.getWorldDirection(V()).dot(location.clone().sub(st.camera.position)) > 1.3
      walker.visible(front)
      if (front)
        people['walker' + i] = walker.pose({
          root: location.toArray(),
          dir: i ? -1 : 1,
          axis: [0, 1],
          walk: { distance, stride: 0.972 },
          light: 0.49,
          sleeves: true,
        })
    }
    const pins = shot < 2 ? [V(4, 0, -12), V(-3.1, 1.74, -30)] : [V(-3.1, 0.01, -10), V(4.74, 2.1, -28)]
    const audit = measure({ shot, mode: 'move', pins, actors: people, contact })
    return {
      frame: f,
      shot,
      audit,
      face: screen(body.head),
      grip: screen(body.grips[1]),
      loop: screen(loop),
      streetcar: screen(V(-1.5, tram.roof, tramZ)),
      fellow: show ? screen(people.passenger.head) : null,
    }
  }
  return expose(st, options, pose, limits)
}
