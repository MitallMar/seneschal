// Изолированный вход WebView для страницы 05. Ни одного вызова рабочего приложения.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright-core");

async function main() {
  const name = process.argv[2] || "";
  assert.match(name, /^(run|questions|idle|idle-more)-[0-9a-f]{10}$/);
  const base = path.join(process.env.LOCALAPPDATA, "Seneschal", "UstyeMemory", "pilot-06", name);
  const url = pathToFileURL(path.resolve(__dirname, "../monitor/index.html")).href;
  const resources = ["index.html", "style.css", "app.js"].map(x => new URL(x, url).href);
  const browser = await chromium.launch({channel: "chrome", headless: true,
    args: ["--disable-background-networking", "--mute-audio"]});
  try {
    const page = await browser.newPage({ viewport: {width: 1080, height: 740} });
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on("pageerror", e => errors.push(String(e)));
    await page.route("**/*", route => {
      if (resources.includes(route.request().url())) return route.continue();
      errors.push("Внешний запрос");
      return route.abort();
    });
    await page.addInitScript(() => {
      window.chrome ??= {};
      window.signals = [];
      window.chrome.webview = {
        postMessage(s) { window.signals.push(s); },
        addEventListener(event, callback) {
          if (event === "message") window.paint = data => callback({data: {type:"snapshot", data}});
        }
      };
    });
    await page.goto(url);
    const extended = name.startsWith("idle-more-");
    const cases = name.startsWith("idle-") ?
      [["", "pilot.idle.12.1", "Разобрано " + (extended ? 6 : 4) + " из 10 ходов."]] :
      name.startsWith("questions-") ?
      [["", "pilot.lamp@3", "Пропущен вопрос"], ["later", "pilot.lamp@3", "Ожидает ответа"],
       ["answered", "pilot.lamp@3", "Мастер получил"]] :
      [["rollback", "pilot.lamp"], ["", "pilot.lamp@8"]];
    for (const [part, fact, marker] of cases) {
      const current = path.join(base, part, "Сейчас");
      const data = JSON.parse(fs.readFileSync(path.join(current, "Обзор.json"), "utf8"));
      const brief = fs.readFileSync(path.join(current, "Сводка.txt"), "utf8");
      assert.equal(data.cards.length, 1);
      const card = data.cards[0];
      assert.equal(card.fact, fact);
      assert.equal(card.title, "Учебный макет маяка");
      await page.evaluate(snapshot => window.paint(snapshot), data);
      const step = await page.locator("#detail .next p").innerText();
      assert.equal(step, card.next);
      assert.equal(await page.locator("#detail .last p").innerText(), card.result);
      if (marker) {
        assert(card.result.includes(marker));
        if (name.startsWith("idle-")) {
          assert(card.result.includes("Кто проверит макет после перевозки?"));
          assert.equal(card.result.includes("чехол"), extended);
          assert(!card.result.includes("площадку"));
          assert(step.includes("паузу"));
        } else {
          assert.equal(card.result.includes("Кто проверит крепление перед показом?"), part !== "answered");
        }
      }
      await page.locator("#brief").click();
      assert(await page.locator("#dialog").isVisible());
      const shown = await page.locator("#preview").textContent();
      assert.equal(shown + "\n", brief);
      assert(shown.includes(step));
      await page.locator("#close").click();
      console.log(fact, step);
    }
    assert.deepEqual(await page.evaluate(() => window.signals), ["ready"]);
    assert.deepEqual(errors, []);
    console.log("Chrome", browser.version(), "OK");
  } finally {
    await browser.close();
  }
}

main().catch(e => { console.error(e); process.exitCode = 1; });
