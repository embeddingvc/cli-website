# embedding.vc

The Embedding VC website. Static site, no build step, deployed on Netlify from `main` (see `netlify.toml`).

Run it locally:

    cd site && python3 -m http.server 8765

Then open http://localhost:8765. A fresh tab opens the terminal; `exit` or the "here" button goes to the web version.

- `site/` is the site itself (Netlify publishes this folder).
- `content/data.json` holds the firm copy, team and portfolio. After editing it, run `python3 content/build-terminal.py` (terminal data) and `python3 content/build-team.py` (team pages).
- `python3 content/check-terminal.py` tests the terminal in three browsers (needs Playwright and the local server running).

The original high-res team drawings are not in the repo, so `build-team.py` can't regenerate the pictures from here; the processed ones are already in `site/team/`.

Designed and built by Teja Kalluri ([embedding-website](https://github.com/tejakalluri29-sketch/embedding-website)). The earlier terminal-only site was forked from [Root Ventures' CLI website](https://github.com/rootvc/cli-website).
