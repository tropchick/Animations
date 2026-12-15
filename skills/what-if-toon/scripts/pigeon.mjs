import * as T from 'three'
import { V, canvas, texture, mesh, ao, diffuse } from './stage.mjs'
import { ease } from './motion.mjs'

// A side-on actor with an articulated neck. The upper beak tip drives the crumb after contact.
export function pigeon(scene, scale = 0.00315) {
  const a = canvas(1024),
    c = a.getContext('2d'),
    map = texture(a, true)
  const bird = mesh(
    scene,
    new T.PlaneGeometry(512 * scale, 512 * scale),
    new T.MeshLambertMaterial({
      map,
      alphaTest: 0.47,
      emissiveMap: map,
      emissive: 0xffffff,
      emissiveIntensity: 0.31,
    }),
  )
  const contact = ao(scene, 0, 0, 0, 302 * scale, 139 * scale, 0.86)
  const ink = '#272234'
  function path(d, fill, width = 3, color = ink) {
    const p = new Path2D(d)
    if (fill) {
      c.fillStyle = fill
      c.fill(p)
    }
    if (width) {
      c.strokeStyle = color
      c.lineWidth = width
      c.stroke(p)
    }
  }
  function oval(x, y, w, h, fill, k = 0) {
    c.beginPath()
    c.ellipse(x, y, w, h, 0, 0, 7)
    c.fillStyle = fill
    c.fill()
    if (k) {
      c.lineWidth = k
      c.strokeStyle = ink
      c.stroke()
    }
  }
  const reach = 162 * scale,
    stride = 46 * scale,
    feet = []
  function pose(
    x,
    z,
    { peck = 0, bob = 0, wings = 0, blink = false, open = 0, shift = 0, step = 0, air = 0 } = {},
  ) {
    bird.position.set(x, 128 * scale + air, z)
    contact.position.x = x
    contact.position.z = z
    c.setTransform(1, 0, 0, 1, 0, 0)
    c.clearRect(0, 0, 1024, 1024)
    c.setTransform(2, 0, 0, 2, 512, 768)
    c.lineCap = c.lineJoin = 'round'
    for (let i = 0; i < 2; i++) {
      const k = i === 0 ? 1 : -1
      const phase = (step + i * 0.5) % 1,
        u = Math.max(0, 2 * phase - 1)
      const toe = k * 4 + 46 * (0.25 - phase + ease(u))
      const legY = -3 - 14 * Math.sin(Math.PI * u) ** 2
      feet[i] = [x + toe * scale, air + (-legY - 3) * scale, z, phase <= 0.5 && air === 0]
      const d = 'M' + k * 12 + ' -53L' + toe + ' ' + legY + 'l16 -1 M' + toe + ' ' + legY + 'l-6 -4'
      path(d, null, 6, ink)
      path(d, null, 3.8, '#dc782b')
    }
    c.save()
    c.translate(0, bob + 8 * peck)
    path('M-28 -99L-142 -108L-151 -84L-48 -52Z', '#4a5266', 5)
    path('M-141 -99L-83 -89 M-147 -90L-99 -79', null, 2.4, '#909ab0')
    const g = c.createLinearGradient(0, -131, 6, -23)
    g.addColorStop(0, '#2c4962')
    g.addColorStop(0.31, '#587188')
    g.addColorStop(0.8, '#9babc6')
    g.addColorStop(1, '#73718c')
    const theta = 0.67 * peck - 0.035 + 0.055 * shift
    const headX =
      37 + peck * (162 - 37 - 91 * Math.cos(theta) + 7 * Math.sin(theta)) + 6 * shift * (1 - peck)
    const headY = -139 + peck * (139 - 13 - 91 * Math.sin(theta) - 7 * Math.cos(theta) - bob - 8 * peck)
    path(
      'M-79 -68 Q-64 -104 6 -111 L' +
        (headX - 30) +
        ' ' +
        (headY - 12) +
        ' L' +
        (headX + 27) +
        ' ' +
        (headY + 8) +
        ' Q84 -3 -20 -27 Q-84 -39 -79 -68Z',
      g,
      4.4,
    )
    c.save()
    c.translate(headX, headY)
    c.rotate(theta)
    path('M-37 -2Q-53 38 -34 64Q17 85 36 31L24 0Z', '#404770', 3)
    path('M-36 9 Q-47 34 -35 51 Q1 67 34 29 L19 7Z', '#247a72', 0)
    path('M-34 34Q-3 53 24 29 M-34 41Q-5 60 17 42', null, 3, '#60a199')
    oval(0, 0, 47, 45, '#50637e', 4)
    path('M-37 -19Q-20 -41 5 -34', null, 3, '#8599aa')
    c.save()
    c.translate(37, 6)
    c.rotate(0.134 * open)
    path('M4 13L46 2L5 -6Z', '#ce601a', 3)
    c.restore()
    path('M38 -10Q61 -9 91 7L42 9Z', '#ffc344', 3.6)
    oval(46, -6, 9, 6, '#ece8d4', 2)
    if (blink) path('M-5 -3Q11 4 25 -4', null, 5.1)
    else {
      oval(12, -10, 17, 18, '#ffb442', 3.1)
      oval(17, -9, 10, 12, ink)
      oval(20, -14, 3.8, 4, '#fffceb')
    }
    const m = c.getTransform(),
      tip = new DOMPoint(91, 7).matrixTransform(m)
    c.restore()
    c.save()
    c.translate(-1, -82)
    c.rotate(0.23 * peck + 1.09 * wings)
    path('M19 -4Q17 -34 -19 -24L-116 -18Q-78 24 -19 36Q21 39 19 -4Z', '#7e93a9', 4.3)
    path('M-57 -18L-29 28 M-76 -17L-51 17', null, 8.7, '#3c4259')
    path('M-42 -14Q-31 -23 0 -19 M-44 -4Q-20 -14 -3 -11', null, 2.4, '#a9bacc')
    c.restore()
    c.restore()
    map.needsUpdate = true
    return V(x + ((tip.x - 512) * scale) / 2, air + ((768 - tip.y) * scale) / 2, z)
  }
  return { pose, bird, reach, contactHeight: 13 * scale, stride, feet }
}

