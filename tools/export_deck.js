// Exports the capstone deck to PDF (the offline backup) and saves its title slide as assets/thumbs/deck.jpg.
// Run from the repository root after tools/build_site.py:  node tools/export_deck.js
// Needs Playwright with Chromium.
const { chromium } = require('playwright');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const DECK = path.join(ROOT, '05-Capstone', 'presentation', 'Capstone_Presentation.html');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await page.goto('file://' + DECK + '#1');
  await page.waitForTimeout(600);
  await page.pdf({ path: DECK.replace(/\.html$/, '.pdf'), preferCSSPageSize: true, printBackground: true });
  console.log('wrote', path.relative(ROOT, DECK.replace(/\.html$/, '.pdf')));

  const shot = await browser.newPage({ viewport: { width: 1280, height: 776 } });
  await shot.goto('file://' + DECK + '#1');
  await shot.waitForTimeout(500);
  await shot.evaluate(() => {
    document.getElementById('deck').style.transform = 'translate(-50%, -50%) scale(1)';
    document.querySelector('.controls').style.display = 'none';
  });
  await (await shot.$('.slide.active')).screenshot({ path: path.join(ROOT, 'assets', 'thumbs', 'deck.jpg'), type: 'jpeg', quality: 84 });
  console.log('wrote assets/thumbs/deck.jpg');
  await browser.close();
})();
