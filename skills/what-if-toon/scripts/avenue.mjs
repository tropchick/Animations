// An open-ended street. Vehicle lanes parallel to Z, pavements outside |x|=3.
import * as T from 'three'
import { V, C, canvas, texture, mesh, block, batch, diffuse, ao, rng } from './stage.mjs'
import { buildings, tiles } from './town.mjs'

function skyline(st, r) {
  const { scene, key, fill } = st
  const a = canvas(128, 512),
    c = a.getContext('2d')
  const grad = c.createLinearGradient(0, 0, 0, 390)
  for (const [t, col] of [
    [0, '#278def'],
    [0.46, '#69caff'],
    [0.76, '#ffecbe'],
    [1, '#ffbc7e'],
  ])
    grad.addColorStop(t, col)
  c.fillStyle = grad
  c.fillRect(0, 0, a.width, a.height)
  scene.background = texture(a)
  scene.fog.color.set(0xffdfb8)
  scene.fog.density = 0.0158
  key.position.set(10, 14, -5)
  key.target.position.set(0, 0, 1.5)
  key.color.set(0xffe6bf)
  key.intensity = 4.2
  fill.color.set(0xc9dcff)
  fill.groundColor.set(0xffb493)
  fill.intensity = 1.61
  Object.assign(key.shadow.camera, { left: -22, right: 22, bottom: -19, top: 19, near: 0.1, far: 62 })
  key.shadow.camera.updateProjectionMatrix()
  key.shadow.bias = -0.00015
  key.shadow.radius = 1.75
  const sun = new T.DirectionalLight(0xffdfad, 1.08)
  sun.position.set(-5.3, 4, 6.1)
  scene.add(sun)
  // Clouds are volumes, not a second plate sliding behind the roofs.
  const b = batch(scene)
  for (let i = 0; i < 13; i++) {
    const x = r() * 84 - 42,
      z = -42 - r() * 21,
      y = 10 + r() * 11
    for (let k = 0; k < 8; k++) {
      const d = 1 + r() * 3
      b.rock(0xfff6df, [x + 1.3 * k, y + 0.8 * r(), z + r()], [d * 1.6, d, d * 1.25], [0, r(), 0], 0.85)
    }
  }
  b.finish(false, false)
}

