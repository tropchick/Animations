// Run from the project with three and esbuild. No persistent server or browser profile.
const fs = require('node:fs'),
  path = require('node:path'),
  os = require('node:os')
const { spawn } = require('node:child_process'),
  http = require('node:http')
const args = process.argv.slice(2),
  arg = (k, d) => (args.includes('--' + k) ? args[args.indexOf('--' + k) + 1] : d)
const W = Number(arg('width', 540)),
  H = Number(arg('height', 960)),
  samples = Number(arg('samples', 1))
const out = path.resolve(arg('out', 'preview')),
  key = '/' + require('node:crypto').randomBytes(20).toString('hex') + '/'
const entry = path.resolve(arg('entry', path.join(__dirname, 'airmail.mjs')))
const samplesByEntry = {
  'airmail.mjs': '0,31,56,80,113,147,167,208,225,249,284,316,348,359',
  'twilight.mjs': '0,16,36,48,59,65,72,89,98',
  'plaza.mjs': '0,20,48,57,75,90,114,124,156,194',
  'vision.mjs': '0,20,48,64,76,89,104,121,154',
}
const frames = arg('frames', samplesByEntry[path.basename(entry)] ?? '0,24,57,79,103,127,150,180,212')
  .split(',')
  .flatMap((item) => {
    const [a, b = a] = item.split('-').map(Number)
    if (!Number.isInteger(a) || !Number.isInteger(b) || a < 0 || b < a || b > 999999)
      throw Error('Use --frames 1,3-6')
    return Array.from({ length: b - a + 1 }, (_, i) => a + i)
  })
if (
  ![W, H, samples].every(Number.isInteger) ||
  samples < 1 ||
  samples > 16 ||
  Math.min(W, H) < 100 ||
  Math.max(W, H) > 8192
)
  throw Error('Check resolution and sample count')
if (
  !args.includes('--replace') &&
  frames.some((i) =>
    ['.jpg', '.json'].some((ext) => fs.existsSync(path.join(out, String(i).padStart(6, '0') + ext))),
  )
)
  throw Error('Use a new --out directory or --replace for these frames')
const shellDir = path.join(process.env.LOCALAPPDATA || os.homedir(), 'ms-playwright')
const shells = fs.existsSync(shellDir)
  ? fs
      .readdirSync(shellDir)
      .filter((v) => v.startsWith('chromium_headless_shell-'))
      .sort()
      .reverse()
      .map((v) => path.join(shellDir, v, 'chrome-headless-shell-win64', 'chrome-headless-shell.exe'))
  : []
const bundled = fs.existsSync(shellDir)
  ? fs
      .readdirSync(shellDir)
      .filter((v) => v.startsWith('chromium-'))
      .sort()
      .reverse()
      .map((v) => path.join(shellDir, v, 'chrome-win64', 'chrome.exe'))
  : []
const exe = [
  arg('browser'),
  process.env.CHROME_PATH,
  ...bundled,
  ...['PROGRAMFILES(X86)', 'PROGRAMFILES', 'LOCALAPPDATA'].flatMap((s) =>
    ['Microsoft/Edge/Application/msedge.exe', 'Google/Chrome/Application/chrome.exe'].map((v) =>
      path.join(process.env[s] || '', v),
    ),
  ),
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ...shells,
].find((s) => s && fs.existsSync(s))
if (!exe) throw Error('Provide --browser with a Chrome or Edge executable')
const project = require('node:module').createRequire(path.resolve('package.json'))
const js = project('esbuild').buildSync({
  entryPoints: [entry],
  bundle: true,
  format: 'iife',
  globalName: 'Kit',
  write: false,
  nodePaths: project.resolve.paths('three'),
}).outputFiles[0].contents
fs.mkdirSync(out, { recursive: true })
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'toon-test-'))
let index = 0,
  child,
  timer,
  ending = false
