// Изолированная локальная страница. Тест использует установленный Chrome и playwright-core.
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright-core");

(async () => {
  const b = await chromium.launch({channel:process.env.CHROME_CHANNEL || "chrome", headless:true,
    args:["--disable-background-networking", "--mute-audio"]});
  try {
    const page = await b.newPage();
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on("pageerror", e => errors.push(String(e)));
    page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
    const url = pathToFileURL(path.join(__dirname, "index.html")).href;
    page.on("request", r => {if (r.url() !== url) errors.push(r.url());});
    await page.goto(url);
    const widths = [320,360,390,530,531,750,760,761,768,980,981,1024,1280,1440,1600];
    let count = 0;
    for (const width of widths) {
      await page.setViewportSize({width,height:width < 800 ? 844 : 768});
      const stats = await page.evaluate(() => {
        const $ = sel => document.querySelector(sel);
        const buttons = [...document.querySelectorAll("nav button")];
        let count = 0;
        function expect(ok, label) { if (!ok) throw Error(innerWidth+" "+label); }
        for (const change of [0,1]) for (const reply of [0,1]) {
          $('input[name="change"][value="'+change+'"]').click();
          $('input[name="reply"][value="'+reply+'"]').click();
          for (let n=0; n<8; n++) {
            buttons[n].click();
            const check = (v, s) => expect(v, [change,reply,n,s].join("/"));
            check($("[aria-current=step]") === buttons[n] && $("h2").textContent, "step");
            check(document.documentElement.scrollWidth <= innerWidth+1, "overflow");
            const mobile = innerWidth<=760;
            check((getComputedStyle($("thead")).clipPath!=="none")===mobile, "responsive headings");
            if (mobile) for (const cell of document.querySelectorAll("td[data-label]"))
              check(getComputedStyle(cell,"::before").content.includes(cell.dataset.label),"mobile label");
            const visible = "button,label,h2,tbody th,td,#owner,.tag"+(mobile?"":",thead th");
            for (const el of document.querySelectorAll(visible))
              check(el.scrollWidth <= el.clientWidth+1 || !el.clientWidth, el.textContent);
            check($("#contact").textContent === (reply && n>=5 ? "Тред Б" : "Тред А"), "owner");
            check($("#paint td").textContent.includes("Волна"), "stable drawing");
            const cost = $("#cost").textContent;
            if (n===2) {
              check(cost.includes(change ? "Не прочитано" : "Без изменений"), "unread");
              check($("#fit").textContent.includes(change ? "Прочитано" : "Без изменений"), "seen");
            }
            if (n===3) check(cost.includes(change ? "по старой версии" : "можно принять"), "late");
            if (n===5) check($("#session").textContent.includes(reply ? "команды" : "ответа"), "wait");
            if (n===7) {
              check(document.querySelectorAll("td:last-child .good").length === 3*reply, "review");
              check([...document.querySelectorAll("td:last-child small")].filter(
                el=>el.textContent.includes("сохранён")).length === 2*change, "old reports");
            }
            count++;
          }
        }
        return count;
      });
      count += stats;
    }
    await page.locator("#next").click();
    assert.equal(await page.locator("#prev").isDisabled(),true);
    await page.locator("#next").click();
    assert.equal(await page.locator(".count").innerText(), "2 / 8");
    await page.locator("#prev").click();
    await page.locator("nav button").first().press("ArrowRight");
    assert.equal(await page.locator(".count").innerText(), "2 / 8");
    await page.setViewportSize({width:390,height:844});
    await page.locator("label").filter({hasText:"Только проба"}).click();
    assert.match(await page.locator("#cost").innerText(),/Без изменений/);
    await page.locator("label").filter({hasText:"Нет ответа"}).click();
    assert.match(await page.locator("#session").innerText(),/ответа/);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({widths:widths.length,states:count,external:0,errors:0}));
  } finally { await b.close(); }
})().catch(err=>{ console.error(err); process.exitCode=1; });
