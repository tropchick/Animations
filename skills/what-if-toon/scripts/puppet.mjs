import * as T from 'three'
import { gait, joint } from './motion.mjs'
import { canvas, texture, mesh, ao, V } from './stage.mjs'
// Local artwork in 400 units/metre. Root on the floor, y down in art, y up in the world.
const U = 400,
  ink = '#2e201e',
  limb = '#291c18'
export const handRadius = (scale = 1, engaged = true) => (scale * (engaged ? 15 : 9)) / U
export const wardrobe = {
  oat: { top: '#fff5da', base: '#21284b', hair: '#251916', glint: '#96674c', stripe: '#38609b' },
  pine: { top: '#427e71', base: '#273254', hair: '#a94c25', glint: '#e4964b' },
  courier: {
    top: '#144365',
    base: '#103149',
    hair: '#321f1d',
    glint: '#99664a',
    coat: true,
    glasses: true,
  },
  florist: { top: '#10796b', base: '#12394b', hair: '#90391d', glint: '#e99f4b', bun: true, shoes: true },
  vendor: { top: '#b34b2b', base: '#162b4c', hair: '#422123', glint: '#975253', cap: true, shoes: true },
  plum: { top: '#814450', base: '#1e2542', hair: '#392423', glint: '#926654' },
}
function oval(c, x, y, w, h, fill, weight = 0, col = ink) {
  c.beginPath()
  c.ellipse(x, y, w, h, 0, 0, Math.PI * 2)
  if (fill) {
    c.fillStyle = fill
    c.fill()
  }
  if (weight) {
    c.lineWidth = weight
    c.strokeStyle = col
    c.stroke()
  }
}
function path(c, d, fill, weight = 0, col = ink) {
  const shape = new Path2D(d)
  if (fill) {
    c.fillStyle = fill
    c.fill(shape)
  }
  if (weight) {
    c.lineWidth = weight
    c.strokeStyle = col
    c.stroke(shape)
  }
}
function gradient(c, a, b, ...colors) {
  const g = c.createLinearGradient(...a, ...b)
  colors.forEach((v, i) => g.addColorStop(i / (colors.length - 1), v))
  return g
}
function line(c, a, b, d, w = 8, color = limb) {
  c.lineWidth = w
  c.strokeStyle = color
  c.beginPath()
  c.moveTo(...a)
  c.lineTo(...b)
  if (d) c.lineTo(...d)
  c.stroke()
}
function head(c, look, mood, blink, style, face) {
  c.save()
  c.scale(face, 1)
  if (style.bun) {
    oval(c, -66, -100, 59, 48, style.hair, 8)
    path(c, 'M-108 -93 Q-101 -129 -62 -134 M-82 -124 Q-61 -133 -37 -124', null, 5.3, style.glint)
    path(c, 'M-102 -55 Q-65 -93 -32 -111', null, 16, ink)
    path(c, 'M-102 -55 Q-65 -93 -32 -111', null, 9, '#ffb938')
  }
  oval(c, 0, 0, 116, 117, gradient(c, [-65, 98], [54, -81], '#f3dbbf', '#fff0cc', '#fff7db'), 9.5)
  c.save()
  c.scale(face, 1)
  path(c, 'M-83 -74 Q-138 -8 -84 73 Q-22 150 77 82 Q-47 41 -83 -74', '#cc8d7430')
  c.restore()
  const hair =
    'M-112 13 C-142 -74 -66 -134 15 -121 C88 -120 142 -52 110 17 Q101 -43 64 -46 L61 -38 Q31 -37 12 -46 L12 -40 L-25 -45 L-28 -38 Q-63 -39 -84 -52 Q-105 -37 -112 13 Z'
  path(c, hair, style.hair, 6.4)
  if (style.coat) {
    path(
      c,
      'M-64 -96 Q-29 -123 16 -153 Q11 -130 7 -122 Q38 -150 75 -143 Q52 -128 52 -109 Q89 -115 103 -97 Q80 -104 84 -84',
      style.hair,
      6,
    )
    path(
      c,
      'M-90 -28 Q-70 -12 -18 -27 L-27 -38 Q-8 -32 23 -19 Q36 -30 36 -46 Q57 -20 97 -24 Q94 -88 18 -86 L-81 -77Z',
      style.hair,
    )
  }
  path(
    c,
    'M-87 -68 Q-66 -94 -39 -98 M-48 -69 Q-29 -93 5 -103 M15 -69 Q32 -88 67 -91',
    null,
    5.5,
    style.glint,
  )
  if (style.bun) {
    path(c, 'M-112 -16 Q-108 -115 2 -101 L65 -66 Q14 -17 -83 -21 L-94 32 L-113 17Z', style.hair, 4)
    path(c, 'M-87 -49 Q-35 -49 5 -87 M-69 -40 Q-21 -48 14 -75', null, 4, style.glint)
    oval(c, -105, 45, 11, 15, '#ffcd55', 4)
  }
  if (style.cap) {
    const blue = gradient(c, [-91, -20], [28, -143], '#172338', '#304d76', '#3d6991')
    path(c, 'M-124 -40 Q-104 -152 6 -142 Q110 -133 121 -48 Q0 -64 -124 -40 Z', blue, 7)
    path(c, 'M-120 -44 Q-25 -60 119 -53 L150 -27 Q8 -37 -120 -21Z', '#17263b', 7)
    path(c, 'M-77 -55 Q-64 -133 11 -140 M48 -136 Q80 -108 79 -58', null, 4, '#7798b3')
    oval(c, 29, -91, 19, 19, '#ffbf35', 4)
  }
  if (mood === 'back') {
    oval(c, 0, 0, 114, 115, style.hair)
    c.restore()
    return
  }
  c.translate(10 + look[0] * 9, look[1] * 9)
  const wide = ['wow', 'alarm'].includes(mood),
    smile = mood === 'happy',
    focus = mood === 'focus'
  for (const j of [-1, 1]) {
    const x = 34 * j
    c.save()
    c.translate(x, 3)
    if (mood === 'see' && !blink) {
      const aura = c.createRadialGradient(0, 0, 2, 0, 0, 61)
      aura.addColorStop(0, '#89faff')
      aura.addColorStop(1, '#23ccee00')
      oval(c, 0, 0, 61, 61, aura)
      oval(c, 0, 0, 23, 23, '#c7fffc', 5)
      oval(c, look[0] * 9, look[1] * 9, 10, 10, '#115274')
      oval(c, look[0] * 9 - 2, look[1] * 9 - 3, 3, 3, '#fbfff5')
      path(c, 'M-17 -27Q-3 -39 17 -31', null, 5)
    } else if (blink || smile) path(c, smile ? 'M-17 1Q0 -21 17 1' : 'M-16 0L16 0', null, 6.1)
    else if (wide) {
      oval(c, 0, 0, 24, 26, '#fff3d4', 4.4)
      oval(c, 8 * look[0], 8 * look[1], 7.8, 9.3, ink)
      oval(c, 8 * look[0] + 1, 8 * look[1] - 4, 2.1, 2.1, '#ffecbf')
      path(c, 'M-17 -32 Q0 -42 17 -31', null, 4.7)
    } else if (focus) {
      path(c, 'M-14 3L13 3', null, 6.4)
      line(c, [-17, -19 + j * 8], [16, -19 - j * 8], null, 9.2)
    } else {
      const offset = look[0] * 6
      oval(c, offset, 2, 12, 11, ink)
      c.fillStyle = '#ffedc5'
      c.fillRect(-21, -10, 42, 11)
      line(c, [-20, -1], [19, 0], null, 5.6)
    }
    c.restore()
  }
  if (style.cap && !wide)
    path(
      c,
      'M-44 48 Q-34 25 -17 22 Q-4 18 2 25 Q11 17 26 24 Q41 29 44 48 Q22 39 3 35 Q-9 40 -44 48Z',
      style.hair,
      3,
    )
  if (style.glasses) {
    for (const j of [-1, 1]) {
      oval(c, 34 * j, 3, 32, 31, '#fff8df18', 5.3, '#271d1b')
      path(c, 'M' + (34 * j - 24) + ' -2 q3 -12 17 -18', null, 3, '#fff8de99')
    }
    line(c, [-67, -2], [-107, -12], null, 4.7)
    line(c, [66, -2], [90, -11], null, 4.7)
    line(c, [-3, 0], [4, 0], null, 7)
  }
  if (style.cap && !wide) path(c, 'M-16 51 Q0 57 16 49', null, 5)
  else if (mood === 'wow') oval(c, 1, 46, 12, 14, '#754038', 5)
  else if (mood === 'alarm') {
    path(c, 'M-31 45Q-31 31 -21 31H18Q31 31 31 45Q31 57 21 57H-20Q-31 57 -31 45Z', '#fff7e2', 5)
    path(c, 'M-12 33V55 M3 33V55 M17 33V55', null, 2.7)
  } else if (smile || mood === 'smirk') path(c, 'M-23 39 Q0 32 22 38 Q2 71 -23 39Z', '#fffcdf', 5.8)
  else if (focus) path(c, 'M-19 48 Q-4 38 20 46 M-7 54 H9', null, 5)
  else path(c, 'M-13 43 L16 43', null, 6.4)
  c.restore()
}
const form = 'M-78 -478 C-77 -579 77 -579 78 -478 L78 -266 C78 -158 -78 -158 -78 -266Z'
function torso(c, style) {
  c.save()
  c.clip(new Path2D(form))
  c.fillStyle = style.top
  c.fillRect(-100, -585, 200, 420)
  c.fillStyle = style.base
  c.fillRect(-100, -310, 200, 136)
  if (style.stripe) {
    c.fillStyle = style.stripe
    c.fillRect(-100, -399, 200, 13)
  }
  path(
    c,
    'M-71 -507Q-51 -425 -76 -408 M70 -510Q46 -432 78 -403 M-55 -500Q0 -441 52 -502',
    null,
    3.8,
    '#5e3a276e',
  )
  c.fillStyle = gradient(c, [-79, -310], [74, -293], '#53233442', '#562e2607', '#fffae21c', '#fff7dd0d')
  c.fillRect(-90, -560, 180, 430)
  path(c, 'M-73 -498 Q0 -418 76 -492 V-553H-77Z', '#51283122')
  if (style.bun) {
    path(c, 'M-73 -482 Q0 -439 69 -482 L40 -398 Q21 -396 2 -426 Q-20 -392 -39 -401Z', '#fff2c3', 5)
    for (let j = 0; j < 3; j++) oval(c, 1, -390 + j * 34, 6.8, 6.8, '#fbd367', 3)
    line(c, [-79, -308], [79, -308], null, 16, '#e6a235')
    path(c, 'M-41 -300L-58 -222 M-3 -298L-2 -202 M39 -299L53 -229', null, 6, '#426787')
  }
  if (style.cap) {
    path(c, 'M-45 -439 L-45 -318 L48 -318 L48 -438 L28 -455 L24 -366 H-27 L-29 -451Z', '#36435d', 5)
    path(c, 'M-78 -324 H78 V-192 H-78Z', '#263555')
    for (const j of [-1, 1]) oval(c, j * 35, -339, 7, 7, '#ffae22', 4)
    path(c, 'M-36 -308 V-262 Q0 -234 35 -262 V-308 Z', '#435784', 4)
  }
  if (style.coat) {
    c.fillStyle = '#ffae22'
    c.fillRect(-28, -509, 63, 340)
    c.fillStyle = '#c76216'
    for (let v = -445; v < -211; v += 13)
      for (let u = -24; u < 30; u += 10) c.fillRect(u + (v % 2) * 4, v, 4, 4)
    for (let sign of [-1, 1]) {
      c.save()
      c.scale(sign, 1)
      path(
        c,
        'M27 -474L36 -429L35 -215L88 -208L94 -472Z',
        gradient(c, [31, -350], [86, -329], '#234771', '#15283e'),
        4,
      )
      path(c, 'M31 -471L75 -422L58 -408L69 -392L31 -355Z', '#356586', 4)
      path(c, 'M46 -292L75 -310V-298L46 -280Z', '#4a7793', 3)
      c.save()
      c.setLineDash([6, 6])
      line(c, [42, -352], [42, -209], null, 2.4, '#a4c0bb')
      c.restore()
      c.restore()
    }
    for (let v = -353; v < -226; v += 45) oval(c, 26, v, 6.3, 6.3, '#d69132', 3)
    line(c, [-84, -435], [78, -278], null, 15, '#352623')
    line(c, [-83, -435], [79, -278], null, 8, '#894425')
  }
  c.restore()
  path(c, form, null, 8.6)
  if (style.coat) {
    path(c, 'M45 -423 Q86 -312 92 -230 L52 -218 Q42 -315 12 -428Z', '#d83a20', 5)
    for (let j = 0; j < 4; j++)
      line(c, [52 + j * 11, -221 - j * 3], [58 + j * 11, -203 - j * 3], null, 5, '#c13221')
    path(c, 'M50 -253L86 -265 M48 -268L83 -278', null, 7, '#ffd978')
    path(
      c,
      'M-82 -498 Q0 -458 81 -498 L85 -453 Q-2 -382 -83 -453Z',
      gradient(c, [0, -495], [0, -431], '#a72223', '#f0521f'),
      6,
    )
    path(c, 'M-67 -454Q-13 -415 62 -452', null, 4, '#ffb35b')
  }
}
export function actor(scene, style = wardrobe.oat, scale = 1) {
  const art = canvas(1280, 1280),
    c = art.getContext('2d')
  const map = texture(art, true)
  const m = new T.MeshLambertMaterial({
    map,
    alphaTest: 0.43,
    side: T.DoubleSide,
    emissiveMap: map,
    emissive: 0xffffff,
    emissiveIntensity: 0.23,
  })
  const card = mesh(scene, new T.PlaneGeometry(2.56 * scale, 2.56 * scale), m)
  const contacts = [0, 1].map(() => ao(scene, 0, 0, 0, 0.26 * scale, 0.12 * scale, 0.62))
  const pool = ao(scene, 0, 0, 0, 1.11 * scale, 0.58 * scale, 0.27)
  function pose({
    root,
    dir = 1,
    mood = 'calm',
    look = [0, 0],
    blink = false,
    lean = 0,
    tilt = 0,
    walk = null,
    hands = [],
    armBend = [],
    ankles = null, // optional in-plane locations projected from a 3D route
    crouch = 0,
    light = 0.23,
    wide = 47,
    sleeves = false,
  }) {
    if (![1, -1].includes(dir)) throw Error('Use 1 or -1 for screen direction')
    const [x, y, z] = root,
      unit = scale / U,
      world = ([a, b]) => V(x + a * unit, y - b * unit, z)
    const local = (point) => {
      if (![point.x, point.y, point.z].every(Number.isFinite) || Math.abs(point.z - z) > 1e-5)
        throw Error(
          'Grip must be on the actor plane. Use a world vector with z = root[2] or project the target onto this plane.',
        )
      return [(point.x - x) / unit, (y - point.y) / unit]
    }
    card.position.set(x, y + scale * 0.96, z)
    pool.position.set(x, 0.002, z)
    m.emissiveIntensity = light
    pool.material.opacity = 0.27 * Math.max(0, 1 - y * 1.7)
    const moving = walk !== null,
      travel = moving ? walk.distance / unit : 0
    const legs = moving
      ? gait({
          x0: 0,
          x: travel * dir,
          dir,
          height: 720,
          stride: (walk.stride ?? 1.08) / unit,
          run: !!walk.run,
        })
      : null
    const bob = moving ? legs[0].hip[1] + 202 + crouch : crouch
    const headPos = [lean - 2, -599 + bob],
      feet = [],
      grips = [],
      shoulders = []
    c.setTransform(1, 0, 0, 1, 0, 0)
    c.clearRect(0, 0, 1280, 1280)
    c.setTransform(1.25, 0, 0, 1.25, 640, 1120)
    c.lineCap = c.lineJoin = 'round'
    for (let i = 0; i < 2; i++) {
      const j = i * 2 - 1,
        side = j * dir,
        rel = ([a, b]) => [a - travel * dir, b]
      const ankle = ankles ? local(ankles[i]) : moving ? rel(legs[i].foot) : [side * wide, 0]
      const bend = moving ? rel(legs[i].knee) : null
      if (ankles && bend) {
        const source = rel(legs[i].foot)
        bend[0] += 0.5 * (ankle[0] - source[0])
        bend[1] += 0.5 * (ankle[1] - source[1])
      }
      // While the torso turns to face the camera at the stop, uncross the hips.
      // Preserve the ankle in world space, including the last plant of a mirrored pass.
      const stop = Math.max(0, Math.min(1, walk?.settle ?? 0))
      const legSide = side + (Math.sign(ankle[0]) - side) * stop
      const soften = moving ? 0.12 + 0.61 * Math.min(1, Math.max(0, -ankle[1] / 38)) : 0
      const knee = moving
        ? [
            bend[0] * soften + (1 - soften) * (ankle[0] * 0.5 + legSide * 15) + dir * crouch * 0.79,
            bend[1] + 0.5 * crouch,
          ]
        : [ankle[0] * 0.68 + dir * crouch * 0.85, -109 + bob * 0.52 + ankle[1] * 0.5]
      const toe = [ankle[0] + 13 * dir, ankle[1] - 4]
      const hip = [legSide * 32, -219 + bob], heel = [ankle[0], ankle[1] - 4]
      if (style.edge) line(c, hip, knee, heel, 12.8, style.edge)
      line(c, hip, knee, heel, 8.3)
      line(c, [ankle[0], ankle[1] - 4], toe, null, 8.3)
      const pix = new T.Vector3(...ankle, 1).applyMatrix3(
        new T.Matrix3().set(
          c.getTransform().a,
          0,
          c.getTransform().e,
          0,
          c.getTransform().d,
          c.getTransform().f,
          0,
          0,
          1,
        ),
      )
      const f = V(x + ((pix.x - 640) * scale) / 500, card.position.y + ((640 - pix.y) * scale) / 500, z)
      feet.push({
        at: f,
        down:
          y <= 0.001 && (!moving || legs[i].planted || (walk.settle > 0 && Math.abs(ankle[1]) < 0.00001)),
      })
      contacts[i].position.set(f.x, 0.002, z)
      contacts[i].material.opacity = 0.55 * Math.max(0, 1 - f.y * 7)
      const shoulder = [side * 68 + lean * 0.8, -465 + bob]
      const swing = moving ? rel(legs[i].hand) : null
      const h = hands[i]
        ? local(hands[i])
        : moving
          ? [swing[0] + side * 54, swing[1]]
          : [side * 94, -261 + bob]
      if (moving && !hands[i]) {
        const k = stop
        h[0] = h[0] * (1 - k) + side * 106 * k
        h[1] = h[1] * (1 - k) + (-268 + bob) * k
      }
      const d = Math.hypot(h[0] - shoulder[0], h[1] - shoulder[1])
      if (d > 277) throw Error('Move torso towards target. Arm reach ' + (d * unit).toFixed(3))
      const elbowSide = armBend[i] ?? (moving || hands[i] ? dir : -side)
      if (![1, -1].includes(elbowSide)) throw Error('Use 1 or -1 for the elbow bend')
      const elbow = joint(shoulder, h, Math.max(d / 2 + 1, 103), elbowSide)
      shoulders.push(world(shoulder))
      grips.push(world(h))
      if (i === 1) {
        c.save()
        c.translate(0, bob)
        c.transform(1, 0, -lean / 278, 1, (-lean * 205) / 278, 0)
        torso(c, style)
        c.restore()
      }
      if (style.coat || style.shoes) {
        c.save()
        c.translate(ankle[0], ankle[1])
        c.scale(moving ? dir : side, 1)
        path(c, 'M-12 -1Q-12 -17 0 -18Q22 -12 25 -2Z', '#904925', 4)
        c.restore()
      }
      if (sleeves) {
        line(c, shoulder, elbow, h, 25)
        line(c, shoulder, elbow, h, 14, style.top)
      } else {
        if (style.edge) line(c, shoulder, elbow, h, 13.2, style.edge)
        line(c, shoulder, elbow, h, 8.6)
      }
      const palm = handRadius(1, !!hands[i]) * U
      oval(c, ...h, palm, palm, limb)
    }
    c.save()
    c.translate(...headPos)
    c.rotate(tilt)
    head(c, look, mood, blink, style, dir)
    c.restore()
    map.needsUpdate = true
    return {
      feet,
      grips,
      shoulders,
      head: world(headPos),
      crown: world([headPos[0], headPos[1] - (style.coat || style.bun || style.cap ? 155 : 126)]),
    }
  }
  return { pose, card, contacts, pool }
}
