import * as T from 'three'
import { V, C, canvas, texture, mesh, block, batch, diffuse, ao, rng } from './stage.mjs'

// A walkable plaza. All paving follows the ground plane. The building pattern repeats
// in world units so that the brick courses agree on adjacent faces.
export function tiles(seed, stone = false) {
  const r = rng(seed),
    a = canvas(1024),
    c = a.getContext('2d')
  c.fillStyle = stone ? '#b4836d' : '#ebc4a4'
  c.fillRect(0, 0, 1024, 1024)
  const brick = (x, y, w, h) => {
    const k = r() * 21
    c.fillStyle = stone
      ? 'hsl(' + (10 + r() * 11) + ' 48% ' + (43 + k) + '%)'
      : 'hsl(' + (6 + r() * 11) + ' 55% ' + (39 + k * 0.64) + '%)'
    c.fillRect(x + 1.6, y + 1.6, w - 3.2, h - 3.2)
    c.fillStyle = '#ffedcd54'
    c.fillRect(x + 1.7, y + 1.6, w - 4, 2)
    c.fillRect(x + 1.7, y + 1.6, 1.3, h - 2.7)
    c.fillStyle = '#43172b55'
    c.fillRect(x + 3, y + h - 4.1, w - 5, 2.7)
    for (let i = 0; i < 17; i++) {
      c.fillStyle = r() < 0.5 ? '#4f2a2433' : '#ffe6c321'
      c.fillRect(x + 3 + r() * (w - 5), y + 3 + r() * (h - 5), r() * 5, 1.7)
    }
  }
  if (stone) {
    for (let i = -4; i < 33; i++)
      for (let j = -4; j < 33; j++) {
        if ((i + j + 80) % 4 === 0) brick(i * 32, j * 32, 64, 32)
        if ((i + j + 80) % 4 === 2) brick(i * 32, j * 32, 32, 64)
      }
  } else
    for (let j = 0; j < 32; j++)
      for (let i = -1; i < 16; i++) brick((i + (j % 2) * 0.5) * 64, j * 32, 64, 32)
  const t = texture(a)
  t.wrapS = t.wrapT = T.RepeatWrapping
  t.anisotropy = 8
  return t
}
function sky(scene) {
  const a = canvas(1280),
    c = a.getContext('2d'),
    r = rng(690)
  const g = c.createLinearGradient(0, 0, 0, 643)
  for (const [x, v] of [
    [0, '#ef9998'],
    [0.28, '#ffd3a0'],
    [0.67, '#fff0ad'],
    [1, '#ffb981'],
  ])
    g.addColorStop(x, v)
  c.fillStyle = g
  c.fillRect(0, 0, 1280, 1280)
  c.filter = 'blur(8px)'
  for (let j = 0; j < 8; j++) {
    const x = r() * 1480 - 90,
      y = 36 + r() * 308
    for (let i = 0; i < 12; i++) {
      c.fillStyle = i < 3 ? '#ee8d7f0a' : '#ffeccc33'
      c.beginPath()
      c.ellipse(x + r() * 230, y + r() * 66, 80 + r() * 130, 25 + r() * 67, 0, 0, 7)
      c.fill()
    }
  }
  c.filter = 'none'
  const haze = c.createRadialGradient(736, 342, 22, 736, 342, 431)
  haze.addColorStop(0, '#fffde1')
  haze.addColorStop(0.33, '#fff6bbdb')
  haze.addColorStop(1, '#ffdd9a00')
  c.fillStyle = haze
  c.fillRect(0, 0, 1280, 1280)
  scene.background = texture(a)
}
export function buildings(scene, seed, avenue = false) {
  const b = batch(scene),
    r = rng(seed),
    map = tiles(seed + 1)
  const trim = 0xffedd5,
    glass = 0x394358
  function facade(x, z, yaw, w, count, index) {
    const h = 2.72 + 2.42 * count,
      brick = index % 4 !== 1,
      step = w / 3
    const bodyMap = brick ? map.clone() : null
    if (brick) {
      bodyMap.repeat.set(w / 4.29, h / 4.29)
      bodyMap.needsUpdate = true
    }
    const wall = block(
      scene,
      [x - 2.575 * Math.sin(yaw), h * 0.5, z - 2.575 * Math.cos(yaw)],
      [w, h, 5.15],
      diffuse([0xe1b4a1, 0xffdaae, 0xffe9de, 0xd18d81, 0xffd1ab][index % 5], bodyMap),
    )
    wall.rotation.y = yaw
    function box(col, u, v, d, width, height, depth, tilt = 0) {
      b.box(
        col,
        [x + Math.cos(yaw) * u + Math.sin(yaw) * d, v, z - Math.sin(yaw) * u + Math.cos(yaw) * d],
        [width, height, depth],
        [tilt, yaw, 0],
      )
    }
    box(0x875648, 0, 0.205, 0.031, w, 0.41, 0.13)
    box(trim, 0, 2.63, 0.085, w, 0.127, 0.21)
    box(trim, 0, h - 0.065, 0.094, w + 0.14, 0.175, 0.28)
    box(0x553841, 0, h + 0.16, -2.53, w + 0.05, 0.34, 5.37)
    for (let j of [-1, 1]) {
      box(trim, j * (w * 0.5 - 0.091), h / 2, 0.061, 0.14, h, 0.11)
      for (let y = 0.4; y < h - 0.32; y += 0.42)
        box(trim, j * (w * 0.5 - 0.121), y, 0.093, 0.198, 0.098, 0.091)
    }
    if (index % 2) {
      for (let j = 0; j < 6; j++) {
        box(0xb75638, 0, h + 0.31 + j * 0.293, -2.6, w - ((j + 1) * w) / 7, 0.32, 5.11)
        box(trim, 0, h + 0.495 + j * 0.293, 0.051, w - ((j + 1) * w) / 7 + 0.22, 0.094, 0.17)
      }
      box(glass, 0, h + 0.947, 0.048, 0.566, 0.773, 0.124)
      box(trim, 0, h + 0.947, 0.129, 0.054, 0.78, 0.062)
      box(trim, 0, h + 0.95, 0.131, 0.58, 0.048, 0.06)
    }
    box(0x915148, w * 0.31, h + 0.719, -2.27, 0.41, 1.51, 0.51)
    for (let i = 0; i < count; i++)
      for (let j = -1; j < 2; j++) {
        const u = step * j,
          y = 3.82 + 2.41 * i,
          col = r() < 0.23 ? 0xd5935b : glass
        box(trim, u, y, 0.045, 1.013, 1.678, 0.12)
        box(col, u, y, 0.108, 0.869, 1.525, 0.042)
        box(0x576581, u, y + 0.394, 0.134, 0.817, 0.662, 0.02)
        box(trim, u, y, 0.15, 0.046, 1.538, 0.049)
        for (let dy of [-0.333, 0.312]) box(trim, u, y + dy, 0.155, 0.86, 0.044, 0.052)
        box(trim, u, y - 0.83, 0.143, 1.14, 0.107, 0.323)
        if (i === 0 && j !== 0 && index % 3 === 0) {
          box(0x3e5024, u, y - 0.58, 0.244, 0.98, 0.194, 0.28)
          for (let n = 0; n < 6; n++)
            box(
              n % 2 ? 0xf96145 : 0xffae78,
              u - 0.427 + 0.16 * n,
              y - 0.47 + r() * 0.061,
              0.315,
              0.112,
              0.117,
              0.086,
            )
        }
      }
    for (const s of [-1, 1]) {
      box(0x2e3442, s * step, 1.25, 0.051, step * 0.83, 1.88, 0.12)
      for (let k = 0; k < 4; k++)
        box(0x71819b, s * step - step * 0.32 + k * step * 0.212, 1.495, 0.129, 0.064, 1.212, 0.03)
      box(0x8c4a2d, s * step, 0.59, 0.131, step * 0.843, 0.106, 0.1)
      box(0xffc55b, s * step, 1.97, 0.13, step * 0.823, 0.065, 0.09)
    }
    box(index % 2 ? 0x2a565c : 0x455139, 0, 1.15, 0.048, 1.19, 2.295, 0.111)
    box(0x28354d, 0, 1.5, 0.12, 0.89, 1.22, 0.037)
    box(0xd09752, 0.387, 1, 0.153, 0.064, 0.186, 0.099)
    box(0xfcdbbe, 0, 0.084, 0.259, 1.47, 0.168, 0.521)
    for (let k = 0; k < 18; k++) {
      const col = k % 2 ? 0xffe6c6 : [0x1d7587, 0x353775, 0x9d3e2e, 0xce5928][index % 4]
      const u = ((k - 8.5) * w) / 19
      const center = [
        x + Math.cos(yaw) * u + 0.389 * Math.sin(yaw),
        2.29,
        z - Math.sin(yaw) * u + 0.389 * Math.cos(yaw),
      ]
      b.box(
        col,
        center,
        [w / 19 + 0.003, 0.066, 0.969],
        yaw ? [0, yaw, Math.sin(yaw) * -0.41] : [0.41, 0, 0],
      )
      box(col, u, 2.025, 0.819, w / 19 + 0.003, 0.172, 0.051)
    }
  }
  if (avenue) {
    for (const sign of [-1, 1]) {
      for (let i = -7; i <= 4; i++) {
        const id = i + 8 + (sign > 0 ? 2 : 0)
        facade(sign * (6.82 + (id % 3) * .28), 5.7 * i, -sign * Math.PI / 2,
          5.7, [2,3,2,1,2][id % 5], id)
      }
    }
    for (let k = -1; k <= 1; k++) facade(5.5 * k, -43, 0, 5.5, 2 + (k === 0 ? 1 : 0), k + 5)
    return b.finish(false, true)
  }
  for (const s of [-1, 1]) {
    for (let i = 0; i < 6; i++)
      facade(
        s * 6.82,
        i === 0 ? 2.54 : -1.683 - i * 5.7,
        (-s * Math.PI) / 2,
        5.7,
        [2, 3, 2, 2, 3, 2][i],
        i + (s === 1 ? 2 : 0),
      )
    facade(s * 5.61, -14.5, 0, 5.29, 2, s === 1 ? 3 : 2)
    facade(s * 5.25, -21, 0, 5.35, 2, s === 1 ? 2 : 4)
  }
  facade(-1.07, -41, 0, 8.48, 1, 1)
  return b.finish(false, true)
}
function plants(scene, seed) {
  const r = rng(seed),
    b = batch(scene)
  for (let s of [-1, 1])
    for (let i = 0; i < 7; i++) {
      const x = s * (i > 1 ? 3.21 : 4.47),
        z = -3.8 * i - 1.43,
        h = 3.41 + r() * 0.3
      b.box(0x744126, [x, h * 0.42, z], [0.132, 0.84 * h, 0.14], [0, 0.8, 0], 0.47)
      b.box(0x65604f, [x, 0.04, z], [1.121, 0.08, 1.12])
      b.box(0x473b31, [x, 0.081, z], [0.937, 0.017, 0.925])
      for (const sign of [-1, 1])
        b.box(0x754028, [x + sign * 0.316, h * 0.717, z], [0.113, 1.36, 0.1], [0, 0, -0.51 * sign])
      for (let k = 0; k < 73; k++) {
        const ang = k * 2.39,
          y = r() * 2 - 1,
          q = Math.sqrt(1 - y * y) * (0.36 + r() * 0.52),
          rad = 0.3 + r() * 0.278
        const col = C(0x356320)
          .lerp(C(0xa6c843), 0.5 + 0.45 * y)
          .multiplyScalar(0.64 + 0.46 * r())
        b.rock(
          col,
          [x + q * Math.cos(ang), h + y * 0.86, z + q * Math.sin(ang)],
          [rad, rad * 1.14, rad],
          [r(), r(), r()],
          0.39,
        )
      }
      ao(scene, x, 0.093, z, 0.91, 0.86)
    }
  return b.finish()
}
function lanterns(scene) {
  for (const s of [-1, 1])
    for (let i = 0; i < 4; i++) {
      const x = s * 3.65,
        z = -1.52 - i * 5.8
      const metal = diffuse(0x28323c)
      for (const [y, bottom, top, h] of [
        [1.47, 0.043, 0.027, 2.93],
        [0.26, 0.092, 0.064, 0.52],
        [2.99, 0.062, 0.197, 0.133],
        [3.56, 0.28, 0.044, 0.174],
      ]) {
        mesh(scene, new T.CylinderGeometry(top, bottom, h, 8), metal, x, y, z)
      }
      mesh(
        scene,
        new T.CylinderGeometry(0.179, 0.093, 0.398, 6),
        new T.MeshBasicMaterial({ color: 0xffefa0 }),
        x,
        3.257,
        z,
      )
      for (let j = 0; j < 4; j++)
        block(
          scene,
          [x + 0.106 * Math.sin((j * Math.PI) / 2), 3.256, z + 0.106 * Math.cos((j * Math.PI) / 2)],
          [0.024, 0.428, 0.02],
          0x293342,
        )
      ao(scene, x, 0, z, 0.61, 0.47)
    }
}
export function square(st, seed = 293) {
  const { scene, key, fill } = st
  sky(scene)
  const t = tiles(seed, true)
  t.repeat.set(17, 17)
  const p = mesh(scene, new T.PlaneGeometry(65, 65), diffuse(0xf7ddcd, t), 0, 0, -9, false, true)
  p.rotation.x = -Math.PI * 0.5
  scene.fog.color.set(0xffd799)
  scene.fog.density = 0.0158
  key.position.set(5.2, 7.1, -10.5)
  key.intensity = 6.42
  key.color.set(0xffd9a1)
  Object.assign(key.shadow.camera, { left: -10, right: 10, bottom: -9, top: 11, far: 41 })
  key.shadow.camera.updateProjectionMatrix()
  key.shadow.radius = 3.8
  fill.intensity = 1.28
  fill.color.set(0xe4c6ff)
  fill.groundColor.set(0xf992a7)
  const rim = new T.DirectionalLight(0xffe3c9, 1.19)
  rim.position.set(-2.87, 4, 2)
  scene.add(rim)
  buildings(scene, seed)
  plants(scene, seed + 7)
  lanterns(scene)
  // Two rails and a flangeway each. A vehicle runs on the same centreline.
  const tracks = batch(scene)
  for (const z of [-3.775, -2.635]) {
    tracks.box(0x432831, [0, 0.004, z], [15, 0.008, 0.103])
    tracks.box(0xcea489, [0, 0.012, z + 0.018], [15, 0.01, 0.046])
  }
  tracks.finish(false, true)
}

