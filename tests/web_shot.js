#!/usr/bin/env node
// tests/web_shot.js: a web page in headless Chromium, its picture after a wait, and its console.
// The browser half of tests/web.sh, on cvcpkg's own packages (as cy-pca/nicotina's web_page.js):
//
//   PREFIX/bin/node tests/web_shot.js PREFIX URL OUT.png SECONDS [WxH]
//
// PREFIX is a cvcpkg prefix with `playwright` (lib/node_modules/playwright-core), its `nodejs22`
// and `playwright-chromium-headless-shell` (share/ms-playwright). Chromium draws WebGL2 on its
// software rasterizer (SwiftShader), so no GPU is needed; arigl-web needs JSPI (Chromium 137+).
// Prints the page's console lines, one a line, after the picture is taken.
'use strict';

const path = require('path');

const [prefix, url, png, seconds, size] = process.argv.slice(2);
if (!prefix || !url || !png) {
  process.stderr.write('usage: node tests/web_shot.js PREFIX URL OUT.png SECONDS [WxH]\n');
  process.exit(2);
}
process.env.PLAYWRIGHT_BROWSERS_PATH ||= path.join(prefix, 'share', 'ms-playwright');
const { chromium } = require(path.join(prefix, 'lib', 'node_modules', 'playwright-core'));

(async () => {
  const browser = await chromium.launch({
    headless: true,
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const [w, h] = (size || '1024x640').split('x').map(Number);
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const lines = [];
  page.on('console', (m) => lines.push(`[${m.type()}] ${m.text()}`));
  page.on('pageerror', (e) => lines.push(`[pageerror] ${e.message}`));
  // every response that failed, with its address (the console names none)
  page.on('response', (r) => { if (r.status() >= 400) lines.push(`[http ${r.status()}] ${r.url()}`); });
  await page.goto(url);
  await page.waitForTimeout(1000 * Number(seconds || 30));
  // a software-rendered frame of the whole scene takes seconds here and minutes on a small runner
  await page.screenshot({ path: png, timeout: 480000 });
  process.stdout.write(`chromium ${browser.version()}\n`);
  for (const l of lines) process.stdout.write(l + '\n');
  await browser.close();
})().catch((e) => {
  process.stderr.write(String((e && e.stack) || e) + '\n');
  process.exit(1);
});
