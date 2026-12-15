// Twilight / 0-98 frames / no audio / 30 fps
// Single shot across the clock tower square. The lamp base and clock tower are fixed.
// Screen-left hand reaches at 59, closes the switch at 65. Lamp responds at 66.
// Right arm balances. Cool key from upper right, warm source to the left on contact.
import * as T from 'three'
import { stage, expose, V, C, block, mesh, ao, canvas, texture, batch, diffuse, rng } from './stage.mjs'
import { actor, wardrobe, handRadius } from './puppet.mjs'
import { ease } from './motion.mjs'

const basic = (color) => new T.MeshBasicMaterial({ color })
function town(st) {
  const { scene, key, fill } = st,
    rand = rng(431)
  const sky = canvas(1024),
    c = sky.getContext('2d'),
    g = c.createLinearGradient(0, 0, 0, 621)
  for (const [u, col] of [
    [0, '#2b3367'],
    [0.32, '#69609a'],
    [0.61, '#bf84a8'],
    [0.85, '#f9b594'],
    [1, '#ffdea2'],
  ])
    g.addColorStop(u, col)
  c.fillStyle = g
  c.fillRect(0, 0, 1024, 1024)
  for (let i = 0; i < 142; i++) {
    c.fillStyle = 'rgba(255,235,203,' + rand() * 0.63 + ')'
    c.beginPath()
    c.arc(rand() * 1024, rand() * 341, rand() * 1.7 + 0.35, 0, 7)
    c.fill()
  }
  scene.background = texture(sky)
  scene.fog.color.set(0xb68ba0)
  scene.fog.density = 0.046
  key.position.set(6, 9, 3)
  key.intensity = 2.28
  key.color.set(0xffcfb3)
  fill.color.set(0xb2caff)
  fill.groundColor.set(0xba8dad)
  fill.intensity = 1.05
  const tiles = canvas(1024),
    a = tiles.getContext('2d')
  a.fillStyle = '#484254'
  a.fillRect(0, 0, 1024, 1024)
  for (let j = 0; j < 16; j++)
    for (let i = -1; i < 8; i++) {
      const x = i * 128 + (j % 2) * 64,
        y = j * 64
      a.fillStyle = ['#a06c68', '#b68778', '#966968', '#9b6e69', '#ad7971', '#b57769'][
        Math.floor(rand() * 6)
      ]
      a.beginPath()
      a.roundRect(x + 2, y + 2, 124, 60, 5)
      a.fill()
      a.fillStyle = '#ffcb976a'
      a.fillRect(x + 6, y + 2, 116, 2.4)
      for (let k = 0; k < 57; k++) {
        a.fillStyle = k % 2 ? '#ffe9d91b' : '#1a23321b'
        a.fillRect(x + 4 + rand() * 117, y + 5 + rand() * 54, 1 + rand() * 5, rand() * 2.2)
      }
    }
  const map = texture(tiles)
  map.wrapS = map.wrapT = T.RepeatWrapping
  map.repeat.set(16, 16)
  map.anisotropy = 8
  const plane = mesh(scene, new T.PlaneGeometry(55, 55), diffuse(0xdbcbe3, map), 0, 0, -8, false, true)
  plane.rotation.x = -Math.PI * 0.5
  const houses = batch(scene),
    lights = basic(0xffcc88),
    shadow = 0x29354b,
    trim = 0xffdcb8
  function house(x, z, w, h, color, clock = false) {
    const b = (m, u, y, d, sx, sy, sz) => houses.box(m, [x + u, y, z + d], [sx, sy, sz])
    b(color, 0, h * 0.5, -1.85, w, h, 3.7)
    b(shadow, 0, h + 0.25, -1.85, w + 0.19, 0.56, 3.93)
    b(trim, 0, h - 0.06, 0.06, w + 0.1, 0.135, 0.21)
    b(0x74617a, 0, 0.24, 0.055, w, 0.48, 0.15)
    b(trim, 0, 2.43, 0.09, w + 0.05, 0.14, 0.22)
    if (clock) {
      mesh(scene, new T.ConeGeometry(1.95, 2.43, 4), diffuse(0x274159), x, h + 1.41, z - 1.42).rotation.y =
        Math.PI / 4
      mesh(scene, new T.SphereGeometry(0.138, 12, 8), lights, x, h + 2.724, z - 1.42)
      const t = h - 1.34
      mesh(scene, new T.CircleGeometry(0.82, 32), basic(0xffdfa6), x, t, z + 0.07, false, false)
      mesh(scene, new T.TorusGeometry(0.826, 0.075, 8, 36), diffuse(shadow), x, t, z + 0.09)
      b(shadow, 0, t + 0.199, 0.111, 0.066, 0.43, 0.039)
      houses.box(shadow, [x + 0.185, t - 0.09, z + 0.116], [0.492, 0.071, 0.04], [0, 0, -0.45])
      for (let i = 0; i < 12; i++) {
        const q = (Math.PI * i) / 6
        houses.box(
          shadow,
          [x + Math.cos(q) * 0.675, t + Math.sin(q) * 0.675, z + 0.12],
          [0.115, 0.037, 0.04],
          [0, 0, q],
        )
      }
    }
    for (let u = -w * 0.32; u <= w * 0.34; u += w * 0.32) {
      for (let y = 1.29; y < h - (clock ? 2.89 : 0.87); y += 2.09) {
        const ww = w * 0.195
        b(trim, u, y, 0.09, ww + 0.19, 1.64, 0.15)
        b(shadow, u, y, 0.182, ww, 1.45, 0.065)
        if (rand() > 0.51) block(scene, [x + u, y, z + 0.23], [ww - 0.086, 1.36, 0.018], lights)
        b(trim, u, y, 0.25, 0.053, 1.46, 0.052)
        b(trim, u, y + 0.19, 0.252, ww, 0.073, 0.047)
        b(trim, u, y - 0.811, 0.119, ww + 0.251, 0.096, 0.453)
      }
    }
    if (!clock) {
      for (let i = 0; i < 12; i++) {
        const m = i % 2 ? 0xf9d7aa : 0x326875,
          u = ((i - 5.5) * w) / 12
        houses.box(m, [x + u, 2.283, z + 0.527], [w / 12 + 0.003, 0.078, 1.034], [0.325, 0, 0])
        b(m, u, 2.035, 0.999, w / 12 + 0.003, 0.18, 0.059)
      }
    }
  }
  house(0.16, -16, 3.06, 6.52, 0xb46052, true)
  house(-3.18, -16.3, 3.72, 4.52, 0xd18d67)
  house(3.63, -17.1, 3.96, 4.71, 0xe9a876)
  for (let j of [-1, 1]) {
    house(4.7 * j, -8.5, 4.42, 5.34, 0xbc6c5a)
    house(5.42 * j, -5, 4.58, 7.13, 0xe9a675)
    house(5.97 * j, -1.9, 4.72, 6.84, 0x98556b)
  }
  houses.finish(false, true)
  const trees = batch(scene)
  for (const [x, z, h] of [
    [-2.37, -4.24, 2.94],
    [2.65, -4.62, 3.19],
    [2.54, -10.24, 2.29],
    [-1.95, -9.41, 2.66],
    [3.57, -1.41, 2.61],
  ]) {
    trees.box(0x724539, [x, h * 0.48, z], [0.155, h * 0.96, 0.159], [0, 0.27, 0], 0.49)
    for (const s of [-1, 1])
      trees.box(0x70423c, [x + 0.215 * s, h - 0.76, z], [0.106, 1.12, 0.13], [0, 0, -s * 0.44])
    for (let k = 0; k < 58; k++) {
      const y = rand() * 2 - 1,
        q = Math.sqrt(1 - y * y) * (0.5 + rand() * 0.5),
        ang = 2.4 * k,
        r = 0.27 + 0.212 * rand()
      trees.rock(
        C(0x103850).lerp(C(0x69a584), 0.39 + y * 0.34),
        [x + Math.cos(ang) * q, h + y * 0.84, z + Math.sin(ang) * q],
        [r, r * 1.1, r],
        [rand(), rand(), ang],
        0.5,
      )
    }
    trees.box(0x9c7980, [x, 0.144, z], [1.08, 0.29, 0.94])
    trees.box(0xe6b996, [x, 0.324, z], [1.147, 0.117, 1.009])
    for (let i = 0; i < 15; i++)
      trees.rock(
        i % 3 ? 0x477564 : 0xd9866b,
        [x - 0.497 + rand() * 0.994, 0.415, z + rand() * 0.8 - 0.4],
        [0.169, 0.174, 0.196],
        [rand(), rand(), rand()],
      )
    ao(scene, x, 0.005, z, 1.65, 1.46)
  }
  trees.finish()
}
const pole = -0.521,
  by = 1.01,
  br = 0.103,
  hr = handRadius(),
  bulb = V(pole, 2.516, 0.044)
