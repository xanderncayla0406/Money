#!/usr/bin/env node
// Screenshot built sites.
//
//   node sites/screenshot.js sites/out/<id> [more site folders...]
//   node sites/screenshot.js sites/out            # every site folder inside sites/out
//
// Writes into each site folder:
//   desktop.png       1440x900 viewport (above the fold)
//   mobile.png        390x844 viewport, emulated as a phone (touch, mobile UA), 1x unless --retina
//   desktop-full.png  full-page desktop capture
// Flags: --retina  save mobile.png at 3x device pixel ratio (crisper, bigger file)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const args = process.argv.slice(2);
const retina = args.includes('--retina');
let dirs = args.filter((a) => !a.startsWith('--')).map((d) => path.resolve(d));
if (!dirs.length) {
  console.error('usage: node screenshot.js <site-folder> [...] [--retina]');
  process.exit(1);
}
// Accept the parent "out" folder too: expand to its children that contain index.html.
dirs = dirs.flatMap((d) => {
  if (fs.existsSync(path.join(d, 'index.html'))) return [d];
  if (fs.existsSync(d) && fs.statSync(d).isDirectory()) {
    return fs.readdirSync(d).map((x) => path.join(d, x)).filter((x) => fs.existsSync(path.join(x, 'index.html')));
  }
  console.error(`skip: ${d} has no index.html`);
  return [];
});

async function settle(page) {
  // Wait for web fonts, then give layout a beat. Freeze animations so shots are deterministic.
  await page.evaluate(async () => { if (document.fonts) await document.fonts.ready; });
  await page.addStyleTag({ content: '*,*::before,*::after{animation-play-state:paused!important;animation-delay:-1s!important;transition:none!important;caret-color:transparent!important}html{scroll-behavior:auto!important}' });
  await page.waitForTimeout(250);
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const dir of dirs) {
      const url = 'file://' + path.join(dir, 'index.html');
      const errors = [];

      const desk = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
      const dp = await desk.newPage();
      dp.on('pageerror', (e) => errors.push(String(e)));
      await dp.goto(url, { waitUntil: 'networkidle', timeout: 45000 });
      await settle(dp);
      await dp.screenshot({ path: path.join(dir, 'desktop.png') });
      await dp.screenshot({ path: path.join(dir, 'desktop-full.png'), fullPage: true });
      const overflowDesk = await dp.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      await desk.close();

      const mob = await browser.newContext({
        viewport: { width: 390, height: 844 }, deviceScaleFactor: retina ? 3 : 1, isMobile: true, hasTouch: true,
        userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
      });
      const mp = await mob.newPage();
      mp.on('pageerror', (e) => errors.push(String(e)));
      await mp.goto(url, { waitUntil: 'networkidle', timeout: 45000 });
      await settle(mp);
      await mp.screenshot({ path: path.join(dir, 'mobile.png') });
      const overflowMob = await mp.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      await mob.close();

      const warn = [];
      if (overflowDesk > 0) warn.push(`desktop horizontal overflow ${overflowDesk}px`);
      if (overflowMob > 0) warn.push(`mobile horizontal overflow ${overflowMob}px`);
      errors.forEach((e) => warn.push('JS error: ' + e));
      console.log(`${path.relative(process.cwd(), dir)}: desktop.png mobile.png desktop-full.png${warn.length ? '  WARN ' + warn.join('; ') : ''}`);
    }
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
