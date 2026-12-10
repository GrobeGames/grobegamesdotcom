#!/usr/bin/env node
/*
 * Record the splash page to video, frame by frame (so the result is smooth no
 * matter how slow the machine is).
 *
 *   node bears-splash/build/record.js                       all formats into bears-splash/video/
 *   node bears-splash/build/record.js --stills 1,3,5.6      PNG stills only (for checking)
 *   node bears-splash/build/record.js --out DIR --only reel
 *   node bears-splash/build/record.js --stills 4 --query nologo   (extra page options)
 *   node bears-splash/build/record.js --only post --until 6 --out DIR   (a short test clip, no GIF)
 *   node bears-splash/build/record.js --idle                 the idle after the story, as seamless loops
 *                                                            (post and wide MP4s and the GIF; --only reel for that one)
 *
 * Needs: Playwright with Chromium, and ffmpeg on the PATH. Run from the repo root.
 */
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : dflt; };
const OUT = path.resolve(opt('out', path.join(ROOT, 'video')));
const ONLY = opt('only', '');
const STILLS = opt('stills', '');
const EXTRA = opt('query', '');           // extra page options, e.g. nologo
const UNTIL = Number(opt('until', 0));    // stop after this many seconds (test clips)
const IDLE = args.includes('--idle');     // record one idle cycle (it loops seamlessly) instead of the story
const NAME = IDLE ? 'grobe-bears-idle-loop' : 'grobe-bears';
const FPS = 30;

const FORMATS = [
  { key: 'post', w: 1080, h: 1350, query: '' },   // Instagram / Facebook feed (4:5)
  { key: 'reel', w: 1080, h: 1920, query: '' },   // Reels / Stories / TikTok (9:16)
  { key: 'wide', w: 1920, h: 1080, query: '' },   // website / YouTube (16:9)
];

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json',
  '.png': 'image/png', '.webp': 'image/webp' };
function serve() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
      if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
      res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' });
      fs.createReadStream(p).pipe(res);
    });
    srv.listen(0, '127.0.0.1', () => resolve(srv));
  });
}

function ffmpeg(argv) {
  const p = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...argv], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((res, rej) => p.on('close', c => (c === 0 ? res() : rej(new Error('ffmpeg exited ' + c)))));
  return { stdin: p.stdin, done };
}

async function openPage(browser, url, w, h) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('page error:', e.message));
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.evaluate(() => window.SPLASH.ready);
  return page;
}

const grab = (page, t, type) => page.evaluate(([t, type]) => {
  window.SPLASH.renderAt(t);
  return document.getElementById('stage').toDataURL(type, 0.95).split(',')[1];
}, [t, type]);

// a lighter GIF for places that will not autoplay video (email, some chat apps):
// its own small, 15 fps pass with a still background so frames compress well
async function recordGif(browser, url, t0, dur) {
  const page = await openPage(browser, url, 540, 675);
  const gif = path.join(OUT, `${NAME}-540x675.gif`);
  const enc = ffmpeg(['-f', 'image2pipe', '-framerate', '15', '-c:v', 'png', '-i', '-', '-vf',
    'split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle',
    '-loop', '0', gif]);
  const n = Math.round(dur * 15);
  for (let i = 0; i < n; i++) enc.stdin.write(Buffer.from(await grab(page, t0 + i / 15, 'image/png'), 'base64'));
  enc.stdin.end();
  await enc.done;
  await page.close();
  console.log(gif);
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const srv = await serve();
  const base = `http://127.0.0.1:${srv.address().port}/index.html?record${EXTRA ? '&' + EXTRA : ''}`;
  const browser = await chromium.launch();
  try {
    if (STILLS) {
      const f = FORMATS.find(f => f.key === (ONLY || 'wide'));
      const page = await openPage(browser, `${base}&${f.query}`, f.w, f.h);
      for (const t of STILLS.split(',').map(Number)) {
        const file = path.join(OUT, `still-${f.key}-${t.toFixed(2)}.png`);
        fs.writeFileSync(file, Buffer.from(await grab(page, t, 'image/png'), 'base64'));
        console.log(file);
      }
      return;
    }
    const loop = IDLE ? '' : '&loop';       // the story fades out at its end so it loops; the idle loops by itself
    for (const f of FORMATS.filter(f => (ONLY ? f.key === ONLY : !IDLE || f.key !== 'reel'))) {
      const page = await openPage(browser, `${base}${loop}&${f.query}`, f.w, f.h);
      const [story, cycle] = await page.evaluate(() => [window.SPLASH.duration, window.SPLASH.idlePeriod]);
      const t0 = IDLE ? story : 0, full = IDLE ? cycle : story;
      const dur = UNTIL > 0 ? Math.min(UNTIL, full) : full;
      const n = Math.round(dur * FPS);
      const mp4 = path.join(OUT, `${NAME}-${f.key}-${f.w}x${f.h}.mp4`);
      const enc = ffmpeg(['-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4]);
      for (let i = 0; i < n; i++) {
        enc.stdin.write(Buffer.from(await grab(page, t0 + i / FPS, 'image/jpeg'), 'base64'));
      }
      enc.stdin.end();
      await enc.done;
      await page.close();
      console.log(mp4);
      if (f.key === 'post' && !UNTIL) await recordGif(browser, `${base}${loop}&calm&${f.query}`, t0, dur);
    }
  } finally {
    await browser.close();
    srv.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
