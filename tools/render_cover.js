// Renders the cover at the top of the portfolio site (index.html) to assets/img/cover.jpg,
// the banner at the top of the repository README.
// Run from the repository root after any change to the cover:  node tools/render_cover.js
// Needs Playwright with Chromium.
const { chromium } = require('playwright');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'assets', 'img', 'cover.jpg');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 964 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(ROOT, 'index.html'));
  await page.evaluate(() => document.fonts.ready);
  // The image sits in a README, so the page navigation and the scroll button are left out.
  await page.addStyleTag({ content: '.nav, .cover-next { display: none !important; }' });
  await page.waitForTimeout(300);
  await (await page.$('.cover')).screenshot({ path: OUT, type: 'jpeg', quality: 84 });
  console.log('wrote', path.relative(ROOT, OUT));
  await browser.close();
})().catch(err => { console.error(err); process.exit(1); });
