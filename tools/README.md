# Site tools

Scripts that keep the portfolio site, the capstone deck and the preview images in step with the analysis. Run them from the repository root, in this order, after any change to a milestone's data.

| Step | Command | What it does |
|---|---|---|
| 1 | `python 05-Capstone/src/capstone.py` | Rebuilds every capstone output in `05-Capstone/outputs/` (seed 42) |
| 2 | `python 05-Capstone/src/build_control_tower.py` | Writes the offline Control Tower with the data, fonts and favicon embedded |
| 3 | `python 05-Capstone/src/make_notebook.py` | Rebuilds and runs the ML notebook (only needed if the model changed) |
| 4 | `python tools/build_site.py` | Writes the chart data into `index.html` and the deck, then checks that every figure typed on the slides still matches the data; it stops with a list of any that drifted |
| 5 | `python tools/embed_fonts.py` | Embeds the fonts in `assets/fonts/` into `assets/css/portfolio.css` (only needed if the fonts change) |
| 6 | `node tools/capture_thumbnails.js [names]` | Re-captures dashboard previews in `assets/thumbs/` (all, or only the names given) |
| 7 | `python tools/pdf_thumbs.py` | Renders the first page of each memo and storyboard PDF as a preview |
| 8 | `node tools/export_deck.js` | Exports `Capstone_Presentation.pdf` (the offline backup) and the deck preview |
| 9 | `node tools/render_social_card.js` | Renders `assets/img/og-card.jpg`, the link preview, from `tools/social-card.html` |

Steps 6, 8 and 9 need Node with Playwright and Chromium (`npm install playwright && npx playwright install chromium`). The Python steps need `05-Capstone/requirements.txt` plus `pymupdf` for step 7.

The milestone dashboards themselves (M1 to M4) are submitted deliverables and are not restyled by these tools; the scripts only take pictures of them.