export function tram(scene) {
  const group = new T.Group()
  scene.add(group)
  const b = batch(group),
    teal = 0x18788a,
    cream = 0xffe6bc
  block(group, [0, 1.35, 0], [6.26, 2.14, 1.95], teal, 0.122)
  block(group, [0, 1.691, 0], [6.273, 1.357, 1.96], cream, 0.106)
  block(group, [0, 2.425, 0], [6.38, 0.171, 2.08], 0x38313d, 0.08)
  block(group, [0, 2.557, 0], [3.16, 0.19, 1.436], 0x7d6670, 0.044)
  b.box(0x1e1b21, [0, 0.314, 0], [5.396, 0.192, 1.31])
  for (const j of [-1, 1]) {
    b.box(0x344351, [j * 3.149, 1.77, 0], [0.054, 0.912, 1.566])
    b.box(cream, [j * 3.18, 1.77, 0], [0.045, 0.94, 0.06])
    b.box(0x382f37, [j * 3.152, 0.453, 0], [0.147, 0.172, 1.94])
    b.box(0xffbf43, [0.02, 0.872, j * 0.98], [6.089, 0.041, 0.018])
    for (let k = 0; k < 8; k++) {
      const x = (k - 3.5) * 0.732
      b.box(0x292f3b, [x, 1.775, j * 0.995], [0.676, 0.94, 0.038])
      b.box(0x556277, [x, 1.783, j * 1.015], [0.614, 0.86, 0.021])
      b.box(0xa6a0a9, [x, 2.062, j * 1.027], [0.615, 0.196, 0.016])
      b.box(0x936b64, [x, 1.464, j * 1.031], [0.487, 0.145, 0.022])
      if (k % 2 === 0) b.rock(0x292432, [x, 1.723, j * 1.052], [0.133, 0.15, 0.019])
    }
    for (const sign of [-1, 1]) {
      b.box(0x3e3134, [j * 1.44, 0.826, sign * 0.994], [0.082, 1.093, 0.052])
      mesh(
        group,
        new T.SphereGeometry(0.118, 16, 12),
        new T.MeshBasicMaterial({ color: 0xfffaca }),
        3.116 * j,
        0.856,
        0.646 * sign,
      )
      for (let k of [-1, 1]) {
        mesh(
          group,
          new T.CylinderGeometry(0.235, 0.235, 0.189, 24),
          diffuse(0x28252c),
          j * 1.997 + k * 0.306,
          0.248,
          0.578 * sign,
        ).rotation.x = Math.PI / 2
      }
    }
    b.box(0x382c3b, [j * 0.5, 2.946, 0], [1.194, 0.058, 0.081], [0, 0, 0.53 * j])
    b.box(0x382c3b, [j * 0.5, 3.535, 0], [1.194, 0.058, 0.081], [0, 0, -0.53 * j])
  }
  b.box(0x25212b, [0, 3.842, 0], [0.142, 0.057, 1.04])
  b.finish()
  ao(group, 0, 0.019, 0, 8.07, 2.94, 0.76)
  block(scene, [0, 3.89, -3.205], [24, 0.013, 0.012], 0x3f3345)
  group.position.set(-11, 0, -3.205)
  return group
}
