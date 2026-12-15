// Run from a project with @napi-rs/canvas installed, or call draw from a browser.
import { gait, writeFrame, cutaway, attach } from './motion.mjs'
function line(c, a, b, ...pts) {
  c.beginPath()
  c.moveTo(...a)
  for (const p of [b, ...pts]) c.lineTo(...p)
  c.stroke()
}
function oval(c, x, y, r, s, color) {
  c.beginPath()
  c.ellipse(x, y, r, s, 0, 0, 2 * Math.PI)
  c.fillStyle = color
  c.fill()
  c.stroke()
}
// Original calibration character. Use the same signed rig for both actors.
export function walker(c, x0, x, direction, run = false) {
  const legs = gait({ x0, x, dir: direction, run })
  const y = legs[0].hip[1]
  c.save()
  c.lineWidth = 3.1
  c.lineCap = 'round'
  c.lineJoin = 'round'
  c.strokeStyle = '#281e2a'
  for (const a of legs) line(c, a.hip, a.knee, a.foot, [a.foot[0] + direction * 5, a.foot[1]])
  const arm = ({ shoulder, elbow, hand }) => line(c, shoulder, elbow, hand)
  arm(legs[1])
  // Mirror the local art once. Joint positions already include direction.
  c.save()
  c.translate(x, y)
  c.scale(direction, 1)
  oval(c, 0, -29, 22, 35, '#253661')
  c.beginPath()
  c.roundRect(-22, -67, 44, 51, [20, 20, 2, 2])
  c.fillStyle = '#fff4d9'
  c.fill()
  c.stroke()
  c.fillStyle = '#268c86'
  c.fillRect(-21, -37, 42, 6)
  oval(c, 0, -94, 32, 32, '#fff0cf')
  c.beginPath()
  c.moveTo(-31, -92)
  c.bezierCurveTo(-43, -139, 30, -136, 31, -106)
  c.lineTo(3, -109)
  c.lineTo(-8, -102)
  c.lineTo(-11, -108)
  c.closePath()
  c.fillStyle = '#34231c'
  c.fill()
  c.stroke()
  for (const dx of [-5, 18]) {
    oval(c, dx, -93, 7, 8, '#fff')
    oval(c, dx + 3, -93, 1.5, 2, '#242033')
  }
  c.beginPath()
  c.arc(10, -84, 9, 0.5, 2.4)
  c.stroke()
  c.restore()
  arm(legs[0])
  c.restore()
}
export const marks = [
  [
    [25, 132],
    [80, 80],
    [139, 132],
  ],
  [
    [41, 117],
    [41, 165],
    [123, 165],
    [123, 117],
  ],
  Array.from({ length: 65 }, (_, j) => [
    81 + 14 * Math.cos((j * Math.PI) / 32),
    128 + 14 * Math.sin((j * Math.PI) / 32),
  ]),
]
export function draw(c, t) {
  c.save()
  c.fillStyle = '#a0daee'
  c.fillRect(0, 0, 960, 270)
  c.fillStyle = '#efbe7a'
  c.fillRect(0, 222, 960, 48)
  c.strokeStyle = '#a17656'
  for (let i = 0; i < 320; i += 22) line(c, [i, 225], [i, 234])
  c.save()
  c.translate(0, 221)
  walker(c, 272, 272 - 212 * t, -1)
  c.restore()
  c.lineWidth = 4
  c.strokeStyle = '#30222b'
  c.lineJoin = 'round'
  c.save()
  c.translate(320, 25)
  c.fillStyle = '#fff2c8'
  c.fillRect(0, 0, 296, 216)
  writeFrame(c, marks, t, (p, down) => {
    p.fillStyle = down ? '#e98e19' : '#9da0a8'
    p.fillRect(18, -7, 133, 14)
    p.strokeRect(18, -7, 133, 14)
    p.beginPath()
    p.moveTo(0, 0)
    p.lineTo(18, -7)
    p.lineTo(18, 7)
    p.closePath()
    p.fillStyle = '#553424'
    p.fill()
  })
  c.restore()
  c.save()
  c.translate(670, 24)
  cutaway(
    c,
    [12, 12, 204, 192],
    t,
    (p) => {
      p.fillStyle = '#166b69'
      p.fillRect(0, 0, 228, 218)
      p.fillStyle = '#ffd15a'
      p.fillRect(61, 56, 106, 65)
      p.fillStyle = '#1b2832'
      p.fillRect(71, 165, 86, 16)
    },
    (p) => {
      p.fillStyle = '#17273b'
      p.fillRect(0, 0, 228, 218)
      for (const j of [0, 1]) {
        const x = 70 + j * 87,
          y = 68 + j * 41
        oval(p, x, y, 46, 46, '#407785')
        for (let i = 0; i < 6; i++) {
          const a = (i * Math.PI) / 3 + (1 - 2 * j) * t * 5
          oval(p, x + 29 * Math.cos(a), y + 29 * Math.sin(a), 11, 11, i ? '#ffcb41' : '#ff6641')
        }
      }
      const a = attach([115, 131 + Math.min(1, Math.max(0, (t - 0.52) / 0.25)) * 40], [0, 0], 0.18)
      p.transform(...a)
      p.fillStyle = '#fff2a1'
      p.fillRect(-22, -9, 44, 18)
    },
  )
  c.restore()
  c.restore()
}
