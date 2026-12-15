// Second independent setup. 0–167 frames. Approach left, see through a wall, follow the ball.
import { stage, ground, grove, lodge, rail, expose, V } from './stage.mjs'
import { actor, wardrobe } from './puppet.mjs'
import { aim, hut, kickball, kitten } from './section.mjs'
import { ease } from './motion.mjs'

export function setup(options) {
  const st = stage(options),
    { scene, screen, lens, camera } = st
  ground(scene)
  grove(scene, 1180)
  lodge(scene, 6.43, -4.76, -0.38)
  rail(scene, -5.7)
  const hero = actor(scene, wardrobe.pine),
    wall = hut(scene),
    toy = kickball(scene),
    cat = kitten(scene)
  function pose(f) {
    const E = (a, b) => ease((f - a) / (b - a)),
      P = (a, b) => Math.sin(Math.PI * E(a, b)),
      wide = options.width > options.height
    const u = Math.min(1, Math.max(0, (f - 24) / 14)),
      move = (f < 24 ? f : 24 + 14 * (u - u ** 3 + 0.5 * u ** 4)) / 31
    const track = 1.97 * (1 - move)
    lens([track + 0.32, 1.255, wide ? 4.1 : 6.14], [track - 0.155, 1.112, 0], 39)
    const visible = E(54, 73) * (1 - E(131, 147))
    wall.reveal(visible)
    const catTap = Math.max(0, Math.min(1, (f - 79) / 10)) ** 2 - E(90, 106),
      hit = -0.535,
      roll = Math.max(0, Math.min(1, (f - 89) / 21))
    const ballX = hit + 0.35 * (2 * roll - roll * roll)
    toy.move(ballX, -(ballX - hit) / toy.radius)
    const target = toy.ball.position
    const paw = cat.pose(
      V(
        hit - toy.radius - 0.162 * (1 - catTap) - 0.052 * P(69, 80),
        target.y - 0.036 * (1 - catTap) + 0.112 * P(71, 86),
        target.z,
      ),
      0.14 * P(70, 87) - 0.18 * E(93, 116),
      f > 108 && f < 112,
      f / 30,
    )
    const stride = 0.93,
      x = 0.47 + stride * 2 * (1 - move),
      z = 0.147
    const aimPoint = aim(camera, target, z)
    const point = E(103, 121) * (1 - E(151, 167))
    const neutral = E(37, 44)
    const arm = V(x - 0.33 + 0.065 * neutral, 0.775 - 0.104 * neutral, z).lerp(aimPoint, point)
    const vision = f > 52 && f < 134
    const mood =
      f < 33 ? 'calm' : f < 45 ? 'wow' : f < 53 ? 'focus' : vision ? 'see' : f < 146 ? 'calm' : 'smirk'
    const body = hero.pose({
      root: [x, 0, z],
      dir: -1,
      mood,
      blink: (f > 49 && f < 53) || (f >= 134 && f < 141),
      look: [0.97, 0.16 + 0.78 * E(74, 101)],
      walk: { distance: stride * 2 * move, stride, settle: E(37, 44) },
      tilt: -0.08 * E(34, 49) - 0.13 * E(79, 105) + 0.18 * E(144, 162),
      lean: -22 * point,
      crouch: 12 * P(32, 44) + 19 * point,
      light: 0.36,
      hands: f >= 38 ? [null, arm] : [],
    })
    const eye = body.head.clone().add(V(-0.1, -0.037, 0.03))
    const audit = st.audit({
      shot: 0,
      mode: f < 38 ? 'track' : 'lock',
      pins: [V(0.023, 1.86, 0), V(-1.11, 0.75, 0)],
      actors: { hero: body },
      contact: f === 89 ? { paw: [paw, target.clone().sub(V(toy.radius, 0, 0))] } : {},
      pointing: point === 1 ? { ball: [body.grips[1], target] } : {},
    })
    return {
      frame: f,
      audit,
      eye: screen(eye),
      hand: screen(body.grips[1]),
      ball: screen(target),
      pawGap: paw.distanceTo(target) - toy.radius,
      paw: screen(paw),
      rim: screen(target.clone().sub(V(toy.radius, 0, 0))),
      fixed: screen(V(0.023, 1.86, 0)),
      feet: body.feet.map((a) => [...a.at.toArray(), a.down]),
      center: screen(body.head),
      aperture: visible,
      point,
      visible: vision,
      wall: screen(V(-0.66, 1.126, 0)),
    }
  }
  let state
  function gaze(c, f) {
    const a = state.eye,
      b = state.wall,
      u = ease((f - 51) / 14)
    if (f < 51 || f >= 134) return
    const fade = (0.6 - 0.42 * ease((f - 65) / 9)) * (1 - ease((f - 126) / 8))
    c.globalAlpha = fade
    const radius = u * 0.071 * options.height
    const x = a[0] + u * (b[0] - a[0]),
      y = a[1] + u * (b[1] - a[1])
    const grad = c.createLinearGradient(a[0], a[1], x, y)
    grad.addColorStop(0, '#a6ffff')
    grad.addColorStop(1, '#58edff1b')
    c.fillStyle = grad
    c.beginPath()
    c.moveTo(a[0], a[1])
    c.lineTo(x, y - radius)
    c.lineTo(x, y + radius)
    c.fill()
  }
  return expose(
    st,
    options,
    (f) => (state = pose(f)),
    () => [0, 168],
    gaze,
  )
}
