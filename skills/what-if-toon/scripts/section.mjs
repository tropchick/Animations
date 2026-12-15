import * as T from 'three'
import { V, canvas, texture, mesh, block, diffuse, ao, rng } from './stage.mjs'

// A real alpha-tested wall. Both lighting passes see the same opening.
// Supply a painted canvas, a world-space wall size, and a local cutout in metres.
export function section(scene, art, center, w, h) {
  const frame = canvas(art.width, art.height),
    c = frame.getContext('2d')
  const map = texture(frame, true),
    m = diffuse(0xffffff, map)
  m.alphaTest = 0.5
  const wall = mesh(scene, new T.PlaneGeometry(w, h), m, ...center)
  let old = ''
  function open(x, y, width, height, radius, strength) {
    const tag = [x, y, width, height, radius, strength].join('/')
    if (tag === old) return
    old = tag
    c.drawImage(art, 0, 0)
    if (strength <= 0) return void (map.needsUpdate = true)
    c.save()
    c.translate(frame.width / 2, frame.height / 2)
    c.scale(frame.width / w, -frame.height / h)
    c.translate(x, y)
    c.beginPath()
    c.roundRect(
      (-width * strength) / 2,
      (-height * strength) / 2,
      width * strength,
      height * strength,
      Math.min(radius, width / 2, height / 2) * strength,
    )
    c.globalCompositeOperation = 'destination-out'
    c.fill()
    c.globalCompositeOperation = 'source-over'
    c.lineJoin = 'round'
    for (const [color, s] of [
      ['#17c4eb5f', 0.067],
      ['#32eaff', 0.021],
      ['#e1fff7', 0.009],
    ]) {
      c.strokeStyle = color
      c.lineWidth = s * strength
      c.stroke()
    }
    c.restore()
    map.needsUpdate = true
  }
  return { wall, open }
}
// Intersect the ray through the hidden object with the actor's drawing plane.
export function aim(camera, target, frontZ) {
  const p = camera.position,
    q = target.clone().sub(p)
  if (Math.abs(q.z) < 1e-8) throw Error('Ray parallel to actor')
  const k = (frontZ - p.z) / q.z
  if (k <= 0 || k >= 1) throw Error('Expected actor between camera and target')
  return p.clone().addScaledVector(q, k)
}
export function hut(scene) {
  const r = rng(928),
    art = canvas(1280, 1536),
    c = art.getContext('2d')
  for (let j = 0; j < 14; j++) {
    const y = 110 * j
    const g = c.createLinearGradient(0, y, 0, y + 110)
    g.addColorStop(0, '#614024')
    g.addColorStop(0.08, '#a46737')
    g.addColorStop(0.88, '#b67b43')
    g.addColorStop(0.95, '#c38446')
    g.addColorStop(1, '#56341c')
    c.fillStyle = g
    c.fillRect(0, y, 1280, 110)
    for (let k = 0; k < 57; k++) {
      c.fillStyle = k % 2 ? '#fabe780d' : '#3e2b1615'
      c.fillRect(1280 * r(), y + 10 + r() * 88, 30 + r() * 270, 1.3 + r() * 2)
    }
    for (const x of [98, 387, 1187]) {
      c.fillStyle = '#422813'
      c.beginPath()
      c.arc(x, y + 54, 5.2, 0, 7)
      c.fill()
      c.fillStyle = '#e3b57d'
      c.fillRect(x - 2, y + 49, 4, 2)
    }
  }
  const panel = section(scene, art, [-0.93, 1.19, 0], 1.96, 2.34)
  for (const x of [-1.87, 0.036]) {
    block(scene, [x, 1.197, 0.01], [0.101, 2.395, 0.119], 0x70381c, 0.007)
    block(scene, [x, 0.14, 0.012], [0.165, 0.25, 0.155], 0x3e3130, 0.013)
    ao(scene, x, 0, 0, 0.62, 0.44)
  }
  block(scene, [-0.93, 0.041, -0.5], [1.94, 0.082, 1.18], 0x834920, 0.009)
  ao(scene, -0.91, 0, 0.04, 3.83, 0.56)
  block(scene, [-0.93, 1.17, -0.87], [1.95, 2.31, 0.065], 0x775031)
  block(scene, [-0.027, 1.16, -0.475], [0.11, 2.3, 0.89], 0x6a4621)
  block(scene, [-1.82, 1.16, -0.475], [0.09, 2.3, 0.89], 0x674720)
  block(scene, [-0.91, 2.337, -0.464], [2.28, 0.116, 1.44], 0x6c4525, 0.01)
  block(scene, [-0.91, 2.43, -0.46], [2.31, 0.12, 1.46], 0x2d2927, 0.013)
  for (const x of [-1.73, -1.23, -0.68, -0.13])
    block(scene, [x, 2.263, -0.435], [0.098, 0.124, 1.365], 0x663617, 0.006)
  for (let i = 0; i < 4; i++)
    block(scene, [-0.57, 2.09 - i * 0.071, 0.058], [0.53, 0.042, 0.082], 0x473329, 0.005).rotation.x = 0.31
  for (let j of [-1, 1])
    block(scene, [-0.57 + j * 0.285, 1.996, 0.054], [0.048, 0.32, 0.073], 0x603417, 0.004)
  block(scene, [-0.97, 0.627, -0.441], [1.84, 0.092, 0.85], 0x91542b)
  block(scene, [-0.97, 1.675, -0.441], [1.84, 0.078, 0.85], 0x81532a)
  for (let j = 0; j < 9; j++)
    block(scene, [-1.734 + j * 0.197, 1.14, -0.793], [0.192, 0.98, 0.038], j % 2 ? 0x91562b : 0x9c5c2c)
  for (let j = 0; j < 2; j++) {
    const x = -1.24 + 0.124 * j
    mesh(scene, new T.CylinderGeometry(0.036, 0.036, 1.22, 12), diffuse(0x664028), x, 1.21, -0.66)
    for (let y of [0.81, 1.47])
      mesh(scene, new T.CylinderGeometry(0.045, 0.045, 0.053, 12), diffuse(0xbf7836), x, y, -0.66)
  }
  for (let i = 0; i < 4; i++)
    block(scene, [-1.94, 0.04 + 0.15 * i, 0.026], [0.72, 0.143, 0.31], 0xc29d71, 0.012)
  block(scene, [-0.54, 1.57, -0.411], [0.013, 0.32, 0.013], 0x251c1b)
  mesh(scene, new T.CylinderGeometry(0.036, 0.102, 0.069, 14), diffuse(0x684031), -0.54, 1.437, -0.411)
  mesh(
    scene,
    new T.SphereGeometry(0.041, 16, 10),
    new T.MeshBasicMaterial({ color: 0xfff6b2 }),
    -0.54,
    1.389,
    -0.411,
    false,
    false,
  )
  const a = canvas(128),
    ctx = a.getContext('2d'),
    g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
  g.addColorStop(0, '#ffb643c9')
  g.addColorStop(0.24, '#fe852e7f')
  g.addColorStop(1, '#ff752300')
  ctx.fillStyle = g
  ctx.fillRect(0, 0, 128, 128)
  const light = new T.Sprite(
    new T.SpriteMaterial({
      map: texture(a),
      transparent: true,
      blending: T.AdditiveBlending,
      depthWrite: false,
    }),
  )
  light.position.set(-0.54, 1.39, -0.349)
  light.scale.setScalar(0.68)
  scene.add(light)
  const lamp = new T.PointLight(0xffbb60, 0, 1.03, 1.5)
  scene.add(lamp)
  lamp.position.set(-0.54, 1.358, -0.286)
  function reveal(u) {
    panel.open(0.266, -0.064, 1.204, 1.061, 0.124, u)
    lamp.intensity = 0.76 * u
  }
  return { reveal, wall: panel.wall }
}
export function kickball(scene, radius = 0.111) {
  const a = canvas(512, 256),
    c = a.getContext('2d')
  c.fillStyle = '#f13726'
  c.fillRect(0, 0, 512, 256)
  for (const x of [16, 187, 358]) {
    c.fillStyle = '#fff0bb'
    c.fillRect(x, 0, 19, 256)
    c.fillStyle = '#a92418'
    c.fillRect(x + 19, 0, 4, 256)
  }
  const map = texture(a)
  const ball = mesh(
    scene,
    new T.SphereGeometry(radius, 36, 22),
    new T.MeshLambertMaterial({ map, emissiveMap: map, emissive: 0xffffff, emissiveIntensity: 0.23 }),
  )
  const shade = ao(scene, 0, 0.674, -0.201, 0.33, 0.15, 0.68)
  function move(x, angle) {
    shade.position.x = x
    ball.position.set(x, 0.674 + radius, -0.201)
    ball.rotation.set(0.21, 0.17, angle, 'ZXY')
  }
  return { ball, move, radius }
}

