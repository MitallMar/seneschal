// Offline rasterization of two original illustrations, no remote pages or art services.
const fs = require('node:fs')
const path = require('node:path')
const [dest, playwrightPath, executablePath] = process.argv.slice(2)
if (!dest || !playwrightPath || !executablePath) throw Error('Use plates.cjs <out> <playwright-core> <chrome>')
const {chromium} = require(path.resolve(playwrightPath))
async function render() {
  const browser = await chromium.launch({executablePath, headless: true, args: ['--disable-background-networking', '--mute-audio', '--disable-gpu']})
  try {
    const page = await browser.newPage({offline:true})
    await page.route('**/*', route => route.abort())
    for (const f of ['painter.js','settlement.js','atlas.js']) await page.addScriptTag({path:path.join(__dirname, f)})
    for (const scene of ['ustye','atlas']) {
      const data = await page.evaluate(f => window.drawOriginal(f), scene)
      fs.mkdirSync(dest, {recursive:true})
      const out = path.join(dest, scene+'.png')
      fs.writeFileSync(out, Buffer.from(data.split(',')[1], 'base64'))
      console.log(path.basename(out), fs.statSync(out).size)
    }
  } finally { await browser.close() }
}
render().catch(e=>{ console.error(e); process.exitCode = 1 })
