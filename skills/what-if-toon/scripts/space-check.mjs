// Optional second pass after continuity.mjs. A cut, crop, zoom or pure pan earns no travel.
import { readdirSync, readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const vector = (v) => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite)
function solid(s) {
  return s && s.solids >= 2 && s.cells >= 4 && s.near > 0 && s.far - s.near >= 0.65 && s.far / s.near >= 1.35
}

// Translation-only displacement between two layers, in image widths. Rotate
// neither ray. Use the receding case as a conservative bound on a push-in.
export function disparity(a, b) {
  const s = a.space
  const delta = a.eye.map((x, i) => b.eye[i] - x)
  const axial = Math.abs(delta.reduce((v, x, i) => v + x * s.forward[i], 0))
  const truck = Math.sqrt(Math.max(0, Math.hypot(...delta) ** 2 - axial ** 2))
  return (0.3 * axial + s.focal * truck) * (1 / (s.near + axial) - 1 / (s.far + axial))
}
export function review(frames, fps = 30) {
  if (!(fps > 0 && fps <= 240) || !frames.length) throw Error('Expected frames and positive fps')
  let deep = 0,
    moving = 0,
    withPeople = 0,
    observed = 0
  const issues = [],
    holds = []
  const window = Math.round(0.8 * fps)
  let start = 0
  for (let i = 0; i < frames.length; i++) {
    const { frame, audit: a } = frames[i]
    if (
      !Number.isInteger(frame) ||
      (i && frame !== frames[i - 1].frame + 1) ||
      !a ||
      a.shot == null ||
      !vector(a.eye)
    )
      throw Error('Missing audit or gap at ' + frame)
    const s = a.space
    if (!s) {
      if (a.insert !== true)
        throw Error('Frame ' + frame + ': call spatialAudit or explicitly mark a flat insert')
      if (Object.keys(a.plants ?? {}).length) throw Error('Do not omit actors in an insert')
    } else {
      if (
        !vector(s.forward) ||
        Math.abs(Math.hypot(...s.forward) - 1) > 0.0001 ||
        ![s.near, s.far, s.focal, s.cells, s.solids, s.actors].every(Number.isFinite) ||
        s.focal <= 0 ||
        s.actors < 0
      )
        throw Error('Malformed spatial audit at ' + frame)
      if (s.actors > 0) withPeople++
      if (s.paper !== true) issues.push('Non-planar, edge-on or overlay actor at ' + frame)
    }
    const cut = !i || a.shot !== frames[i - 1].audit.shot
    if (cut) start = i
    let travels = false
    if (solid(s)) {
      deep++
      for (let j = i - 1; j >= Math.max(start, i - window) && !travels; j--)
        travels = solid(frames[j].audit.space) && disparity(a, frames[j].audit) >= 0.012
      for (let j = i + 1; j <= Math.min(frames.length - 1, i + window) && !travels; j++) {
        const next = frames[j].audit
        if (next?.shot !== a.shot) break
        travels = solid(next.space) && vector(next.eye) && disparity(a, next) >= 0.012
      }
    }
    if (travels) moving++
    if (!travels) observed++
    if (travels || i === frames.length - 1) {
      if (observed >= fps * 1.6) {
        const last = frame - (travels ? 1 : 0)
        holds.push([last - observed + 1, last])
      }
      observed = 0
    }
  }
  const total = frames.length
  if (deep < total * 0.8) issues.push('Under 80% of frames show enough solid set at distinct depths')
  if (moving < total * 0.55) issues.push('Under 55% of frames have readable 3D camera travel within the shot')
  return { total, deep, moving, withPeople, holds, issues }
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [dir, rate = '30'] = process.argv.slice(2)
  if (!dir) throw Error('node space-check.mjs <frame folder> [fps]')
  const frames = readdirSync(dir)
    .filter((n) => /^\d{6}\.json$/.test(n))
    .sort()
    .map((n) => {
      const f = JSON.parse(readFileSync(join(dir, n), 'utf8'))
      if (f.frame !== parseInt(n, 10)) throw Error('Wrong frame at ' + n)
      return f
    })
  const r = review(frames, Number(rate))
  console.log(dir, JSON.stringify({ ...r, issues: r.issues.slice(0, 8) }))
  if (r.issues.length) process.exitCode = 1
}