export function morsel(scene, radius) {
  const group = new T.Group()
  scene.add(group)
  mesh(group, new T.IcosahedronGeometry(radius, 1), diffuse(0xc0601c))
  mesh(group, new T.IcosahedronGeometry(radius * 0.94, 1), diffuse(0xffdf83), 0.004, 0.012, 0.007)
  for (let k of [-1, 1])
    mesh(
      group,
      new T.IcosahedronGeometry(radius * 0.35, 0),
      diffuse(0xffefa8),
      k * radius * 0.38,
      radius * 0.57,
      radius * 0.83,
    )
  const shade = ao(scene, 0, 0, 0, radius * 6, radius * 3, 0.54)
  function pose(pos, turn, opacity = 1) {
    group.position.copy(pos)
    group.rotation.z = turn
    group.visible = opacity > 0.001
    group.scale.setScalar(Math.max(opacity, 0.0001))
    shade.position.set(pos.x, 0.002, pos.z)
    shade.material.opacity = 0.57 * opacity * Math.max(0, 1 - pos.y * 5)
  }
  return { group, pose }
}
// Gravity is in m/s². Calculate initial velocity to meet an actual contact point at a chosen frame.
export function toss(start, end, t, duration, gravity = 9.81) {
  if (!(duration > 0 && gravity >= 0)) throw Error('Check flight duration and gravity')
  const u = Math.max(0, Math.min(1, t / duration)),
    p = start.clone().lerp(end, u)
  p.y += 0.5 * gravity * duration * duration * u * (1 - u)
  return p
}
export function rank(scene, value) {
  const a = canvas(1024, 336),
    c = a.getContext('2d')
  c.strokeStyle = '#4b271c'
  c.lineWidth = 19
  c.fillStyle = '#ffcb48'
  c.beginPath()
  c.roundRect(16, 16, 992, 304, 98)
  c.fill()
  c.stroke()
  c.strokeStyle = '#fff4a8'
  c.lineWidth = 8
  c.beginPath()
  c.roundRect(37, 37, 950, 262, 76)
  c.stroke()
  c.fillStyle = '#40231b'
  c.font = '900 179px Arial'
  c.textAlign = 'center'
  c.textBaseline = 'middle'
  c.fillText(value, 512, 186, 846)
  const obj = mesh(
    scene,
    new T.PlaneGeometry(1.039, 0.341),
    new T.MeshBasicMaterial({ map: texture(a), alphaTest: 0.47 }),
    0,
    0,
    0,
    false,
    false,
  )
  return obj
}