export function avenue(st, seed = 421) {
  const { scene } = st,
    r = rng(seed)
  skyline(st, r)
  buildings(scene, seed, true)
  const b = batch(scene)
  const stone = tiles(seed + 1, true)
  stone.repeat.set(4.32, 24)
  const paving = mesh(scene, new T.PlaneGeometry(18, 100), diffuse(0xffe0c2, stone), 0, 0, -12, false, true)
  paving.rotation.x = -Math.PI * 0.5
  const a = canvas(512),
    c = a.getContext('2d')
  c.fillStyle = '#60677c'
  c.fillRect(0, 0, 512, 512)
  for (let i = 0; i < 11000; i++) {
    c.fillStyle = r() < 0.5 ? '#1518322a' : '#ffe6c72e'
    c.fillRect(r() * 512, r() * 512, 1 + r() * 2, 1.55)
  }
  const t = texture(a)
  t.wrapS = t.wrapT = T.RepeatWrapping
  t.repeat.set(1, 16)
  t.anisotropy = 4
  const road = mesh(scene, new T.PlaneGeometry(6.32, 100), diffuse(0xffffff, t), 0, 0.003, -12, false, true)
  road.rotation.x = -Math.PI * 0.5
  for (const s of [-1, 1]) {
    for (let i = -21; i <= 12; i++) {
      const z = 2 * i
      b.box(0xe9dbbc, [s * 3.1, 0.01, z], [0.152, 0.019, 1.986])
      if (i % 6 !== 0) b.box(0xffe4a4, [0, 0.006, z], [0.072, 0.004, 0.91])
    }
    for (let i = -6; i <= 4; i++) {
      const z = i * 5.7 + (s > 0 ? -0.2 : 1.75),
        x = s * (s > 0 && i === -2 ? 5.57 : 4.74)
      b.box(0x482e32, [x, 1.38, z], [0.17, 2.78, 0.17], [0, r(), 0], 0.55)
      for (let j = 0; j < 2; j++)
        b.box(0x684039, [x + 0.22 * (2 * j - 1), 2.27, z], [0.11, 1.09, 0.12], [0, 0, (1 - 2 * j) * 0.49])
      for (let j = 0; j < 32; j++) {
        const a = j * 2.39,
          y = r() * 2 - 1,
          q = Math.sqrt(1 - y * y) * (0.5 + 0.51 * r()),
          d = 0.35 + 0.33 * r()
        const col = C(0x135654)
          .lerp(C(0xa6ce41), 0.53 + 0.47 * y)
          .multiplyScalar(0.78 + 0.46 * r())
        b.rock(
          col,
          [x + q * Math.cos(a), 3.49 + y * 0.91, z + q * Math.sin(a)],
          [d, d * 1.15, d],
          [r(), r(), r()],
          0.47,
        )
      }
      b.box(0x995c46, [x, 0.211, z], [0.92, 0.423, 1.34])
      b.box(0xe09769, [x, 0.4, z], [1, 0.105, 1.42])
      for (let j = 0; j < 8; j++)
        b.rock(
          j % 3 === 0 ? 0xff7854 : 0x507b3b,
          [x - 0.31 + 0.62 * r(), 0.49, z + 0.15 * j - 0.54],
          [0.19, 0.114, 0.21],
        )
      ao(scene, x, 0.005, z, 1.94, 2.31, 0.48)
      if (i % 2 === 0) continue
      const u = s * 3.29,
        w = z + 1.44
      const metal = 0x29354a
      b.box(metal, [u, 1.55, w], [0.072, 3.1, 0.072])
      b.box(metal, [u, 0.27, w], [0.162, 0.54, 0.162])
      b.box(metal, [u - 0.24 * s, 3.06, w], [0.62, 0.076, 0.076])
      b.box(metal, [u - 0.51 * s, 2.98, w], [0.42, 0.12, 0.43])
      b.box(0xffed96, [u - 0.51 * s, 2.86, w], [0.31, 0.135, 0.32])
      b.box(metal, [u - 0.51 * s, 2.78, w], [0.219, 0.042, 0.22])
      ao(scene, u, 0.009, w, 0.6, 0.51)
    }
    for (let i = -4; i <= 3; i++)
      for (let j = 0; j < 6; j++)
        b.box(0xffeddb, [s * (0.25 + 0.49 * j), 0.008, i * 11.4 + 3.46], [0.28, 0.006, 1.65])
  }
  // One track on the far side of the street.
  for (const x of [-2.04, -0.96]) {
    b.box(0x38313d, [x, 0.009, -12], [0.123, 0.008, 96])
    b.box(0xeed4af, [x, 0.016, -12], [0.049, 0.008, 96])
  }
  b.finish()
}

