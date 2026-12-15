// Coordinates are in a common stage plane, right and down positive.
// Pure functions: render frame f directly even when frames are requested out of order.
const clamp = (t) => Math.max(0, Math.min(1, t))
export const ease = (t) => ((t = clamp(t)), t * t * t * (10 + t * (-15 + 6 * t)))
const lerp = (a, b, t) => a + (b - a) * t
const blend = (a, b, t) => a.map((v, i) => lerp(v, b[i], t))
const length = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]))

// Move the entire rig along a straight line. No orbit, target noise or roll.
export function camera({ eye, target, move = [0, 0, 0], push = 0, fov = 38 }, t) {
  if (
    ![eye, target, move].every((v) => v?.length === 3 && v.every(Number.isFinite)) ||
    ![push, fov].every(Number.isFinite) ||
    fov <= 0 ||
    fov >= 180 ||
    length(eye, target) < 1e-6 ||
    Math.abs(push) > 0.12 ||
    !Number.isFinite(t)
  )
    throw Error('Check camera vectors, target distance and push (fraction up to 0.12)')
  if (push && Math.hypot(...move)) throw Error('Choose track OR push for this shot')
  const k = ease(t),
    shift = (v) => v.map((x, i) => x + k * move[i])
  return { eye: shift(blend(eye, target, push * k)), target: shift(target), roll: 0, fov }
}

// A straight pass starts at x0. Advance distance in scene units, never by wall time.
// stride = distance between two plants of the same foot. Scale all joints by height.
export function gait({ x0, x, dir, height = 180, stride = height * 0.64, run = false }) {
  if (
    ![1, -1].includes(dir) ||
    ![height, x, x0, stride].every(Number.isFinite) ||
    height <= 0 ||
    stride <= 0 ||
    (x - x0) * dir < -1e-6
  )
    throw Error('Restart the pass at the turn and set dir to signed stage travel')
  const cycle = ((x - x0) * dir) / stride,
    stance = run ? 0.36 : 0.5
  return [0, 0.5].map((offset) => {
    const phase = (cycle + offset) % 1,
      planted = phase < stance
    const u = clamp((phase - stance) / (1 - stance))
    const dx = stride * (stance / 2 - phase + ease(u))
    const lift = (run ? 0.155 : 0.082) * height * Math.sin(Math.PI * u) ** 2
    const foot = [x + dir * dx, -lift]
    const hip = [x, -height * (0.288 - 0.012 * Math.cos(4 * Math.PI * cycle))]
    const arm = -dir * height * (run ? 0.189 : 0.128) * Math.tanh((5 * dx) / stride)
    const shoulder = [x, -height * 0.6],
      hand = [x + arm, -height * 0.37 - Math.abs(arm) * 0.56]
    return {
      phase,
      planted,
      hip,
      foot,
      knee: joint(hip, foot, 0.17 * height, -dir),
      shoulder,
      hand,
      elbow: joint(shoulder, hand, 0.158 * height, dir),
    }
  })
}

// Equal-length two-link IK. A feedback flag is preferable to silently stretching.
export function joint(a, b, bone, bend = 1) {
  const d = length(a, b)
  if (d < 1e-7 || d > 2 * bone + 1e-6) throw Error('Joint out of reach: move the root or shorten stride')
  const h = (bend * Math.sqrt(Math.max(0, bone * bone - (d * d) / 4))) / d
  return [(a[0] + b[0]) / 2 - h * (b[1] - a[1]), (a[1] + b[1]) / 2 + h * (b[0] - a[0])]
}

// Anchor a prop to a point, including rotation and scale, in the same 2D layer.
export function attach(point, pivot, angle, scale = 1) {
  const c = Math.cos(angle) * scale,
    s = Math.sin(angle) * scale
  const [x, y] = pivot
  return [c, s, -s, c, point[0] - c * x + s * y, point[1] - s * x - c * y]
}

// Sequence strokes at constant speed by arc length. Lifts use a separate travel segment.
export function trace(strokes, t, lift = 12) {
  if (!strokes.length || lift < 0 || !Number.isFinite(t)) throw Error('Check path and time')
  const ink = [],
    segments = []
  let total = 0
  for (const [i, path] of strokes.entries()) {
    if (path.length < 2 || !path.every((p) => p.length === 2 && p.every(Number.isFinite)))
      throw Error('Use at least two finite [x,y] samples per stroke')
    if (i) segments.push({ a: strokes[i - 1].at(-1), b: path[0], up: true, i })
    for (let j = 1; j < path.length; j++) segments.push({ a: path[j - 1], b: path[j], up: false, i })
  }
  for (const seg of segments) {
    seg.d = length(seg.a, seg.b) + (seg.up ? 2 * lift : 0)
    total += seg.d
  }
  if (!total) throw Error('Empty trajectory')
  let remaining = clamp(t) * total
  for (const { a, b, d, up, i } of segments) {
    const u = d ? clamp(remaining / d) : 1
    const tip = blend(a, b, up ? ease(u) : u)
    if (!up) {
      ink[i] ??= [a]
      ink[i].push(tip)
    }
    if (remaining <= d) return { ink, tip, contact: !up, z: up ? lift * Math.sin(Math.PI * u) : 0 }
    remaining -= d
  }
  return { ink, tip: strokes.at(-1).at(-1), contact: true, z: 0 }
}

// One local canvas for both the paper and pencil. drawTool has a tip at local [0,0].
export function writeFrame(ctx, strokes, t, drawTool, angle = -0.8) {
  const s = trace(strokes, t)
  ctx.save()
  ctx.beginPath()
  for (const line of s.ink) {
    ctx.moveTo(...line[0])
    for (const p of line.slice(1)) ctx.lineTo(...p)
  }
  ctx.stroke()
  const tip = [s.tip[0], s.tip[1] - s.z]
  ctx.transform(...attach(tip, [0, 0], angle))
  drawTool(ctx, s.contact)
  ctx.restore()
  return s
}

// Draw the outside first. Clip the *same registered interior* to a moving aperture.
// The wall rim stays visible. Reuse the same projection for all layers.
export function cutaway(ctx, box, t, drawOutside, drawInside) {
  const [x, y, w, h] = box
  ctx.save()
  drawOutside(ctx)
  ctx.restore()
  const k = ease((t - 0.18) / 0.34) * (1 - ease((t - 0.84) / 0.16))
  if (!k) return
  ctx.save()
  ctx.beginPath()
  ctx.rect(x, y, w * k, h)
  ctx.clip()
  drawInside(ctx)
  ctx.restore()
  ctx.save()
  ctx.strokeStyle = '#ffe794'
  ctx.lineWidth = 3
  ctx.strokeRect(x, y, w * k, h)
  ctx.restore()
}
