// Проверка локального просмотра. Node с модулем playwright, без подключения к пользовательскому браузеру.
'use strict';
const fs = require('node:fs');
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const file = process.argv[2] || 'C:/Polyana/Ustye/Аудит геймдизайна.html';
const executablePath = process.argv[3] || [
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
].find(p => fs.existsSync(p));
const url = pathToFileURL(file).href;

async function examine(browser, width, height) {
  const page = await browser.newPage({ viewport: { width, height }, offline: true, locale: 'ru-RU' });
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const find = s => page.locator(s);
  const count = async (s, n) => assert.equal(await find(s).count(), n, s);
  const has = async (s, text) => assert((await find(s).innerText()).includes(text), s+' · '+text);
  const jump = async key => {
    if (width <= 1050) await find('#menu').click();
    await find('#rail nav a[href="#'+key+'"]').click();
    assert.equal(new URL(page.url()).hash, '#'+key);
  };
  const lookup = async term => {
    await find('#q').fill(term);
    await find('#q').press('Enter');
  };
  const fits = async () => {
    const over = await page.evaluate(() => {
      const bad = [...document.querySelectorAll('#bar .shell, main table, #sourceScroll, #rail nav, .hit, .issue, #local a')]
        .filter(el => el.clientWidth && el.scrollWidth > el.clientWidth+2)
        .map(el => el.id || el.className || el.tagName);
      if (document.documentElement.scrollWidth > innerWidth+1) bad.push('page');
      return bad;
    });
    assert.deepEqual(over, [], 'Горизонтальный выход за пределы окна '+width+' · '+over.join(', '));
  };
  try {
    await page.goto(url);
    await count('#reader h2', 8);
    await count('#reader [id^="aud-"]', 45);
    await count('#reader .discussion', 15);
    await count('#reader .test', 18);
    await count('table.matrix tr[data-status]', 119);
    await count('dialog tr[data-status]', 119);
    await fits();
    await find('#openCalc').click();
    await has('#timeCalc output', '17,45');
    await find('#timeCalc .actions button').nth(2).click();
    await has('#timeCalc output', 'не хватает 2');
    await find('#timeCalc input').first().fill('40');
    await has('#timeCalc output', '16 мин');
    await find('#timeCalc input').nth(1).fill('0');
    await has('#timeCalc output', 'Проверьте');
    await find('#timeCalc .actions button').nth(1).click();
    await find('#cargoCalc summary').click();
    await has('#cargoCalc output', '-15,9');
    await has('#cargoCalc output', '-22');
    await find('#cargoCalc .actions button').nth(1).click();
    await has('#cargoCalc output', '-29,2');
    await find('#cargoCalc .actions button').nth(3).click();
    await has('#cargoCalc output', '19,3');
    await find('#cashCalc summary').click();
    await has('#cashCalc output', '315');
    await has('#cashCalc output', '74,29');
    await find('#cashCalc .actions button').nth(2).click();
    await has('#cashCalc output', '-1\u00a0560');
    await fits();
    await find('#onlyTrials').click();
    await count('table.matrix tr[data-status]:visible', 24);
    await find('table.matrix a[href="#src-g02-05"]').click();
    await has('#sourceTitle', '02.05');
    await fits();
    await find('#prevRule').click();
    await has('#sourceTitle', '02.04');
    await find('#nextRule').click();
    await find('#sourceScroll tr.focused a[href="#src-g08-01"]').click();
    await has('#sourceTitle', '08.01');
    await page.keyboard.press('Escape');
    await find('#source').waitFor({ state: 'hidden' });
    await count('table.matrix tr[data-status]:visible', 24);
    await find('button[data-key="Принято"]').click();
    await count('table.matrix tr[data-status]:visible', 95);
    await find('#reset').click();
    await count('table.matrix tr[data-status]:visible', 119);
    for (const [k, n] of [4, 24, 12, 5].entries()) {
      await find('#priority').selectOption(String(k));
      await count('#filterList .issue', n);
      await fits();
    }
    await find('#topic').selectOption('Редактура');
    await count('#filterList .issue', 5);
    await find('#priority').selectOption('0');
    await count('#filterList .issue', 0);
    assert(await find('#empty').isVisible());
    await find('#topic').selectOption('Деньги');
    await count('#filterList .issue', 1);
    await lookup('Аванс');
    await count('#filterList .issue', 1);
    await find('#filterList a[href="#d06"]').click();
    assert.equal(new URL(page.url()).hash, '#d06');
    await fits();
    await find('#return').click();
    await count('#filterList .issue', 1);
    await has('#filterList', 'AUD-03');
    await find('#reset').click();
    await lookup('Дара');
    await fits();
    assert(await find('#hits .hit').count() >= 4);
    await lookup('AUD-07');
    assert.equal(await find('#hits .hit').first().getAttribute('href'), '#aud-07');
    await find('#hits .hit').first().click();
    assert.equal(new URL(page.url()).hash, '#aud-07');
    await find('#return').click();
    await has('#hits', 'Осторожность');
    await lookup('несуществующееслово123');
    assert(await find('#empty').isVisible());
    await find('#reset').click();
    await lookup('при');
    await count('#hits .hit', 40);
    await find('#more').click();
    await count('#hits .hit', 80);
    await find('#q').focus();
    await page.keyboard.press('Escape');
    assert(await find('#reader').isVisible());
    await jump('decisions');
    await jump('d15');
    await jump('matrix');
    await jump('m12');
    await jump('issues');
    await jump('aud-33');
    await fits();
    const validated = await page.evaluate(() => {
      const all = selector => [...document.querySelectorAll(selector)];
      const names = all('[id]').map(e => e.id);
      if (new Set(names).size !== names.length) return 'Повтор id';
      for (const a of all('a[href^="#"]')) if (!document.getElementById(a.hash.slice(1))) return a.hash;
      const issues = all('#reader .issue, #reader .filteredRow');
      const select = (id, value) => {
        const el = document.getElementById(id);
        el.value = value;
        el.dispatchEvent(new Event('change'));
      };
      for (const t of all('#topic option').map(x => x.value)) {
        select('topic', t);
        for (const p of ['all', '0', '1', '2', '3']) {
          select('priority', p);
          const expected = issues.filter(x => (p === 'all' || x.dataset.p === p) && (!t || x.dataset.topic === t))
            .map(x => x.querySelector('[id^="aud-"]').id);
          const got = all('#filterList .issue').map(x => x.dataset.item);
          if (got.join() !== expected.join()) return t+' · '+p;
        }
      }
      return 'OK';
    });
    assert.equal(validated, 'OK');
    await find('#reset').click();
    for (const id of ['aud-02', 'd10', 't16']) {
      await page.goto(url+'#'+id);
      await page.reload();
      await page.waitForFunction(key => {
        const y = document.getElementById(key).getBoundingClientRect().top;
        return y > document.getElementById('bar').offsetHeight && y < innerHeight;
      }, id).catch(async ex => {
        const xy = await page.evaluate(key => [location.hash, scrollY,
          document.getElementById(key).getBoundingClientRect().top], id);
        throw new Error('Переход '+width+'×'+height+' '+id+' · '+xy.join(', '), {cause: ex});
      });
    }
    assert.deepEqual(errors, []);
    console.log(width+'×'+height+' · переходы, фильтры, расчёты и встроенный GDD прошли проверку');
  } finally {
    await page.close();
  }
}

(async () => {
  const browser = await chromium.launch({ executablePath, headless: true });
  try {
    for (const [w, h] of [[1440, 900], [1024, 768], [360, 762]]) await examine(browser, w, h);
  } finally {
    await browser.close();
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