// Low, rounded toy vehicles. Rotation is derived from the route, not wall time.
export function traffic(scene, { tram = false, color = 0x148b9c } = {}) {
  const group = new T.Group()
  scene.add(group)
  const b = batch(group),
    w = tram ? 2 : 1.47,
    l = tram ? 6.2 : 3.14,
    h = tram ? 2.36 : 1.31
  const wheels = []
  if (tram) {
    block(group, [0, 1.218, 0], [w, 2.025, l], color, 0.135)
    for (const s of [-1, 1]) {
      b.box(0x136c82, [s * 0.711, 2.383, 0], [0.048, 0.022, 5.63])
      b.box(0x4aa0ac, [s * 0.678, 2.383, 0], [0.019, 0.025, 5.63])
      for (let j = 0; j < 7; j++) b.box(0x224a62, [s * 0.37, 2.401, 1.88 + j * 0.083], [0.45, 0.055, 0.034])
    }
  } else {
    block(group, [0, 0.494, 0], [w, 0.556, l], color, 0.127)
    block(group, [0, 0.984, -0.12], [w + 0.03, 0.48, l * 0.706], 0x213a58, 0.099)
    for (const sign of [-1, 1]) {
      b.box(0x4d718c, [0, 1.014, -0.12 + sign * 1.118], [1.281, 0.354, 0.022])
      b.box(0xa6c8db, [0, 1.139, -0.12 + sign * 1.134], [1.226, 0.036, 0.012])
    }
  }
  block(
    group,
    [0, h * 0.77, tram ? 0 : -0.12],
    [w + 0.018, h * 0.418, tram ? l + 0.018 : l * 0.687],
    0xffedc4,
    0.115,
  )
  block(
    group,
    [0, h * 0.981, tram ? 0 : -0.12],
    [w + 0.07, 0.123, tram ? l + 0.06 : l * 0.738],
    tram ? 0x218395 : color,
    0.073,
  )
  for (const s of [-1, 1]) {
    const z = s * (tram ? l / 2 + 0.021 : l * 0.3435) - (tram ? 0 : 0.12)
    b.box(0x172b43, [0, 0.772 * h, z], [w * 0.88, 0.315 * h, 0.04])
    b.box(0x50759a, [0, 0.804 * h, z + s * 0.023], [w * 0.842, 0.226 * h, 0.012])
    b.box(0x9acae6, [0, 0.887 * h, z + s * 0.033], [w * 0.82, 0.027 * h, 0.01])
    b.box(0x313442, [0, 0.298, s * l * 0.5], [w * 0.92, 0.122, 0.11])
    b.box(0xffae28, [0, 0.526, s * (l * 0.5 + 0.02)], [0.39, 0.118, 0.043])
    if (tram) {
      b.box(0xffbc22, [0, 1.177, s * (l * 0.5 + 0.024)], [w * 0.922, 0.068, 0.024])
      b.box(0x1e2943, [0, 1.792, z + s * 0.037], [0.041, 0.773, 0.03])
      b.box(0x26485a, [0, 1.994, z + s * 0.049], [0.53, 0.237, 0.018])
      for (const [u, v, w, h] of [
        [-0.065, 0.062, 0.1, 0.029],
        [-0.065, -0.062, 0.1, 0.029],
        [-0.113, 0, 0.03, 0.151],
        [-0.017, 0, 0.03, 0.151],
        [0.089, 0, 0.03, 0.151],
        [0.064, 0.051, 0.041, 0.023],
      ])
        b.box(0xffc644, [s * u, 1.994 + v, z + s * 0.065], [w, h, 0.016])
    }
    const n = tram ? 7 : 2
    for (let k = 0; k < n; k++) {
      const d = tram ? 0.825 : 0.944,
        p = (k - (n - 1) / 2) * d - (tram ? 0 : 0.12)
      b.box(0x1c2f48, [s * (w * 0.5 + 0.027), 0.764 * h, p], [0.043, 0.324 * h, d * 0.926])
      b.box(0x486684, [s * (w * 0.5 + 0.052), 0.798 * h, p], [0.012, 0.227 * h, d * 0.861])
      b.box(0x9cbdda, [s * (w * 0.5 + 0.061), 0.884 * h, p], [0.01, 0.033 * h, d * 0.84])
    }
    b.box(0xffb921, [s * (w * 0.5 + 0.01), 0.514 * h, 0], [0.025, 0.049, l * 0.92])
    for (const j of [-1, 1]) {
      const z = j * l * 0.328
      const tire = new T.Group()
      tire.position.set(s * (w / 2 - 0.05), 0.262, z)
      group.add(tire)
      for (const [d, off, col] of [
        [0.25, 0, 0x231e2b],
        [0.142, s * 0.088, 0xc3bbc5],
        [0.057, s * 0.106, 0x52667d],
      ]) {
        mesh(
          tire,
          new T.CylinderGeometry(d, d, d > 0.2 ? 0.146 : 0.032, 20),
          diffuse(col),
          off,
          0,
          0,
        ).rotation.z = Math.PI / 2
      }
      block(tire, [s * 0.11, 0.091, 0], [0.014, 0.045, 0.033], 0x384759)
      wheels.push(tire)
      mesh(
        group,
        new T.SphereGeometry(tram ? 0.119 : 0.083, 12, 8),
        new T.MeshBasicMaterial({ color: j < 0 ? 0xff4b26 : 0xfff8ac }),
        s * w * 0.358,
        tram ? 0.804 : 0.548,
        j * l * 0.5,
      )
    }
  }
  b.finish()
  ao(group, 0, 0.022, 0, w * 1.42, l * 1.29, 0.82)
  const roof = 0.981 * h + 0.0615
  function pose(x, z, dir = 1) {
    group.position.set(x, 0, z)
    group.rotation.y = dir === 1 ? 0 : Math.PI
    for (const tire of wheels) tire.rotation.x = (z * dir) / 0.25
  }
  return { pose, group, roof }
}
