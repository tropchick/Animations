import * as T from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
export const V = (...a) => new T.Vector3(...a),
  C = (x) => new T.Color(x)
export const rng = (seed) => () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296
export function canvas(w, h = w) {
  const a = document.createElement('canvas')
  a.width = w
  a.height = h
  return a
}
export function texture(a, dynamic = false) {
  const m = new T.CanvasTexture(a)
  m.colorSpace = T.SRGBColorSpace
  if (dynamic) {
    m.generateMipmaps = false
    m.minFilter = T.LinearFilter
  }
  return m
}
export function mesh(parent, g, m, x = 0, y = 0, z = 0, cast = true, receive = true) {
  const o = new T.Mesh(g, m)
  o.position.set(x, y, z)
  parent.add(o)
  o.castShadow = cast
  o.receiveShadow = receive
  return o
}
export const diffuse = (color, map) => new T.MeshLambertMaterial({ color, map: map || null })
export function block(parent, xyz, size, color, r = 0) {
  const geom = r ? new RoundedBoxGeometry(...size, 2, r) : new T.BoxGeometry(...size)
  return mesh(parent, geom, color.isMaterial ? color : diffuse(color), ...xyz)
}
// Static batches, with normal variation and optional baked gradients.
export function batch(parent) {
  let geos = []
  function add(g, color, xyz, scale, rotation = [0, 0, 0], bottom = 1) {
    g = g.index ? g.toNonIndexed() : g
    g.deleteAttribute('uv')
    const base = C(color),
      pos = g.attributes.position,
      cols = new Float32Array(pos.count * 3)
    for (let i = 0; i < pos.count; i++) {
      const k = T.MathUtils.lerp(bottom, 1, T.MathUtils.clamp(0.5 + pos.getY(i) * 0.75, 0, 1))
      cols.set([base.r * k, base.g * k, base.b * k], i * 3)
    }
    g.setAttribute('color', new T.BufferAttribute(cols, 3))
    g.scale(...scale)
    g.applyMatrix4(new T.Matrix4().makeRotationFromEuler(new T.Euler(...rotation)))
    g.translate(...xyz)
    geos.push(g)
  }
  return {
    box: (...a) => add(new T.BoxGeometry(), ...a),
    rock: (...a) => add(new T.IcosahedronGeometry(1, 0), ...a),
    finish(cast = true, receive = true) {
      const all = mergeGeometries(geos)
      geos = []
      return mesh(parent, all, new T.MeshLambertMaterial({ vertexColors: true }), 0, 0, 0, cast, receive)
    },
  }
}
let penumbra
export function ao(parent, x, y, z, w, d, opacity = 0.55) {
  if (!penumbra) {
    const a = canvas(128),
      c = a.getContext('2d'),
      g = c.createRadialGradient(64, 64, 0, 64, 64, 64)
    for (const [u, v] of [
      [0, 1],
      [0.28, 0.72],
      [0.59, 0.23],
      [1, 0],
    ])
      g.addColorStop(u, 'rgba(255,255,255,' + v + ')')
    c.fillStyle = g
    c.fillRect(0, 0, 128, 128)
    penumbra = texture(a)
  }
  const m = new T.MeshBasicMaterial({
    map: penumbra,
    color: 0x261126,
    transparent: true,
    opacity,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  })
  const o = mesh(parent, new T.PlaneGeometry(w, d), m, x, y + 0.002, z, false, false)
  o.rotation.x = -Math.PI / 2
  return o
}
function skyMap(seed, evening) {
  const a = canvas(1024, 1024),
    c = a.getContext('2d'),
    rand = rng(seed)
  const g = c.createLinearGradient(0, 0, 0, 570)
  for (const [i, col] of evening
    ? [
        [0, '#403769'],
        [0.26, '#d67588'],
        [0.63, '#ffb678'],
        [0.95, '#ffe19d'],
      ]
    : [
        [0, '#468dcd'],
        [0.38, '#5daae1'],
        [0.72, '#bcdcef'],
        [1, '#ffefcb'],
      ])
    g.addColorStop(i, col)
  c.fillStyle = g
  c.fillRect(0, 0, 1024, 1024)
  c.save()
  c.transform(1, -0.12, 0, 1, 0, 0)
  c.filter = 'blur(8px)'
  for (let j = 0; j < 20; j++) {
    const x = rand() * 1100,
      y = 15 + rand() * 352
    for (let i = 0; i < 23; i++) {
      c.beginPath()
      c.fillStyle = evening ? '#ffdab20b' : '#fffdf20b'
      c.ellipse(x + rand() * 225, y + rand() * 22, rand() * 106, rand() * 12, 0, 0, 7)
      c.fill()
    }
  }
  c.restore()
  return texture(a)
}
export function stage({ width, height, seed = 182, shadows = 2048 }) {
  const renderer = new T.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
  })
  renderer.setSize(width, height, false)
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(39, width / height, 0.035, 120)
  const day = skyMap(seed, false),
    night = skyMap(seed, true)
  const bg = canvas(1024),
    ctx = bg.getContext('2d')
  scene.background = texture(bg, true)
  scene.fog = new T.FogExp2(0x9abed5, 0.012)
  const key = new T.DirectionalLight(),
    fill = new T.HemisphereLight()
  key.position.set(6.7, 9, 4.7)
  key.castShadow = true
  Object.assign(key.shadow.camera, { left: -6, right: 6, bottom: -5, top: 6, near: 0.5, far: 34 })
  key.shadow.mapSize.set(shadows, shadows)
  key.shadow.radius = 2.2
  key.shadow.bias = -0.00022
  key.shadow.normalBias = 0.007
  scene.add(key, fill, key.target)
  let old = -1
  function light(t = 0) {
    if (t === old) return
    old = t
    ctx.drawImage(day.image, 0, 0)
    ctx.globalAlpha = t
    ctx.drawImage(night.image, 0, 0)
    ctx.globalAlpha = 1
    scene.background.needsUpdate = true
    key.color.copy(C(0xffedcd).lerp(C(0xff9f64), t))
    key.intensity = 3.22 - 2.85 * t
    fill.color.copy(C(0xc3d2ee).lerp(C(0xaca8ed), t))
    fill.groundColor.copy(C(0xffcf9a).lerp(C(0xcf8cb2), t))
    fill.intensity = 1.05 - 0.56 * t
    scene.fog.color.copy(C(0xa6cde9).lerp(C(0xbf7393), t))
    scene.fog.density = 0.009 + 0.004 * t
  }
  light()
  function lens(eye, target, fov = 39) {
    camera.position.set(...eye)
    camera.up.set(0, 1, 0)
    camera.lookAt(...target)
    camera.fov = fov
    camera.updateProjectionMatrix()
    camera.updateMatrixWorld()
  }
  function screen(point) {
    const { x, y, z } = point.clone().project(camera)
    return [(width * (1 + x)) / 2, (height * (1 - y)) / 2, z]
  }
  // Capture only plain numbers so a later pose cannot alter a previous frame's checks.
  // World points for contact, projected points for pointing/occlusion.
  function audit({ shot, mode = 'move', pins = [], actors = {}, contact = {}, pointing = {} }) {
    if (shot == null || !['lock', 'track', 'move'].includes(mode))
      throw Error('Provide shot and camera mode')
    const plants = {},
      pairs = {}
    for (const [name, body] of Object.entries(actors))
      body.feet.forEach(({ down, at }, i) => {
        if (down) plants[name + '.' + i] = at.toArray()
      })
    for (const [key, [a, b]] of Object.entries(contact))
      pairs[key] = [screen(a), screen(b), a.distanceTo(b)]
    for (const [key, [a, b]] of Object.entries(pointing)) pairs[key] = [screen(a), screen(b), null]
    return {
      shot,
      mode,
      width,
      height,
      pins: pins.map(screen),
      eye: camera.position.toArray(),
      plants,
      pairs,
    }
  }
  return { scene, renderer, camera, light, lens, screen, key, fill, width, height, audit }
}
// Texture is stable in world space. Tiny broken flecks and broader patches serve different distances.
export function ground(scene, seed = 144) {
  const a = canvas(1536),
    c = a.getContext('2d'),
    r = rng(seed)
  c.fillStyle = '#e3b470'
  c.fillRect(0, 0, 1536, 1536)
  for (let i = 0; i < 4100; i++) {
    const big = i < 85,
      x = r() * 1536,
      y = r() * 1536,
      d = big ? 75 + r() * 224 : 1 + 4 * r() ** 3
    c.fillStyle = big ? (r() > 0.5 ? '#aa582109' : '#ffe6b50f') : r() > 0.43 ? '#fff5b478' : '#86481752'
    c.beginPath()
    c.ellipse(x, y, d, d * (0.41 + 0.52 * r()), r() * Math.PI, 0, 7)
    c.fill()
  }
  const map = texture(a)
  map.wrapS = map.wrapT = T.RepeatWrapping
  map.repeat.set(10, 10)
  map.anisotropy = 8
  const plane = mesh(scene, new T.PlaneGeometry(64, 64), diffuse(0xffffff, map), 0, 0, 0, false, true)
  plane.rotation.x = -Math.PI / 2
  return plane
}
export function grove(scene, seed = 291) {
  const r = rng(seed),
    b = batch(scene)
  function pine(x, z, h) {
    const bark = C(0xc15e30).multiplyScalar(0.68 + r() * 0.52)
    b.box(bark, [x, h * 0.47 - 0.026, z], [0.015 * h, 0.94 * h, 0.015 * h], [0, r(), 0], 0.46)
    const hue = r()
    for (let j = 0; j < 9; j++) {
      const t = j / 9,
        y = h * (0.36 + t * 0.68),
        a = j * 2.39 + r() * 0.7
      const d = h * (0.143 - 0.118 * t) * (0.69 + r() * 0.49),
        dx = d * Math.cos(a),
        dz = d * Math.sin(a)
      const leaf = C(0x123e26)
        .lerp(C(0x28633a), hue)
        .multiplyScalar(0.59 + 0.51 * t + 0.34 * r())
      b.box(bark, [x + dx * 0.5, y - 0.09, z + dz * 0.5], [d * 1.1, 0.051, 0.058], [0, -a, 0.2])
      for (let k = 0; k < 3; k++) {
        const q = d * (0.37 + k * 0.32)
        b.rock(
          leaf.clone().multiplyScalar(0.86 + 0.21 * r()),
          [x + q * Math.cos(a), y + k * 0.029, z + q * Math.sin(a)],
          [0.041 * h + q * 0.44, 0.027 * h + q * 0.067, 0.043 * h + q * 0.37],
          [0.06, r() * 3, r() * 0.12],
          0.46,
        )
      }
    }
    b.rock(0x235236, [x, h, z], [0.038 * h, 0.038 * h, 0.039 * h])
  }
  for (let i = 0; i < 52; i++) pine((r() - 0.5) * 43, -11 - r() * 18, 4 + r() * 6.8)
  for (let i = 0; i < 15; i++) pine((i - 7) * 1.95 + r(), -6 - r() * 6, 3.95 + 2.52 * r())
  function aspen(x, z, h) {
    for (let j = -1; j < 2; j++) {
      b.box(0xffe6b7, [x + j * 0.16, h * 0.4, z], [0.057, h * 0.82, 0.067], [0, 0, -0.074 * j], 0.58)
      for (let i = 0; i < 13; i++)
        b.box(0x886047, [x + j * (0.04 + i * 0.019), 0.14 + i * 0.234, z + 0.033], [0.04, 0.013, 0.012])
      for (let k = 0; k < 8; k++) {
        const a = 2.4 * k,
          scale = 0.42 + r() * 0.38
        b.rock(
          [0xfbc032, 0xf5a622, 0xf5b111, 0xe68c0f][k % 4],
          [x + j * 0.42 + Math.sin(a) * 0.5, h * (0.78 + r() * 0.19), z + Math.cos(a) * 0.58],
          [scale, scale, scale],
          [r(), r(), a],
          0.5,
        )
      }
    }
  }
  aspen(2.16, -7.3, 3.51)
  aspen(-6.5, -8.7, 4.85)
  aspen(7.7, -9.6, 4.9)
  for (let i = 0; i < 95; i++)
    b.rock(
      i % 2 ? 0x254231 : 0x152f21,
      [(r() - 0.5) * 36, 0.41, -12 - r() * 4],
      [1.1 + r(), 0.7 + 1.5 * r(), 1.44],
    )
  for (let i = 0; i < 115; i++)
    b.rock(
      i % 2 ? 0x617e3d : 0x365433,
      [(r() - 0.5) * 31, 0.04, -6.8 - r() * 4],
      [0.41 + r(), 0.17 + 0.47 * r(), 0.64],
    )
  for (let i = 0; i < 185; i++)
    b.rock(
      i % 3 ? 0x657635 : 0x9ca653,
      [(r() - 0.5) * 18, 0.015, -5.7 - r() * 1.08],
      [0.16 + r() * 0.3, 0.045 + 0.14 * r(), 0.43],
    )
  return b.finish(false, true)
}

