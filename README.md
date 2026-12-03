# embedding.vc

The Embedding VC website. Static site, no build step, deployed on Netlify from `main` (see `netlify.toml`).

Run it locally:

    cd site && python3 -m http.server 8765

Then open http://localhost:8765. A fresh tab opens the terminal; `exit` or the "here" button goes to the web version.

- `site/` is the site itself (Netlify publishes this folder).
- `content/data.json` holds the firm copy, team and portfolio. After editing it, run `python3 content/build-terminal.py` (terminal data) and `python3 content/build-team.py` (team pages and `site/sitemap.xml`). For a new person or fund company, or a changed logo or drawing, also run `uv run --no-project --with playwright==1.58.0 python3 content/build-art.py` (first time: `uv run --no-project --with playwright==1.58.0 playwright install chromium`) and raise `art.js?v=N`: it makes the ASCII picture that `whois` / `whatis` print (`site/terminal/art.js`), from `content/assets/terminal-art/<key>.png` if there is one, else the logo or team drawing. Angel investments are on the web portfolio page only, not in the terminal.
- The portfolio page keeps its own copy of the company list (`const COS = [...]` in `site/portfolio/index.html`, with each company's brand colors and logo). Edit a company there as well as in `data.json`; `python3 content/order-portfolio.py` puts the list back in investment order.
- Pages link `site.css`, `site.js`, `analytics.js` and the terminal's `data.js` and `art.js` with `?v=N`. Browsers keep these files for a day (`netlify.toml`), so raise N on every page (and in `content/build-team.py`) when you change one.
- `site/analytics.js` holds the Google Analytics 4 ID.
- `python3 content/check-terminal.py` tests the terminal in three browsers (needs Playwright and the local server running; `CHECK_BROWSERS=chromium,webkit` runs a subset). It blocks Google Analytics, so test runs are not counted as visits.

The original high-res team drawings are not in the repo, so `build-team.py` can't regenerate the pictures from here; the processed ones are already in `site/team/`.

Designed and built by Teja Kalluri ([embedding-website](https://github.com/tejakalluri29-sketch/embedding-website)). The earlier terminal-only site was forked from [Root Ventures' CLI website](https://github.com/rootvc/cli-website).
