import * as T from 'three'
import { V, canvas, texture, mesh, block, diffuse, ao, rng } from './stage.mjs'
import { trace } from './motion.mjs'

// A single local space for the paper texture, tip, lead axis, hand and audit.
export function easel(scene, x = 0.36, y = 1.09, z = 0, size = 0.78) {
  const group = new T.Group()
  scene.add(group)
  group.position.set(x, y, z)
  for (let j of [-1, 1]) {
    const foot = block(group, [0.287 * j, -0.352, -0.071], [0.063, 1.495, 0.069], 0xa86831, 0.007)
    foot.rotation.z = j * 0.129
    ao(group, j * 0.381, -y, -0.071, 0.39, 0.255)
  }
  const back = block(group, [0, -0.38, -0.365], [0.068, 1.51, 0.068], 0x75401b, 0.007)
  back.rotation.x = 0.417
  block(group, [0, 0.019, -0.094], [0.096, 1.26, 0.072], 0x915124, 0.009)
  block(group, [0, 0, -0.036], [0.895, 0.906, 0.058], 0xbb7534, 0.009)
  block(group, [0, -0.423, 0.023], [0.98, 0.058, 0.154], 0x773817, 0.009)
  block(group, [0, -0.392, 0.023], [0.994, 0.018, 0.155], 0xe8a25c, 0.004)
  for (let j of [-1, 1]) {
    block(group, [0.423 * j, 0, -0.004], [0.043, 0.832, 0.015], 0x9c5e22, 0.003)
    for (let k of [-1, 1])
      mesh(group, new T.SphereGeometry(0.012, 10, 8), diffuse(0x753714), 0.421 * j, 0.34 * k, 0.003)
  }
  block(group, [0, 0.4, 0.013], [0.189, 0.085, 0.043], 0x343338, 0.008)
  block(group, [0, 0.431, 0.031], [0.134, 0.034, 0.056], 0xa8895a, 0.006)
  const plate = canvas(1024),
    p = plate.getContext('2d'),
    r = rng(507),
    sheet = canvas(1024),
    c = sheet.getContext('2d')
  const g = p.createLinearGradient(0, 0, 500, 1024)
  g.addColorStop(0, '#e6c79c')
  g.addColorStop(0.21, '#fff0c8')
  g.addColorStop(0.8, '#ffecbe')
  g.addColorStop(1, '#e2bc84')
  p.fillStyle = g
  p.fillRect(0, 0, 1024, 1024)
  for (let i = 0; i < 9800; i++) {
    p.fillStyle = r() < 0.5 ? '#8f5d2316' : '#fff9df77'
    p.fillRect(r() * 1024, r() * 1024, r() * 3.5, 1.6)
  }
  const map = texture(sheet, true),
    paper = mesh(group, new T.PlaneGeometry(size, size), diffuse(0xffffff, map), 0, 0, 0, false, true)
  const point = (u, v, d = 0) => paper.localToWorld(V((u - 0.5) * size, (0.5 - v) * size, d))
  function write(paths, fraction, opacity = 1) {
    const stroke = trace(paths, fraction, 0.05)
    c.drawImage(plate, 0, 0)
    c.lineJoin = c.lineCap = 'round'
    c.globalAlpha = opacity
    c.beginPath()
    let last
    if (fraction > 0) {
      for (const segment of stroke.ink) {
        c.moveTo(...segment[0].map((v) => v * 1024))
        for (const a of segment.slice(1)) {
          last = a.map((v) => v * 1024)
          c.lineTo(...last)
        }
      }
      c.strokeStyle = '#81533166'
      c.lineWidth = 18
      c.stroke()
      c.strokeStyle = '#392929'
      c.lineWidth = 11
      c.stroke()
    }
    c.globalAlpha = 1
    map.needsUpdate = true
    return {
      tip: point(...stroke.tip, stroke.z * size),
      mark: last ? point(...last.map((v) => v / 1024)) : null,
      touch: stroke.contact,
    }
  }
  return { group, point, paper, write }
}
export function pencil(scene) {
  const tool = new T.Group()
  scene.add(tool)
  function segment(start, end, r0, r1, color, n = 8) {
    const p = mesh(
      tool,
      new T.CylinderGeometry(r1, r0, end - start, n),
      diffuse(color),
      (start + end) * 0.5,
    )
    p.rotation.z = -Math.PI * 0.5
    return p
  }
  segment(0, 0.027, 0, 0.009, 0x231e21)
  segment(0.027, 0.103, 0.009, 0.029, 0xecc087)
  segment(0.103, 0.415, 0.029, 0.029, 0xf5a51b)
  segment(0.415, 0.475, 0.031, 0.031, 0xc0ad8e, 14)
  for (let i = 0; i < 3; i++) segment(0.423 + 0.017 * i, 0.43 + 0.017 * i, 0.032, 0.032, 0x655343, 14)
  segment(0.475, 0.515, 0.029, 0.029, 0xec6661, 12)
  const grip = 0.255
  const fist = mesh(tool, new T.SphereGeometry(0.041, 22, 12), diffuse(0x261915), grip)
  function place(tip, axis) {
    tool.position.copy(tip)
    tool.quaternion.setFromUnitVectors(V(1, 0, 0), axis.clone().normalize())
    tool.updateMatrixWorld()
    return {
      tip: tool.localToWorld(V()),
      grip: tool.localToWorld(V(grip, 0, 0)),
      tail: tool.localToWorld(V(0.515, 0, 0)),
    }
  }
  function held(wrist, axis) {
    return place(wrist.clone().addScaledVector(axis.clone().normalize(), -grip), axis)
  }
  // Choose the intersection of the grip sphere and character plane, with the point on the sheet.
  function writeAt(tip, handZ, slope) {
    const dz = handZ - tip.z
    if (Math.abs(dz) >= grip) throw Error('Grip cannot reach paper')
    const dx = Math.sqrt((grip ** 2 - dz ** 2) / (1 + slope ** 2))
    return place(tip, V(-dx, dx * slope, dz))
  }
  return { tool, place, held, writeAt, grip }
}
export function starPath(n = 5, r = 0.292) {
  return Array.from({ length: 2 * n + 1 }, (_, i) => {
    const a = (i * Math.PI) / n,
      s = r * (i % 2 ? 0.484 : 1)
    return [0.5 + Math.sin(a) * s, 0.5 - Math.cos(a) * s]
  })
}
export function star(scene, points, size = 0.78) {
  const s = new T.Shape(
    points.slice(0, -1).map(([x, y]) => new T.Vector2((x - 0.5) * size, (0.5 - y) * size)),
  )
  const group = new T.Group()
  scene.add(group)
  const edge = new T.MeshStandardMaterial({
    color: 0xe69715,
    roughness: 0.55,
    metalness: 0.22,
    emissive: 0xff770c,
    emissiveIntensity: 0.3,
  })
  const face = new T.MeshStandardMaterial({
    color: 0xffda54,
    roughness: 0.34,
    emissive: 0xffc539,
    emissiveIntensity: 0.6,
  })
  const solid = mesh(
    group,
    new T.ExtrudeGeometry(s, {
      depth: 0.057,
      bevelEnabled: true,
      bevelSegments: 3,
      bevelThickness: 0.012,
      bevelSize: 0.013,
    }),
    [face, edge],
  )
  const glow = new T.PointLight(0xffad43, 0, 2.4, 1.65)
  scene.add(glow)
  const halo = canvas(256),
    c = halo.getContext('2d'),
    grad = c.createRadialGradient(128, 128, 0, 128, 128, 128)
  for (let [k, u] of [
    [0, 1],
    [0.21, 0.57],
    [0.5, 0.14],
    [1, 0],
  ])
    grad.addColorStop(k, 'rgba(255,157,48,' + u + ')')
  c.fillStyle = grad
  c.fillRect(0, 0, 256, 256)
  const aura = new T.Sprite(
    new T.SpriteMaterial({
      map: texture(halo),
      blending: T.AdditiveBlending,
      transparent: true,
      depthWrite: false,
      opacity: 0,
    }),
  )
  scene.add(aura)
  function pose(pos, turn, roll, weight, power) {
    group.visible = weight > 0
    group.scale.setScalar(Math.max(weight, 0.0001))
    group.position.copy(pos)
    group.rotation.set(0.08 * turn, turn, roll)
    face.emissiveIntensity = 0.44 + 0.6 * power
    glow.position.copy(pos).add(V(0, 0, 0.215))
    glow.intensity = power * 1.12
    aura.position.copy(pos).add(V(0, 0, 0.27))
    aura.material.opacity = 0.63 * power
    aura.scale.setScalar(1.54)
  }
  return { group, solid, pose, glow }
}