// Timber stop. The side walls, reveals and eaves remain solid as the camera travels.
export function lodge(scene, x = -4.85, z = -3.6, angle = 0.32) {
  const g = new T.Group()
  scene.add(g)
  g.position.set(x, 0, z)
  g.rotation.y = angle
  const b = batch(g),
    r = rng(41),
    cream = 0xffdfa0,
    mahogany = 0x5b2918
  b.box(0x56301b, [0, 1.53, -1.67], [6.62, 2.88, 3.32])
  for (let i = 0; i < 18; i++) {
    const y = 0.28 + i * 0.151
    const brown = C(0x95522a).multiplyScalar(0.78 + r() * 0.36)
    b.box(brown, [0, y, 0], [6.65, 0.145, 0.09], [0, 0, 0], 0.72)
    b.box(brown, [3.32, y, -1.62], [0.09, 0.145, 3.32], [0, 0, 0], 0.71)
    for (let k = 0; k < 8; k++)
      b.box(
        C(brown).multiplyScalar(1.09 + r() * 0.31),
        [(r() - 0.5) * 6, y + r() * 0.108 - 0.055, 0.047],
        [0.09 + 0.37 * r(), 0.004, 0.003],
      )
  }
  for (let j of [-3.23, 3.23]) b.box(mahogany, [j, 1.54, 0.06], [0.16, 2.96, 0.14])
  for (let j of [-1, 1]) {
    b.box(0x32232a, [0, 3.39, -1.62 + j * 0.99], [7.29, 0.17, 2.27], [-j * 0.41, 0, 0])
    b.box(0x754028, [0, 3.29, -1.62 + j * 0.99], [7.12, 0.13, 2.22], [-j * 0.41, 0, 0])
    for (let i = -5; i <= 5; i++)
      b.box(mahogany, [i * 0.63, 3.19, -1.62 + j * 0.99], [0.103, 0.14, 2.14], [-j * 0.41, 0, 0])
  }
  for (let j of [-2.09, 2.09]) {
    b.box(0x291e1a, [j, 1.69, 0.06], [1.09, 1.34, 0.063])
    b.box(0x202c2e, [j, 1.69, 0.102], [0.96, 1.21, 0.04])
    for (let k of [-1, 0, 1]) {
      b.box(cream, [j + 0.505 * k, 1.69, 0.14], [k ? 0.074 : 0.039, 1.31, 0.08])
      b.box(cream, [j, 1.69 + 0.61 * k, 0.15], [1.09, k ? 0.082 : 0.045, 0.1])
      if (k) {
        b.box(0x354122, [j + k * 0.83, 1.69, 0.093], [0.5, 1.31, 0.06])
        for (let i = 0; i < 9; i++)
          b.box(0x596a37, [j + k * 0.83, 1.13 + i * 0.14, 0.128], [0.49, 0.129, 0.054], [0.11, 0, 0], 0.65)
      }
    }
    b.box(cream, [j, 1, 0.195], [1.22, 0.08, 0.23])
  }
  b.box(0x321f18, [0, 1.21, 0.085], [1.29, 2.13, 0.14])
  for (let j of [-1, 1]) b.box(cream, [j * 0.64, 1.21, 0.17], [0.089, 2.2, 0.11])
  for (let i = 0; i < 6; i++) b.box(0x305953, [-0.5 + 0.2 * i, 1.21, 0.17], [0.192, 2.1, 0.04])
  b.box(cream, [0, 2.28, 0.17], [1.39, 0.093, 0.11])
  b.rock(0xf7b64f, [0.47, 1.14, 0.24], [0.063, 0.063, 0.071])
  for (let i = 0; i < 2; i++)
    b.box(0x994a21, [0, 0.061 + i * 0.115, 0.54 - i * 0.18], [1.7, 0.117, 1.11 - i * 0.3], [0, 0, 0], 0.54)
  for (let j = -4; j <= 4; j++) b.box(0x652911, [j * 0.78, 0.122, 0], [0.18, 0.25, 0.21])
  b.finish()
  ao(g, 0, 0, 0, 9, 2.61, 0.71)
  return g
}
export function rail(scene, z = -4.9) {
  const b = batch(scene)
  for (let i = 0; i < 14; i++) {
    const x = i * 1.6 - 8
    b.box(0x864524, [x, 0.42, z], [0.105, 0.84, 0.105], [0, 0, 0], 0.41)
    b.rock(0x97613a, [x, 0.844, z], [0.09, 0.072, 0.089])
    for (let y of [0.29, 0.66]) b.box(0xb17946, [x + 0.8, y, z - 0.067], [1.61, 0.092, 0.057])
    ao(scene, x, 0, z, 0.42, 0.34)
  }
  return b.finish()
}
// Resolve shutter samples at subframe times. Never average across an edit.
export function expose(stage, options, pose, limits, after) {
  const { width: w, height: h, samples } = options,
    { renderer, scene, camera } = stage
  const a = canvas(w, h),
    c = a.getContext('2d', { alpha: false }),
    out = canvas(w, h),
    o = out.getContext('2d', { alpha: false })
  const sync = options.sync,
    gl = renderer.getContext(),
    raw = sync ? new Uint8Array(w * h * 4) : null,
    buffer = sync ? canvas(w, h) : null
  const overlay = after ? canvas(w, h) : null,
    layer = overlay?.getContext('2d', { alpha: false })
  const film = canvas(256),
    fc = film.getContext('2d'),
    rand = rng(1134),
    grain = fc.createImageData(256, 256)
  for (let i = 0; i < grain.data.length; i += 4) {
    grain.data.fill(rand() > 0.5 ? 0 : 255, i, i + 3)
    grain.data[i + 3] = Math.floor(rand() * 5)
  }
  fc.putImageData(grain, 0, 0)
  const pat = o.createPattern(film, 'repeat')
  const fade = o.createRadialGradient(
    w * 0.5,
    h * 0.45,
    0.22 * h,
    w * 0.5,
    h * 0.45,
    Math.hypot(w * 0.53, h * 0.61),
  )
  fade.addColorStop(0, 'rgba(39,12,10,0)')
  fade.addColorStop(1, 'rgba(39,12,10,.137)')
  return (f) => {
    const [first, end] = limits(f)
    if (f < first || f >= end) throw Error('Missing shot ' + f)
    let metrics
    for (let j = 0; j < samples; j++) {
      const tick = T.MathUtils.clamp(f + ((j + 0.5) / samples - 0.5) * 0.49, first, end - 1)
      const data = pose(tick)
      if (stage.paint) stage.paint()
      else renderer.render(scene, camera)
      if (gl.isContextLost()) throw Error('WebGL context lost. Try --software or another browser.')
      const dest = layer ?? c
      c.globalAlpha = 1 / (j + 1)
      if (sync) {
        gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, raw)
        buffer.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(raw.buffer), w, h), 0, 0)
        dest.save()
        dest.translate(0, h)
        dest.scale(1, -1)
        dest.drawImage(buffer, 0, 0)
        dest.restore()
      } else dest.drawImage(renderer.domElement, 0, 0)
      // Composite each exposure separately. The opacity of a glow must not depend on shutter samples.
      if (after) {
        layer.save()
        after(layer, tick)
        layer.restore()
        c.drawImage(overlay, 0, 0)
      }
      c.globalAlpha = 1
      if (j === Math.floor(samples / 2)) metrics = data
    }
    if (samples % 2 === 0) metrics = pose(f)
    o.drawImage(a, 0, 0)
    o.fillStyle = fade
    o.fillRect(0, 0, w, h)
    o.fillStyle = pat
    o.fillRect(0, 0, w, h)
    return { image: out, metrics }
  }
}