function finish(error) {
  if (ending) return
  ending = true
  clearTimeout(timer)
  server.close()
  server.closeAllConnections()
  if (error) {
    console.error(error)
    process.exitCode = 1
  } else console.log(index, 'images in', out)
  if (child) child.kill()
  setTimeout(() => {
    try {
      fs.rmSync(temp, { recursive: true, force: true, maxRetries: 4, retryDelay: 200 })
    } catch {
      console.warn('Temporary browser folder:', temp)
    }
  }, 600)
}
function timeout() {
  clearTimeout(timer)
  // Compiling shadows on a cold software renderer can outlast the first frame.
  const seconds = index === 0 ? 300 : 120
  timer = setTimeout(() => finish('No frame received for ' + seconds + 's. Check WebGL2 and browser.'), seconds * 1000)
}
const quality = Number(arg('quality', 0.97))
if (!Number.isFinite(quality) || quality < 0.5 || quality > 1)
  throw Error('Use a JPEG quality from 0.5 to 1')
const cfg = { sync: !args.includes('--fast-copy'), width: W, height: H, frames, samples, quality }
const html = `<!doctype html><meta charset="utf-8"><script>
const send=(name,body)=>fetch(name,{method:'POST',body})
onerror=(m,url,l,c,e)=>send("error",m+' '+e?.stack)
</script><script src="kit.js"></script><script>
(async()=>{
 const options=${JSON.stringify(cfg)}
 const draw=await Kit.setup(options)
 for(const i of options.frames){
  const {image,metrics}=await draw(i)
  if(image.width!==options.width||image.height!==options.height)throw Error('Output size mismatch')
  const pic=await new Promise(resolve=>image.toBlob(resolve,'image/jpeg',options.quality))
  if(!pic)throw Error('JPEG encoding failed')
  if(!(await send('f/'+i,pic)).ok)throw Error('Write error')
  if(metrics)await send('audit/'+i,JSON.stringify(metrics))
 }
 await send('end','ok')
})().catch(e=>send('error',e+' '+e.stack))
</script>`
const server = http.createServer((req, res) => {
  if (!req.url.startsWith(key)) {
    res.writeHead(404)
    res.end()
    return
  }
  const route = req.url.slice(key.length)
  if (route === '') return res.end(html)
  if (route === 'kit.js') {
    res.setHeader('content-type', 'text/javascript')
    return res.end(js)
  }
  let parts = [],
    bytes = 0
  req.on('data', (v) => {
    if ((bytes += v.length) > 32000000) req.destroy()
    else parts.push(v)
  })
  req.on('end', () => {
    try {
      const data = Buffer.concat(parts)
      if (route === 'error') {
        res.end()
        return finish(data.toString().slice(0, 2000))
      }
      if (route === 'end') {
        res.end()
        return finish(index === frames.length ? null : 'Incomplete render')
      }
      const id = route.startsWith('audit/') ? frames[index - 1] : frames[index]
      const file = path.join(out, String(id).padStart(6, '0'))
      if (route === 'f/' + id && data[0] === 255 && data[1] === 216 && index < frames.length) {
        fs.writeFileSync(file + '.jpg', data)
        index++
        timeout()
        if (index % 30 === 0) console.log(index + '/' + frames.length)
      } else if (route === 'audit/' + id && index > 0) {
        JSON.parse(data)
        fs.writeFileSync(file + '.json', data)
      } else throw Error('Bad output request')
      res.end('ok')
    } catch (e) {
      res.end()
      finish(e)
    }
  })
})
process.once('SIGINT', () => finish('Interrupted'))
server.listen(0, '127.0.0.1', () => {
  timeout()
  child = spawn(
    exe,
    [
      '--headless=new',
      '--no-first-run',
      '--disable-extensions',
      '--disable-background-networking',
      '--enable-unsafe-swiftshader',
      ...(args.includes('--software') || shells.includes(exe) ? ['--use-angle=swiftshader'] : []),
      '--user-data-dir=' + temp,
      'http://127.0.0.1:' + server.address().port + key,
    ],
    { windowsHide: true, stdio: ['ignore', 'ignore', args.includes('--log') ? 'inherit' : 'ignore'] },
  )
  child.once('error', finish)
  child.once('exit', (code, signal) => {
    if (!ending) finish('Browser stopped (' + (signal || code) + '). Use --log for more detail.')
  })
})