export function kitten(scene, x = -0.927, z = -0.201) {
  const a = canvas(800),
    c = a.getContext('2d'),
    map = texture(a, true)
  const m = new T.MeshLambertMaterial({
    map,
    alphaTest: 0.47,
    emissiveMap: map,
    emissive: 0xffffff,
    emissiveIntensity: 0.39,
  })
  const cat = mesh(scene, new T.PlaneGeometry(1, 1), m, x, 0.974, z)
  ao(scene, x, 0.675, z, 0.51, 0.168, 0.63)
  const ink = '#39222a',
    orange = '#ed8a35',
    cream = '#ffedbd'
  function dot(x, y, w, h, fill, k = 0) {
    c.beginPath()
    c.ellipse(x, y, w, h, 0, 0, 7)
    c.fillStyle = fill
    c.fill()
    if (k) {
      c.strokeStyle = ink
      c.lineWidth = k
      c.stroke()
    }
  }
  function draw(d, fill, k = 5, col = ink) {
    const p = new Path2D(d)
    if (fill) {
      c.fillStyle = fill
      c.fill(p)
    }
    if (k) {
      c.strokeStyle = col
      c.lineWidth = k
      c.stroke(p)
    }
  }
  function pose(paw, tilt, blink, t) {
    c.setTransform(1, 0, 0, 1, 0, 0)
    c.clearRect(0, 0, 800, 800)
    c.setTransform(800, 0, 0, -800, 400, 640)
    c.lineCap = c.lineJoin = 'round'
    c.save()
    c.scale(1 / 496, -1 / 496)
    const tail = 'M-50 -43 Q-136 -16 -114 -108 Q-105 -136 ' + (-152 + 21 * Math.sin(t * 5)) + ' -141'
    draw(tail, null, 33)
    draw(tail, null, 23, orange)
    dot(-5, -66, 78, 62, orange, 6)
    dot(21, -61, 47, 51, cream)
    dot(-27, -17, 33, 14, cream, 6)
    c.restore()
    const aX = paw.x - x - 0.036,
      aY = paw.y - 0.674
    const arm = 'M.041 .139 Q.121 .055 ' + aX + ' ' + aY
    draw(arm, null, 0.068)
    draw(arm, null, 0.05, orange)
    dot(aX, aY, 0.036, 0.034, cream, 0.008)
    c.scale(1 / 496, -1 / 496)
    c.translate(11, -151)
    c.rotate(tilt)
    draw(
      'M-93 -22 L-90 -101 L-37 -65 Q0 -78 48 -66 L93 -102 L96 -19 Q115 75 4 77 Q-109 74 -93 -22Z',
      orange,
      6,
    )
    draw('M-81 -45 L-81 -82 L-52 -61 M57 -57 L84 -83 L83 -44', '#cf5c39', 0)
    draw('M-34 -66L-22 -41 M-3 -68L2 -37 M24 -65L20 -46', null, 9, '#b44b20')
    for (let j of [-1, 1]) {
      const u = 41 * j
      if (blink) draw('M' + (u - 17) + ' -4q17 17 34 0', null, 6)
      else {
        dot(u, -4, 23, 25, '#f8e279', 5)
        dot(u + 9, 1, 9, 16, ink)
        dot(u + 6, -7, 4, 4, 'white')
      }
      dot(j * 18, 32, 21, 16, cream)
      for (let i = 0; i < 2; i++)
        draw('M' + j * 57 + ' ' + (25 + i * 9) + 'l' + j * 56 + ' ' + (-13 + i * 21), null, 3)
    }
    draw('M-12 19H12L1 30Z', '#aa5543', 4)
    draw('M-14 40 Q-4 44 0 32 Q6 45 14 40', null, 4)
    map.needsUpdate = true
    return V(x + aX + 0.036, 0.674 + aY, z)
  }
  return { pose, cat }
}