// Preserve the main silhouette. A background tap in the soft focus pass cannot
// borrow a colour from a sharper, closer fragment (prevents a dark outline halo).
export function focus(st) {
  const { width: w, height: h, camera, renderer, scene } = st
  const target = new T.WebGLRenderTarget(w, h, { depthTexture: new T.DepthTexture(w, h), samples: 4 })
  target.texture.colorSpace = T.SRGBColorSpace
  const post = new T.Scene(),
    eye = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1)
  const uniforms = {
    rgb: { value: target.texture },
    depth: { value: target.depthTexture },
    px: { value: new T.Vector2(1 / w, 1 / h) },
    ranges: { value: new T.Vector4(camera.near, camera.far, 4, 1) },
  }
  const material = new T.ShaderMaterial({
    uniforms,
    vertexShader: `
  varying vec2 v;
  void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}
 `,
    fragmentShader: `
  uniform sampler2D rgb, depth;
  uniform vec2 px;
  uniform vec4 ranges;
  varying vec2 v;
  float metres(vec2 pt){
   float n=ranges.x,f=ranges.y,raw=texture2D(depth,pt).r;
   return n*f/(f-raw*(f-n));
  }
  void main(){
   float d=metres(v);
   vec3 col=texture2D(rgb,v).rgb;
   float strength=smoothstep(.22,5.1,d-ranges.z)*ranges.w;
   if(strength>.15){
    float count=1.;
    for(int i=1;i<=16;i++){
     float a=2.39996*float(i);
     vec2 q=v+px*vec2(cos(a),sin(a))*strength*sqrt(float(i)/16.);
     if(metres(q)>ranges.z+.15){col+=texture2D(rgb,q).rgb;count+=1.;}
    }
    col/=count;
   }
   // Warm backlight in the haze, keeping near skin tones separate.
   vec2 offset=(v-vec2(.565,.551))*vec2(px.y/px.x,1.);
   float glow=exp(-19.*dot(offset,offset))*smoothstep(4.,24.,d);
   col=pow(max(col,vec3(0.)),vec3(1.055))*vec3(1.064,1.019,1.034);
   col+=vec3(.69,.42,.13)*glow;
   gl_FragColor=vec4(col,1.);
   #include <colorspace_fragment>
  }`,
    depthWrite: false,
    depthTest: false,
  })
  post.add(new T.Mesh(new T.PlaneGeometry(2, 2), material))
  st.paint = () => {
    renderer.setRenderTarget(target)
    renderer.render(scene, camera)
    renderer.setRenderTarget(null)
    renderer.render(post, eye)
  }
  return (metres, blurAt1080) => {
    uniforms.ranges.value.set(camera.near, camera.far, metres, (blurAt1080 * Math.min(w, h)) / 1080)
  }
}
