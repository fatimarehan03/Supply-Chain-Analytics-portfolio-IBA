// Captures dashboard thumbnails for the landing page and READMEs.
// Run from the repository root:  node tools/capture_thumbnails.js
// Needs Playwright with Chromium. Pages render at 2x and are saved as 1280x800 JPEG (scale: 'css').
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'assets', 'thumbs');
const M3 = '03- Network-Sourcing/M3-Distribution-Network/dashboards/';
const M4 = '03- Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/';
const CT = '05-Capstone/dashboard/Control_Tower.html';
const SHOTS = [
  ['m1-dashboard', '01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Dashboard.html'],
  ['m2-dashboard', '02-Inventory/M2-Inventory-Management/03_Dashboards/Inventory_Dashboard.html'],
  ['m3-ceo', M3 + 'CEO.html'], ['m3-coo', M3 + 'COO.html'], ['m3-distribution', M3 + 'Distribution.html'],
  ['m4-ceo', M4 + 'CEO.html'], ['m4-coo', M4 + 'COO.html'], ['m4-procurement', M4 + 'Procurement_Manager.html'],
  ['ct-exec', CT, '#t-exec'], ['ct-proc', CT, '#t-proc'], ['ct-inv', CT, '#t-inv'], ['ct-ml', CT, '#t-ml'],
  ['ct-scn', CT, '#t-scn'], ['ct-risk', CT, '#t-risk'],
];
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const only = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 });
  for (const [name, file, tab] of SHOTS) {
    if (only.length && !only.includes(name)) continue;
    await page.goto('file://' + path.join(ROOT, file));
    await page.waitForTimeout(500);
    if (tab) { await page.click(tab); await page.waitForTimeout(500); }
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: path.join(OUT, name + '.jpg'), type: 'jpeg', quality: 84, scale: 'css' });
    console.log('captured', name);
  }
  await browser.close();
})();
