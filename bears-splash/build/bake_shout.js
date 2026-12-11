#!/usr/bin/env node
/*
 * Bake the "HIGH FIVE!" shout into a picture (parts/high-five.png and .webp), at twice the size it is drawn, so
 * the player needs no web font (Silly Retro Arcade runs offline). Same lettering the page used to draw live:
 * Nunito 900 at 68 px, a deep purple and a white outline, a yellow-to-orange fill.
 *
 *   node bears-splash/build/bake_shout.js        (needs Playwright with Chromium, Python 3 with Pillow, and the web)
 */
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const OUT = path.resolve(__dirname, '..', 'parts');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setContent(`<!DOCTYPE html><html><head>
    <link href="https://fonts.googleapis.com/css2?family=Nunito:wght@900&display=block" rel="stylesheet">
    </head><body><canvas id="c"></canvas></body></html>`, { waitUntil: 'networkidle' });
  const b64 = await page.evaluate(async () => {
    await document.fonts.load('900 68px Nunito');
    if (!document.fonts.check('900 68px Nunito')) throw new Error('Nunito did not load');
    const K = 2, text = 'HIGH FIVE!';
    const c = document.getElementById('c'), x = c.getContext('2d');
    x.font = '900 68px Nunito';
    const w = Math.ceil(x.measureText(text).width + 16 + 12), h = 110;   // the outline and a margin all round
    c.width = w * K; c.height = h * K;
    x.scale(K, K);
    x.translate(w / 2, h / 2);
    x.font = '900 68px Nunito';
    x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
    x.lineWidth = 16; x.strokeStyle = '#4C1D95'; x.strokeText(text, 0, 0);
    x.lineWidth = 6; x.strokeStyle = '#FFFFFF'; x.strokeText(text, 0, 0);
    const g = x.createLinearGradient(0, -30, 0, 30);
    g.addColorStop(0, '#FFE66D'); g.addColorStop(1, '#FFB627');
    x.fillStyle = g; x.fillText(text, 0, 0);
    return c.toDataURL('image/png').split(',')[1];
  });
  await browser.close();
  const png = path.join(OUT, 'high-five.png');
  fs.writeFileSync(png, Buffer.from(b64, 'base64'));
  execFileSync('python3', ['-c', 'import sys; from PIL import Image; Image.open(sys.argv[1]).save(sys.argv[2], lossless=True, method=6)',
    png, path.join(OUT, 'high-five.webp')]);
  console.log(png);
})();
