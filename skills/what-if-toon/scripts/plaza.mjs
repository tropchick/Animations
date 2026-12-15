// Frames 0–197 at 30 fps. Vertical and horizontal blocking, depth, changing handoff.
import { stage, expose, V, focus } from './stage.mjs'
import { square, tram } from './town.mjs'
import { actor, wardrobe } from './puppet.mjs'
import { ease } from './motion.mjs'
import { pigeon, morsel, toss, rank } from './pigeon.mjs'

export function setup(options) {
  const st = stage(options),
    { scene, screen, lens } = st
  square(st)
  const aperture = focus(st)
  const car = tram(scene),
    hero = actor(scene, wardrobe.courier),
    bird = pigeon(scene),
    crumb = morsel(scene, bird.contactHeight),
    sign = rank(scene, 'УР. 9 999')
  const crowd = [actor(scene, wardrobe.florist, 0.93), actor(scene, wardrobe.vendor, 0.99)]
  const wide = options.width > options.height,
    shots = [
      [0, 86],
      [86, 137],
      [137, 198],
    ]
  const target = V(-0.49 + bird.reach, bird.contactHeight, 0.52),
    launch = V(-0.15, 1.121, 0)
  const duration = 19 / 30
  function pose(f) {
    const E = (a, b) => ease((f - a) / (b - a)),
      P = (a, b) => Math.sin(Math.PI * E(a, b)),
      shot = shots.findIndex(([a, b]) => f >= a && f < b)
    if (shot === 0) {
      const u = E(-8, 57)
      lens(
        [1.51 - 1.42 * u, 5.92 - 5.24 * u, 8.35 - (wide ? 4.36 : 2.86) * u],
        [-0.065, 0.91 + 0.127 * u, -2.324 * (1 - u)],
        40,
      )
    } else if (shot === 1) {
      const q = E(86, 109)
      lens([0.693, 0.439, 3.769 - 0.15 * q - (wide ? 1.12 : 0)], [-0.416, 0.354, 0.49], wide ? 37 : 36)
    } else {
      const q = E(138, 190)
      lens([-0.521 + 0.42 * q, 0.637, 5.512 - q * 0.15 - (wide ? 1.28 : 0)], [-0.056, 0.964, 0], 39)
    }
    aperture(st.camera.position.distanceTo(V(0, 1, 0)) - 0.17, shot === 1 ? 8 : 3.1)
    car.position.x = -10 + f * 0.244
    for (let i = 0; i < 2; i++) {
      const dir = i ? -1 : 1,
        dist = Math.max(0, f * (i ? 0.036 : 0.041)),
        x = i ? 3.69 - dist : -4.21 + dist
      crowd[i].pose({
        root: [x, 0, -4.64 - i * 0.8],
        dir,
        mood: i ? 'calm' : 'happy',
        blink: i ? f > 71 && f < 75 : f > 89 && f < 92,
        sleeves: true,
        walk: { distance: dist, stride: i ? 0.96 : 0.862 },
        light: 0.4,
      })
    }
    const up = E(37, 56),
      down = E(56, 76),
      react = E(142, 153)
    const hand = V(0.202, 0.714, 0)
      .lerp(V(0.05, 0.79, 0), E(21, 36))
      .lerp(launch, up)
      .lerp(V(0.185, 0.683, 0), down)
    hand.y += 0.057 * P(56, 66)
    const mood = f < 33 ? 'calm' : f < 144 ? 'smirk' : 'wow'
    const body = hero.pose({
      root: [0.439, 0, 0],
      dir: -1,
      look: [0.97, 0.91 - 0.48 * react],
      mood,
      blink: (f >= 25 && f < 28) || (f >= 140 && f < 143) || (f >= 177 && f < 180),
      sleeves: true,
      lean: -16 * P(36, 71) + 22 * react,
      tilt: -0.138 * E(23, 46) + 0.279 * react - 0.089 * E(158, 194),
      light: 0.695,
      hands: [null, hand],
      crouch: 17 * P(28, 53) + 32 * P(144, 160),
    })
    const peck = E(103, 114) - E(115, 127),
      step = 2 * E(0, 46)
    const beak = bird.pose(-0.49 + bird.stride * (step - 2), target.z, {
      step,
      peck,
      shift: Math.sin(f * 0.147),
      wings: 0.84 * P(127, 149) + 0.39 * P(149, 164),
      bob: -3.27 * Math.cos(step * 4 * Math.PI) - 6 * P(88, 105),
      blink: (f > 97 && f < 101) || (f > 129 && f < 133) || (f > 181 && f < 186),
      open: P(106, 122) + 0.71 * P(166, 181),
    })
    const p = f <= 56 ? hand : f < 114 ? toss(launch, target, (f - 56) / 30, duration) : beak
    crumb.pose(p, Math.min(1, Math.max(0, (f - 56) / 19)) * 5.71, 1 - E(118, 127))
    const show = E(137, 149)
    sign.visible = show > 0.001
    sign.scale.setScalar(Math.max(0.001, 0.825 * (show + 0.066 * P(148, 155))))
    sign.position.set(-0.437, 0.879 + 0.096 * show, 0.52)
    sign.quaternion.copy(st.camera.quaternion)
    const corners = [-1, 1].map((s) =>
      screen(sign.position.clone().add(V(s * 0.52 * sign.scale.x, 0, 0).applyQuaternion(sign.quaternion))),
    )
    const audit = st.audit({
      shot,
      pins: [V(-2.31, 0.064, -14.5), V(2.31, 1.864, -14.5)],
      actors: { hero: body },
      contact: f <= 56 ? { throw: [body.grips[1], p] } : f === 114 ? { beak: [beak, target] } : {},
    })
    return {
      frame: f,
      shot,
      audit,
      corners,
      feet: bird.feet,
      hero: screen(body.head),
      beak: screen(beak),
      grip: screen(body.grips[1]),
      crumb: screen(p),
      target: screen(target),
      gap: beak.distanceTo(target),
      badge: screen(sign.position),
      eye: st.camera.position.toArray(),
      landmark: screen(V(2.31, 0.064, -14.5)),
      car: screen(car.position),
      width: st.width,
      height: st.height,
    }
  }
  return expose(st, options, pose, (f) => shots.find(([a, b]) => f >= a && f < b) || [-1, -1])
}
