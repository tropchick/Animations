// Original lighting and contact test. Frames 0–221, 30 fps. No voice or external assets.
import { stage, ground, grove, lodge, rail, expose, V } from './stage.mjs'
import { actor, wardrobe } from './puppet.mjs'
import { easel, pencil, starPath, star } from './drawing.mjs'
import { ease } from './motion.mjs'

export function setup(options) {
  const st = stage(options),
    { scene, screen, lens } = st
  ground(scene)
  grove(scene)
  lodge(scene, -4.78, -3.65, 0.36)
  rail(scene)
  const hero = actor(scene, wardrobe.oat),
    pad = easel(scene),
    pen = pencil(scene),
    outline = starPath(),
    badge = star(scene, outline)
  const shots = [
    [0, 59],
    [59, 111],
    [111, 222],
  ]
  // Walk in on a constant stride, brake smoothly over the last 13 frames.
  function advance(f) {
    const u = Math.max(0, Math.min(1, (f - 35) / 13))
    return f < 35 ? f / 41.5 : (35 + 13 * (u - u ** 3 + 0.5 * u ** 4)) / 41.5
  }
  function pose(f) {
    const E = (a, b) => ease((f - a) / (b - a)),
      pulse = (a, b) => Math.sin(Math.PI * E(a, b)),
      night = E(132, 193)
    st.light(night)
    const shot = shots.findIndex(([a, b]) => f >= a && f < b),
      wide = options.width > options.height
    const dx = wide ? 1.04 : 0
    if (shot === 0) {
      const q = advance(f - 1)
      const x = -2.54 + 2.56 * q
      lens([x + 0.2, 1.53, 5.51 - dx], [x, 1.125, 0], 39)
    } else if (shot === 1) {
      if (wide) lens([-0.29, 1.41, 1.87], [0.03, 1.23, 0], 41)
      else lens([0.62, 1.31, 1.75], [0.265, 1.098, 0], 44)
    } else {
      const q = E(119, 193)
      lens([0.18 + 0.39 * q, 1.12, 5.28 - dx], [0.014, 1.12 + 0.16 * q, 0], 39)
    }
    const stride = 1.02,
      dist = stride * 2.5
    const walkDist = dist * advance(f)
    const x = -0.37 - dist + walkDist,
      z = 0.166
    const progress = Math.max(0, Math.min(1, (f - 59) / 48))
    const draw = pad.write([outline], progress, 1 - E(116, 131))
    const raise = E(39, 59),
      release = E(107, 128)
    const rest = V(
      x + 0.305 + 0.069 * Math.cos((walkDist * Math.PI * 2) / stride),
      0.786 - 0.042 * Math.sin((walkDist * Math.PI * 2) / stride),
      z,
    )
    const pressed = pen.writeAt(draw.tip, z, 0.66 + (0.98 - draw.tip.y) * 0.65)
    const axis = pressed.grip.clone().sub(pressed.tip).normalize()
    const carry = V(-0.34, -0.88, 0.18).normalize()
    const angle = carry
      .clone()
      .lerp(axis, raise)
      .lerp(V(-0.54, -0.74, 0.22).normalize(), release)
    // Interpolate depth separately. Normalizing a blended axis can drive the tip through the sheet.
    const dz = 0.19 + (axis.z - 0.19) * raise * (1 - release),
      k = Math.sqrt(1 - dz * dz) / Math.hypot(angle.x, angle.y)
    angle.set(angle.x * k, angle.y * k, dz)
    const wrist = rest
      .clone()
      .lerp(pressed.grip, raise)
      .lerp(V(x + 0.257, 0.721 + 0.158 * pulse(128, 157), z), release)
    const tool = pen.held(wrist, angle)
    const lift = E(118, 159),
      drift = E(156, 211)
    const pos = V(
      0.36 - 0.21 * lift - 0.115 * drift,
      1.09 + 1.025 * lift + 0.032 * drift + 0.061 * Math.sin((f - 155) * 0.107) * lift,
      0.013 + 0.37 * E(112, 139) + 0.06 * drift,
    )
    const power = E(108, 124) * (0.59 + 0.39 * night + 0.11 * Math.cos(f * 0.19))
    badge.pose(
      pos,
      Math.PI * 2 * E(127, 167),
      -0.24 * pulse(117, 160) + 0.12 * Math.sin(f * 0.094) * lift,
      E(109, 120),
      power,
    )
    const gaze = [1 - E(151, 192) * 0.57, 0.79 - 1.77 * E(124, 155)]
    const mood = f < 33 ? 'smirk' : f < 111 ? 'focus' : f < 121 ? 'calm' : f < 190 ? 'wow' : 'happy'
    const walk = { distance: walkDist, stride, settle: E(44, 55) }
    const body = hero.pose({
      root: [x, 0, z],
      mood,
      walk,
      hands: [null, wrist],
      look: gaze,
      blink: (f > 36 && f < 39) || (f > 117 && f < 120) || (f > 185 && f < 188),
      light: 0.347 + 0.106 * night + 0.11 * pulse(132, 182),
      lean: 12 * E(33, 57) - 30 * E(121, 144),
      crouch: 16 * pulse(42, 56) + 28 * pulse(122, 145) + 5 * pulse(187, 221),
      tilt: 0.104 * E(33, 52) - 0.38 * E(128, 160) + 0.109 * E(173, 209),
    })
    const center = screen(body.head),
      upper = screen(body.crown)
    const touch = f > 59 && f <= 107 && draw.touch
    const audit = st.audit({
      shot,
      mode: ['track', 'lock', 'move'][shot],
      pins: [pad.point(0.2, 0.35), pad.point(0.8, 0.65)],
      actors: { hero: body },
      contact: { grip: [body.grips[1], tool.grip], ...(touch ? { ink: [draw.mark, tool.tip] } : {}) },
    })
    return {
      frame: f,
      shot,
      audit,
      width: st.width,
      height: st.height,
      clearance: tool.tip.z,
      center,
      upper,
      eye: st.camera.position.toArray(),
      landmark: screen(pad.point(0.13, 0.21)),
      feet: body.feet.map((a) => [...a.at.toArray(), a.down]),
      touch,
      tip: screen(tool.tip),
      ink: touch ? screen(draw.mark) : null,
      depthError: touch ? tool.tip.distanceTo(draw.mark) : null,
      grip: screen(tool.grip),
      hand: screen(body.grips[1]),
      holdError: tool.grip.distanceTo(body.grips[1]),
      star: screen(pos),
    }
  }
  return expose(st, options, pose, (f) => shots.find(([a, b]) => a <= f && f < b) || [-1, -1])
}
