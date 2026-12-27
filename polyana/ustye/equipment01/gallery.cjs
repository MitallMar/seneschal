// Check the local offline review in headless Chrome. No source images are changed.
const path = require("node:path")
const assert = require("node:assert/strict")
const { pathToFileURL } = require("node:url")
const { chromium } = require(process.env.PW_CORE || "playwright-core")

async function test(source) {
  const browser = await chromium.launch({
    executablePath: process.env.CHR_BIN, headless: true,
    args: ["--disable-background-networking", "--mute-audio", "--disable-gpu"]
  })
  try {
    const page = await browser.newPage()
    const issues = []
    page.on("pageerror", e => issues.push(String(e)))
    page.on("requestfailed", r => issues.push(r.url()))
    await page.goto(pathToFileURL(path.resolve(source)).href)
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 900 })
      const seen = new Set()
      const angles = page.locator("#angles button")
      const n = await angles.count()
      assert.ok(n === 2 || n === 7)
      for (let i=0; i<n; ++i) {
        await angles.nth(i).click()
        const states = page.locator("#finishes button")
        const count = await states.count()
        for (let j=0; j<count; ++j) {
          await states.nth(j).click()
          const name = await page.locator("#photo").evaluate(async img => {
            await img.decode()
            if (img.naturalWidth !== 1280 || img.naturalHeight !== 800) throw Error(img.src)
            return img.getAttribute("src")
          })
          seen.add(name)
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
        }
        await page.keyboard.press("ArrowRight")
        assert.equal(await states.first().getAttribute("aria-pressed"), "true")
      }
      assert.equal(seen.size, n===7 ? 19 : 5)
      console.log(width, seen.size, "views decoded")
    }
    assert.deepEqual(issues, [])
  } finally { await browser.close() }
}
test(process.argv[2]).catch(e => { console.error(e); process.exitCode = 1 })
