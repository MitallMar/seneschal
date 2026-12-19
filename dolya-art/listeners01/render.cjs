'use strict';
// node render.cjs [path to playwright-core] [output directory]
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {chromium} = require(process.argv[2] || 'playwright-core');
const output = path.resolve(process.argv[3] || path.join(__dirname, '..'));
const titles = ['Слушатель', 'Сторож рамы', 'Подбойный слушатель'];
const levels = ['IV ЯРУС', 'X ЯРУС', 'XIII ЯРУС'];
const sources = ['paper.png', 'Слушатели-форма.png', 'Веера-форма.png', 'Слушатели-сверху.png'];
const dims = {width:2240, height:1410};

async function render() {
  const browser = await chromium.launch({channel:process.env.CHROME_CHANNEL || 'chrome'});
  try {
    const page = await browser.newPage({viewport:dims,deviceScaleFactor:1.5,locale:'ru-RU'});
    const errors = [];
    page.on('pageerror', err => errors.push(err.message));
    page.on('requestfailed', req => errors.push(req.url()));
    await page.goto(pathToFileURL(path.resolve(__dirname, 'plate.html')).href);
    const report = await page.evaluate(async (sources) => {
      await document.fonts.ready;
      await Promise.all(sources.map(src => {
        const image = new Image();
        image.src = src;
        return image.decode();
      }));
      const entries = Array.from(document.querySelectorAll('article'));
      return entries.map(item => {
        const panel = item.getBoundingClientRect();
        const lines = [...item.querySelectorAll('.place,h2,h3,p,.inset')].map(e => {
          const box = e.getBoundingClientRect();
          if (box.left < panel.left - 1 || box.right > panel.right + 1 ||
            box.bottom > document.querySelector('.end').getBoundingClientRect().top ||
            e.scrollWidth > Math.ceil(box.width) + 1) {
            throw Error(e.className + ' / ' + e.textContent + ' выходит за поле набора');
          }
          return [e.tagName,Math.round(box.left),Math.round(box.top),Math.round(box.width),Math.round(box.height)];
        });
        return {name:item.querySelector('h2').textContent, level:item.querySelector('.depth').textContent,lines};
      });
    }, sources);
    assert.deepEqual(report.map(x => x.name),titles);
    assert.deepEqual(report.map(x => x.level),levels);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify(report));
    fs.mkdirSync(output, {recursive:true});
    await page.screenshot({path:path.join(output, 'Listeners.png')});
    // Inspect the actual drawing at a few deliberately small sizes. No engine measurements.
    await page.setViewportSize({width:936,height:374});
    await page.setContent(`<!DOCTYPE html><html lang="ru"><meta charset="utf-8">
      <style>*{box-sizing:border-box}body{margin:0;width:936px;background:#2c302f;font:italic 18px Georgia}
      section{display:grid;grid-template-columns:474px 260px 202px;align-items:center;justify-items:center;
              height:180px;background:#f2d6ae;color:#4f3527}
      section:last-child{background:#242b2a;color:#ead6b8;height:194px}
      figure{margin:0;text-align:center;display:grid;grid-template-rows:112px 26px;align-items:center}
      section:last-child figure{grid-template-rows:154px 26px}
      img{display:block;margin:auto}</style>
      ${[1,3].map(idx=>`<section>${[96,48,32].map(w=>`<figure><img alt="" width="${w*(idx===1?3:4.5)}" src="${pathToFileURL(path.resolve(__dirname,sources[idx])).href}"><figcaption>≈ ${w} пкс</figcaption></figure>`).join('')}</section>`).join('')}</html>`);
    await page.evaluate(async()=>Promise.all(Array.from(document.images,i=>i.decode())));
    assert.deepEqual(errors,[]);
    await page.screenshot({path:path.join(output, 'Scale.png'),scale:'css'});
  } finally {
    await browser.close();
  }
}
render().catch(err=>{console.error(err);process.exitCode=1;});