function lamp(scene) {
  const iron = diffuse(0x224155),
    gold = diffuse(0xf8ad4c)
  const ring = (y, h, b, t, mat = iron) =>
    mesh(scene, new T.CylinderGeometry(t, b, h, 24), mat, pole, y, -0.132)
  ring(1.16, 2.32, 0.066, 0.041)
  ring(0.055, 0.11, 0.217, 0.193)
  ring(0.156, 0.096, 0.184, 0.131)
  ring(0.33, 0.282, 0.127, 0.097)
  for (const [y, r] of [
    [0.205, 0.144],
    [0.492, 0.109],
    [0.553, 0.086],
    [0.816, 0.099],
    [1.213, 0.099],
    [2.048, 0.081],
    [2.159, 0.169],
    [2.837, 0.329],
  ])
    ring(y, 0.033, r, r, gold)
  ring(2.115, 0.143, 0.047, 0.162)
  ring(2.201, 0.055, 0.207, 0.207)
  const shade = new T.MeshBasicMaterial({ color: 0x7291ae })
  ring(2.517, 0.578, 0.163, 0.281, shade)
  for (let j = 0; j < 6; j++) {
    const q = ((j + 0.5) * Math.PI) / 3
    const post = mesh(
      scene,
      new T.CylinderGeometry(0.013, 0.014, 0.614, 10),
      iron,
      pole + Math.cos(q) * 0.226,
      2.518,
      -0.132 + Math.sin(q) * 0.226,
    )
    post.quaternion.setFromUnitVectors(
      V(0, 1, 0),
      V(Math.cos(q) * 0.118, 0.578, Math.sin(q) * 0.118).normalize(),
    )
  }
  ring(2.817, 0.069, 0.351, 0.336)
  ring(2.928, 0.18, 0.335, 0.06)
  ring(3.025, 0.05, 0.058, 0.043, gold)
  mesh(scene, new T.SphereGeometry(0.055, 18, 14), gold, pole, 3.093, -0.132)
  ao(scene, pole, 0.003, -0.132, 0.88, 0.72, 0.84)
  block(scene, [pole + 0.065, by, -0.166], [0.325, 0.38, 0.182], iron, 0.042)
  for (const s of [-1, 1])
    mesh(scene, new T.SphereGeometry(0.014, 10, 8), gold, pole - 0.049, by + s * 0.139, -0.071)
  const bx = pole + 0.147
  const face = (x, z, r, d, mat) => {
    const o = mesh(scene, new T.CylinderGeometry(r, r, d, 40), mat, x, by, z)
    o.rotation.x = Math.PI * 0.5
    return o
  }
  // A brass slider runs along a recessed, horizontal slot.
  block(scene, [bx, by, -0.066], [0.385, 0.299, 0.052], gold, 0.025)
  block(scene, [bx, by, -0.031], [0.343, 0.256, 0.035], iron, 0.017)
  block(scene, [bx, by, -0.009], [0.291, 0.086, 0.016], 0x121624, 0.007)
  for (const side of [-1, 1]) {
    face(bx + side * 0.151, -0.006, 0.012, 0.014, gold)
    block(scene, [bx + side * 0.151, by, 0.002], [0.018, 0.004, 0.004], 0x352331)
  }
  const ruby = new T.MeshLambertMaterial({ color: 0xee283f, emissive: 0x901223, emissiveIntensity: 0.42 })
  const button = mesh(scene, new T.SphereGeometry(br, 36, 24), ruby, bx, by, 0)
  const glint = mesh(
    scene,
    new T.SphereGeometry(0.017, 16, 12),
    basic(0xffc9b3),
    bx - 0.034,
    by + 0.051,
    0.085,
    false,
    false,
  )
  const halo = canvas(256),
    c = halo.getContext('2d'),
    a = c.createRadialGradient(128, 128, 0, 128, 128, 128)
  for (const [v, k] of [
    [0, 1],
    [0.22, 0.72],
    [0.41, 0.335],
    [0.73, 0.064],
    [1, 0],
  ])
    a.addColorStop(v, 'rgba(255,184,78,' + k + ')')
  c.fillStyle = a
  c.fillRect(0, 0, 256, 256)
  const glow = new T.Sprite(
    new T.SpriteMaterial({
      map: texture(halo),
      blending: T.AdditiveBlending,
      transparent: true,
      depthWrite: false,
    }),
  )
  glow.position.copy(bulb)
  glow.position.z = 0.234
  glow.scale.setScalar(1.74)
  scene.add(glow)
  const light = new T.PointLight(0xffba57, 0, 4.42, 2)
  light.position.set(pole, 2.394, 0.52)
  scene.add(light)
  const down = new T.SpotLight(0xffbf5b, 0, 5, 0.611, 0.75, 1.36)
  down.position.set(pole, 2.292, 0.15)
  down.target.position.set(pole, 0.002, 0.21)
  scene.add(down, down.target)
  return (push, on) => {
    button.position.x = bx + 0.03 - push * 0.043
    glint.position.x = button.position.x - 0.035
    shade.color.copy(C(0x7291ae).lerp(C(0xfff8b1), on))
    light.intensity = 4.14 * on
    down.intensity = 22 * on
    glow.material.opacity = on * 0.897
    return button.position.clone().add(V(br, 0, 0))
  }
}
export function setup(options) {
  const st = stage(options),
    { scene, screen, lens } = st
  town(st)
  const show = lamp(scene),
    hero = actor(scene, {
      ...wardrobe.pine,
      top: '#207d86',
      base: '#243454',
      stripe: '#ffd27a',
      hair: '#46232b',
      glint: '#b07148',
    })
  function pose(f) {
    const E = (a, b) => ease((f - a) / (b - a)),
      P = (a, b) => Math.sin(Math.PI * E(a, b))
    const q = Math.min(8, Math.max(0, f - 34)),
      distance = (1.41 * (Math.min(34, f) + q - (q * q) / 16)) / 38,
      x = 1.75 - distance
    const track = (1.41 - distance) * 0.81 - 0.05
    lens([track + 0.19, 1.041, options.width > options.height ? 5.01 : 5.486], [track, 1.5, 0], 39)
    const tip = show(E(59, 65) - E(74, 79), E(65, 71)),
      reach = E(46, 59) - E(79, 92)
    const hand = V(x - 0.265, 0.662, 0).lerp(tip.clone().add(V(hr, 0, 0)), reach)
    hand.y += 0.083 * P(46, 59) + 0.033 * P(79, 92)
    const lookUp = E(67, 74),
      react = E(71, 81),
      on = E(65, 71)
    const body = hero.pose({
      root: [x, 0, 0],
      dir: -1,
      walk: { distance, stride: 0.94, settle: E(37, 46) },
      mood: f < 45 ? 'calm' : f < 60 ? 'smirk' : f < 70 ? 'focus' : f < 90 ? 'wow' : 'happy',
      hands: [null, f < 46 ? null : hand],
      look: [0.81, 0.32 + 0.43 * E(33, 43) - 1.59 * lookUp],
      blink: (f >= 35 && f < 37) || (f >= 68 && f < 70),
      lean: -11 * reach + 14 * react,
      tilt: -0.14 * E(30, 48) + 0.32 * react,
      crouch: 8 * P(48, 66) + 14 * P(68, 80),
      light: 0.39 + 0.04 * on,
    })
    const audit = st.audit({
      shot: 0,
      mode: f < 42 ? 'track' : 'lock',
      pins: [bulb, V(0.16, 5.18, -16)],
      actors: { hero: body },
      contact: f >= 59 && f <= 79 ? { switch: [body.grips[1].clone().sub(V(hr, 0, 0)), tip] } : {},
    })
    return {
      frame: f,
      audit,
      buttonCenter: screen(tip.clone().sub(V(br, 0, 0))),
      grab: body.grips[1].distanceTo(tip) - hr,
      root: x,
      head: screen(body.head),
      feet: body.feet.map((p) => [p.down, ...screen(p.at)]),
      lamp: screen(bulb),
      tower: screen(V(0.16, 5.18, -16)),
      button: screen(tip),
      pad: screen(body.grips[1].clone().sub(V(hr, 0, 0))),
      on,
    }
  }
  return expose(st, options, pose, () => [0, 99])
}
