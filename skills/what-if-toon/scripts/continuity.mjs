// Run on a contiguous export. Works on custom shots with stage.audit(), without Three.js.
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const distance = (a, b, n = 3) => Math.hypot(...a.slice(0, n).map((v, i) => v - b[i]))
const within = (value, limit) => Number.isFinite(value) && value <= limit
const directories = process.argv.slice(2)
if (!directories.length) throw Error('node continuity.mjs <frame folder> [another folder ...]')
let errors = 0
for (const dir of directories) {
  const names = readdirSync(dir)
    .filter((n) => /^\d{6}\.json$/.test(n))
    .sort()
  if (names.length < 2) throw Error('Export at least two consecutive frames with audit metadata in ' + dir)
  let previous,
    first,
    priorPins,
    priorVelocity,
    pan = 0,
    number,
    locks = 0,
    pairs = 0,
    plants = 0
  const issues = [],
    advice = []
  for (const file of names) {
    const n = Number(file.slice(0, 6))
    const fail = (msg) => issues.push('frame ' + n + ' ' + msg)
    const { audit: a, frame } = JSON.parse(readFileSync(join(dir, file), 'utf8'))
    if (!a) throw Error('Expected audit: st.audit({...}) in ' + file + ' in ' + dir)
    if (frame !== n || (number != null && n !== number + 1))
      fail('missing, misnumbered or nonconsecutive frame')
    if (statSync(join(dir, file.replace('.json', '.jpg'))).size < 1000) fail('empty image')
    number = n
    if (!a.eye.every(Number.isFinite) || a.pins.length < 2 || a.pins.some((p) => !p.every(Number.isFinite)))
      fail('provide two valid fixed landmarks')
    const cut = !previous || previous.shot !== a.shot
    if (cut || a.mode !== previous.mode) {
      first = a
      pan = 0
    }
    if (cut) {
      priorPins = null
      priorVelocity = null
    }
    if (a.mode === 'lock') {
      locks++
      for (const [i, p] of a.pins.entries())
        if (!first.pins[i] || !within(distance(p, first.pins[i], 2), 0.35))
          fail('locked shot drift at landmark ' + i)
    }
    if (a.mode === 'track') {
      if (!within(Math.abs(a.eye[1] - first.eye[1]), 0.001)) fail('camera height on level track')
      if (!cut && previous.mode === a.mode) {
        const dx = a.eye[0] - previous.eye[0]
        if (Math.abs(dx) > 0.0001) {
          if (pan && Math.sign(dx) !== pan) fail('camera direction reversed')
          pan = Math.sign(dx)
        }
      }
    }
    if (!cut) {
      if (a.width !== previous.width || a.height !== previous.height) fail('frame dimensions changed')
      if (a.pins.length !== previous.pins.length) fail('landmark count changed')
      const velocity = a.pins.map(([x, y], i) => [x - previous.pins[i]?.[0], y - previous.pins[i]?.[1]])
      // At 30 fps this points to velocity jumps worth inspecting. A whip may be intentional.
      if (priorVelocity && priorPins === a.pins.length) {
        const peak = Math.max(...velocity.map((v, i) => distance(v, priorVelocity[i], 2)))
        if (peak > Math.min(a.width, a.height) * 0.004) advice.push(n)
      }
      priorPins = a.pins.length
      priorVelocity = velocity
    }
    for (const [label, p] of Object.entries(a.plants)) {
      const old = !cut && previous.plants[label]
      if (old) {
        plants++
        if (!within(distance(old, p), 0.001)) fail('planted foot moved: ' + label)
      }
    }
    for (const [label, [p, q, depth]] of Object.entries(a.pairs)) {
      pairs++
      if (!within(distance(p, q, 2), 1)) fail('contact exceeds one pixel: ' + label)
      if (depth !== null && !within(depth, 0.001)) fail('physical contact exceeds one millimetre: ' + label)
    }
    previous = a
  }
  if (!pairs) console.log(dir, 'No contact events supplied.')
  if (advice.length)
    console.log(
      dir,
      'Inspect sudden screen motion near frames:',
      advice.slice(0, 16).join(', '),
      '(' + advice.length + ' total)',
    )
  for (const issue of issues.slice(0, 12)) console.error(dir, issue)
  console.log(
    dir,
    names.length,
    'frames,',
    locks,
    'locked,',
    plants,
    'foot pairs,',
    pairs,
    'contacts,',
    issues.length,
    'errors.',
  )
  errors += issues.length
}
if (errors) process.exitCode = 1
