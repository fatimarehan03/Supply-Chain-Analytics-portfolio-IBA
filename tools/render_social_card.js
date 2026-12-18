// Renders tools/social-card.html to assets/img/og-card.jpg (1200 x 630), the link preview image.
// Run from the repository root:  node tools/render_social_card.js
const { chromium } = require('playwright');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await page.goto('file://' + path.join(ROOT, 'tools', 'social-card.html'));
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(ROOT, 'assets', 'img', 'og-card.jpg'), type: 'jpeg', quality: 88 });
  console.log('wrote assets/img/og-card.jpg');
  await browser.close();
})();
