# Site tools

Scripts that keep the portfolio site, the two presentation decks and the preview images in step with the analysis. Run them from the repository root, in this order, after any change to a milestone's data.

| Step | Command | What it does |
|---|---|---|
| 1 | `python 05-Capstone/src/capstone.py` | Rebuilds every capstone output in `05-Capstone/outputs/` (seed 42) |
| 2 | `python 05-Capstone/src/build_control_tower.py` | Writes the offline Control Tower with the data, fonts and favicon embedded |
| 3 | `python 05-Capstone/src/make_notebook.py` | Rebuilds and runs the ML notebook (only needed if the model changed) |
| 4 | `python tools/build_site.py` | Writes the chart data into `index.html` and the capstone deck, then recomputes the key figures typed on both decks' slides (48 in all, including the three recompute checks in "How it was built") and stops with a list of any that drifted |
| 5 | `python tools/embed_fonts.py` | Embeds the fonts in `assets/fonts/` into `assets/css/portfolio.css` (only needed if the fonts change) |
| 6 | `node tools/capture_thumbnails.js [names]` | Re-captures dashboard previews in `assets/thumbs/` (all, or only the names given) |
| 7 | `python tools/pdf_thumbs.py` | Renders the first page of each memo and storyboard PDF as a preview |
| 8 | `node tools/export_deck.js [names]` | Exports each deck to a slides PDF (the offline backup) and an A4 speaker-notes PDF (each slide with its notes), and saves the title slides as `deck.jpg` and `deck-build.jpg` |
| 9 | `node tools/render_social_card.js` | Renders `assets/img/og-card.jpg`, the link preview, from `tools/social-card.html` |
| 10 | `node tools/render_cover.js` | Renders the site's cover to `assets/img/cover.jpg`, the banner at the top of the README |
| 11 | `python tools/check_links.py` | Checks every link and image path in the site, decks and Markdown files, including links to this repository on GitHub and GitHub Pages; it stops with a list of any that are broken |

Steps 6, 8, 9 and 10 need Node with Playwright and Chromium (`npm install playwright && npx playwright install chromium`). The Python steps need `05-Capstone/requirements.txt` plus `pymupdf` for step 7.

The milestone dashboards themselves (M1 to M4) are submitted deliverables and are not restyled by these tools; the scripts only take pictures of them.
