#!/usr/bin/env python3
"""Builds the ASCII pictures the terminal prints for whois and whatis (site/terminal/art.js).

    uv run --no-project --with playwright==1.58.0 python3 content/build-art.py

The old terminal drew these in the browser with aalib.js from about 45 images, on every load and resize, which made it
lag. Here the same library, with the same settings, runs once in a headless browser and the page just prints the text.
Run it again after adding a person or a company to content/data.json.

The picture for each entry is the first of these that exists:
  content/assets/terminal-art/<key>.png   the old terminal's own pictures (keys as in terminal/data.js)
  the company's logo in data.json         (content/assets/logos/...)
  the person's drawing                    (site/team/photos/<slug>.webp)
No picture: whois / whatis print the text only.
"""
import base64
import json
import mimetypes
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "content" / "data.json").read_text())
ART = ROOT / "content" / "assets" / "terminal-art"

# Sizes in characters. The old terminal scaled these to the window (a logo as wide as the window, a face half of it);
# these are what it drew in an 80-column window, about the width of the terminal's text. Narrow screens shrink the font.
LOGO = (76, 19)    # old: width = cols, height = width / 4
FACE = (40, 20)    # old: width = cols / 2, height = width / 2, colors inverted

def source(key, fallback):
    own = ART / f"{key}.png"
    return own if own.exists() else fallback if fallback and fallback.exists() else None

jobs = []  # (key, image, (w, h), inverse)
for p in d["team"]:
    if p["group"] == "Advisors":
        continue
    slug = re.sub(r"[^a-z0-9]+", "-", p["name"].lower()).strip("-")
    key = p["name"].split()[0].lower()
    jobs.append((key, source(key, ROOT / "site" / "team" / "photos" / f"{slug}.webp"), FACE, True))
for c in d["companies"]:
    if c["section"] == "Angel":
        continue
    key = re.sub(r"[^a-z0-9]", "", c["name"].lower())
    jobs.append((key, source(key, c["logo"] and ROOT / "content" / c["logo"]), LOGO, False))
jobs.append(("embedding", source("embedding-square", None), FACE, False))  # whois embedding vc

assert len({k for k, *_ in jobs}) == len(jobs), "a person and a company share a key: art.js keeps one picture per key"
missing = [k for k, img, *_ in jobs if not img]
jobs = [j for j in jobs if j[1]]
data_url = lambda f: f"data:{mimetypes.guess_type(f.name)[0] or 'image/webp'};base64,{base64.b64encode(f.read_bytes()).decode()}"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.add_script_tag(path=str(ROOT / "content" / "vendor" / "aalib.js"))
    art = page.evaluate("""jobs => {
        // aalib ignores transparency: a logo drawn only in its alpha channel (Genesis AI) came out as a solid block.
        // Put each picture on white first, the background the old terminal's pictures were made against.
        const flat = url => new Promise((ok, no) => {
            const img = new Image();
            img.onload = () => { try {
                const c = Object.assign(document.createElement('canvas'), { width: img.naturalWidth, height: img.naturalHeight }), g = c.getContext('2d');
                g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0);
                ok(c.toDataURL('image/png'));
            } catch (e) { no(e); } };
            img.onerror = () => no(new Error('cannot read the image'));
            img.src = url;
        });
        // a picture that fails or never finishes stops the build with its key, instead of hanging it
        const named = (key, p) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error('timed out')), 30000))])
            .catch(e => { throw new Error(`${key}: ${e && e.message || e}`); });
        return Promise.all(jobs.map(([key, url, [width, height], inverse]) => named(key, flat(url).then(flatUrl => new Promise((done, fail) => {
        let aa = aalib.read.image.fromURL(flatUrl).map(aalib.aa({ width, height }));
        if (inverse) aa = aa.map(aalib.filter.inverse());
        // charset as the old site wrote it: the array joined into a string, so the commas are characters too
        aa.map(aalib.render.html({ el: document.createElement('pre'), charset: aalib.charset.SIMPLE_CHARSET + ' ' }))
          .subscribe(el => done([key, el.textContent.replace(/[ \\t]+$/gm, '')]), fail);
    }))))).then(Object.fromEntries); }""", [[k, data_url(img), size, inv] for k, img, size, inv in jobs])
    browser.close()

# A wide logo fills only the middle rows of its box: drop the blank rows above and below (the <pre> adds its own margin).
# A picture with no ink at all comes out empty, and the terminal prints that entry as text only.
art = {k: re.sub(r"^(?:[ \t]*\n)+|(?:\n[ \t]*)+$", "", v) for k, v in art.items()}

out =ROOT / "site" / "terminal" / "art.js"
out.write_text("// Built by content/build-art.py. Rebuild it, don't edit this file.\n"
               f"const ART = {json.dumps(art, ensure_ascii=False, indent=0)};\n")
print(f"terminal/art.js: {len(art)} pictures, {out.stat().st_size // 1024} KB" + (f"; none for {', '.join(missing)}" if missing else ""))
