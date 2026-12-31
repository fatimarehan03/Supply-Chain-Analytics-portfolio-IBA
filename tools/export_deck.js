// Exports each presentation deck to three files beside it, plus a preview image for the site:
//   <Deck>.pdf         the slides, one per page (the offline backup if the browser fails on the day)
//   <Deck>_Notes.pdf   A4 presenter pages: each slide with its word-for-word speaker notes underneath
//   assets/thumbs/...  the title slide as a JPEG preview
// Run from the repository root after tools/build_site.py:  node tools/export_deck.js [name ...]
// With names (for example "How_It_Was_Built"), only the decks whose file name contains one are exported.
// Needs Playwright with Chromium.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const DIR = path.join(ROOT, '05-Capstone', 'presentation');
const DECKS = [
  { file: 'Capstone_Presentation.html', thumb: 'deck.jpg', title: 'Capstone presentation' },
  { file: 'How_It_Was_Built.html', thumb: 'deck-build.jpg', title: 'How it was built' },
];
const rel = p => path.relative(ROOT, p);
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// The site's fonts are embedded in portfolio.css as data URLs, so the notes pages can reuse them offline.
const FONTS = (fs.readFileSync(path.join(ROOT, 'assets', 'css', 'portfolio.css'), 'utf8').match(/@font-face\s*{[^}]*}/g) || []).join('\n');

// Shows one slide at full size with the controls hidden, ready for a screenshot.
async function showSlide(page, n) {
  await page.evaluate(k => { location.hash = '#' + k; }, n);
  await page.waitForTimeout(150);
  await page.evaluate(() => {
    document.getElementById('deck').style.transform = 'translate(-50%, -50%) scale(1)';
    document.querySelector('.controls').style.display = 'none';
  });
}

function notesPage(deck, slides) {
  const pages = slides.map((s, i) => `
  <section class="pg">
    <header><span>${esc(deck.title)}</span><span>Slide ${i + 1} of ${slides.length}</span></header>
    <h2>${esc(s.title)}</h2>
    <img src="data:image/jpeg;base64,${s.img}" alt="Slide ${i + 1}: ${esc(s.title)}">
    <div class="notes">${s.notes || '<p><em>[No notes for this slide.]</em></p>'}</div>
  </section>`).join('');
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${esc(deck.title)} · speaker notes</title><style>
${FONTS}
@page { size: A4 portrait; margin: 14mm 15mm 14mm; }
* { box-sizing: border-box; }
body { margin: 0; font: 400 10.5pt/1.55 "Inter", system-ui, sans-serif; color: #1b2638; }
.pg { break-after: page; }
.pg:last-child { break-after: auto; }
header { display: flex; justify-content: space-between; font-size: 8pt; letter-spacing: .08em; text-transform: uppercase; color: #6a7891; border-bottom: 1px solid #d9e0ea; padding-bottom: 5px; }
h2 { font: 700 14pt/1.3 "Plus Jakarta Sans", "Inter", sans-serif; margin: 9px 0 8px; color: #0b1f3a; }
img { display: block; width: 100%; border: 1px solid #d9e0ea; border-radius: 6px; }
.notes { margin-top: 12px; }
.notes p, .notes ul { margin: 0 0 7px; }
.notes ul { padding-left: 18px; }
.notes li { margin-bottom: 4px; }
.notes em { font-style: normal; color: #b94a12; }
</style></head><body>${pages}</body></html>`;
}

async function exportDeck(browser, deck) {
  const file = path.join(DIR, deck.file);
  const url = 'file://' + file;

  const print = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await print.goto(url + '#1');
  await print.waitForTimeout(600);
  const pdf = file.replace(/\.html$/, '.pdf');
  await print.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true });
  await print.close();
  console.log('wrote', rel(pdf));

  const page = await browser.newPage({ viewport: { width: 1280, height: 776 } });
  await page.goto(url + '#1');
  await page.waitForTimeout(500);
  const count = await page.$$eval('.slide', s => s.length);
  const slides = [];
  for (let n = 1; n <= count; n++) {
    await showSlide(page, n);
    const slide = await page.$('.slide.active');
    const buf = await slide.screenshot({ type: 'jpeg', quality: 82 });
    if (n === 1) {
      fs.writeFileSync(path.join(ROOT, 'assets', 'thumbs', deck.thumb), await slide.screenshot({ type: 'jpeg', quality: 84 }));
      console.log('wrote', rel(path.join(ROOT, 'assets', 'thumbs', deck.thumb)));
    }
    const info = await slide.evaluate(el => {
      const notes = el.querySelector('aside.notes');
      return { title: el.getAttribute('aria-label') || '', notes: notes ? notes.innerHTML.trim() : '' };
    });
    slides.push({ ...info, img: buf.toString('base64') });
  }
  await page.close();

  const sheet = await browser.newPage();
  await sheet.setContent(notesPage(deck, slides), { waitUntil: 'load' });
  await sheet.evaluate(() => document.fonts.ready);
  // Keep each slide on one A4 page: where the notes run long, shrink that slide's picture
  // (in 5% steps, down to 55%) until the page fits the printable area of 180 × 269 mm.
  const mm = v => v / 25.4 * 96;
  await sheet.setViewportSize({ width: Math.floor(mm(180)), height: Math.floor(mm(269)) });
  await sheet.emulateMedia({ media: 'print' });
  const shrunk = await sheet.evaluate(limit => {
    let n = 0;
    document.querySelectorAll('.pg').forEach(pg => {
      const img = pg.querySelector('img');
      let w = 100;
      while (pg.getBoundingClientRect().height > limit && w > 55) {
        w -= 5;
        img.style.width = w + '%';
        img.style.margin = '0 auto';
      }
      if (w < 100) n++;
    });
    return n;
  }, mm(269));
  const notesPdf = file.replace(/\.html$/, '_Notes.pdf');
  await sheet.pdf({ path: notesPdf, format: 'A4', printBackground: true, preferCSSPageSize: true });
  await sheet.close();
  const missing = slides.filter(s => !s.notes).length;
  const extras = [missing ? `${missing} without notes` : '', shrunk ? `${shrunk} with a smaller slide picture` : ''].filter(Boolean);
  console.log('wrote', rel(notesPdf), `(${count} slides${extras.length ? ', ' + extras.join(', ') : ''})`);
}

(async () => {
  const names = process.argv.slice(2);
  const decks = names.length ? DECKS.filter(d => names.some(n => d.file.includes(n))) : DECKS;
  if (!decks.length) throw new Error('No deck matches ' + names.join(', '));
  const browser = await chromium.launch();
  for (const deck of decks) await exportDeck(browser, deck);
  await browser.close();
})().catch(err => { console.error(err); process.exit(1); });
