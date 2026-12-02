#!/usr/bin/env python3
"""Builds draft 1's team pages from data.json: team/index.html, plus team/<name>/index.html
for everyone who has a bio. Styles are hand-written in team/team.css.

    python3 content/build-team.py

Pictures: only the first group has them. Waving stick figures in marker on cream paper (content/assets/team-figures/, 4096px;
"figure" in data.json), shown from the waist up, in one plum ink on cream, in a circle. photo() fits one and writes
team/photos/<name>.webp (needs Pillow, only when a picture is new or changed). Everyone else is name, one line and LinkedIn.
The firm's purple line portraits (content/assets/team-illustrated/, "portrait") and the older color ones from the live site
("photo") are not shown anywhere now; see image().
ponytail: string templates, no template engine. Pages of people whose bio is later removed are not deleted.
"""
import json
import re
import unicodedata
from html import escape as esc
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "team"
BASE = "https://embedding.vc/"
team = json.loads((ROOT / "content" / "data.json").read_text())["team"]

cards = [p for p in team if p["group"] == "Investment Team" and p["title"] != "Venture Partner"]
partners = [p for p in team if p["title"] == "Venture Partner"]
scouts = [p for p in team if p["group"] == "Scouts"]
advisors = [p for p in team if p["group"] == "Advisors"]
assert len(cards) + len(partners) + len(scouts) + len(advisors) == len(team), "someone fell out of every group"

PH = '<div class="ph">Coming soon</div>'
# --ink and --bg in site.css. Pictures are saved in these two colors: delete team/photos/ and rebuild if either changes
CREAM, PLUM = (241, 234, 223), (84, 61, 113)


def image(p):
    """Only the first group (the seven on the photo row) has a picture: their stick figure, or "Coming soon" until they have one.
    Venture partners, scouts and advisors have none anywhere, Teja's call on 2026-11-15 ("only us 7 should have images").
    ponytail: photo() still knows how to fit their line portraits and older color photos ("portrait", "photo"), unused now. Kept
    because this folder has no version history; to show them again, return `p.get("portrait") or p.get("photo")` for the others."""
    return p.get("figure") if p in cards else None


def has_page(p):
    """A page is for a bio. (Before 2026-11-15 people off the photo row also got one just to hold their picture.)"""
    return bool(p.get("bio"))


def photo(p, up=""):
    """The round picture: fitted to an 800x800 file the first time it is needed (the page clips it to a circle); else "Coming soon"."""
    if not image(p):
        return PH
    src, out = ROOT / "content" / image(p), OUT / "photos" / f'{slug(p["name"])}.webp'
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
        n = 800  # a square file; the page clips it to a circle
        im = Image.open(src).convert("RGB")
        if p.get("figure"):  # black marker and color fills on cream paper, the whole person, waving
            im.thumbnail((1000, 1000), Image.LANCZOS)
            tone = im.convert("L")
            paper = tone.getpixel((8, 8))
            # "figure_floor" in data.json: ignore the drawing below this share of its height. Jianing's was drawn over a photo
            # that still shows from the waist down (her legs are lost in it), so hers stops at .64, where it is still clean.
            floor = round(p.get("figure_floor", 1) * tone.height)
            tone.paste(paper, (0, floor, tone.width, tone.height))
            # Find the figure: paper is whatever the corner can reach without crossing something dark (120: a lower cutoff leaks
            # through Gaurav's thin grey jacket lines), and the figure is what is left that is joined to the face. That drops
            # stray dark bits: a shape behind Teja, what is left of the photo beside Jianing.
            bg = tone.point(lambda v: 255 * (v > 120))
            ImageDraw.floodfill(bg, (0, 0), 128)
            who = bg.point(lambda v: 255 * (v != 128))
            face = (who.width // 2, round(.3 * who.height))  # every one of these drawings has the face here
            assert who.getpixel(face), f"{src.name}: no face at 30% down the middle, so the figure cannot be found from there"
            ImageDraw.floodfill(who, face, 128)
            who = who.point(lambda v: 255 * (v == 128))
            x0, y0, x1, y1 = who.getbbox()
            assert x0 > 0 and x1 < who.width and y1 < who.height, f"{src.name}: the figure runs to the edge, so its background came along (set figure_floor?)"
            tone = tone.point(lambda v: min(255, round(v * 255 / paper)))  # paper is white, marker is black, the fills are greys between
            tone.paste(255, mask=who.point(lambda v: 255 - v).filter(ImageFilter.MinFilter(3)))  # flat paper, but not right up against a line: its soft edge stays
            # The circle shows a square of the drawing: head and shoulders, with room on the right for the waving hand. The heads
            # are drawn at different sizes (Jianing's is three quarters of Congxing's), so each square is sized by its own head:
            # crown to chin is 56% of the circle (at 60% Jianing's low wave was cut off), the crown sits 7.8% down, the middle of the head 42% across.
            # "figure_chin" in data.json is where the chin is, as a share of the drawing's height, read off each drawing.
            chin = round(p["figure_chin"] * tone.height)
            row = who.crop((0, (y0 + chin) // 2, who.width, (y0 + chin) // 2 + 1)).tobytes()  # halfway down the head
            mid = who.width // 2  # inside every head; the waving hand is a separate run on that row
            head_x = (row.rfind(b"\0", 0, mid) + 1 + row.find(b"\0", mid)) / 2
            w = round((chin - y0) / .56)
            assert y0 + .922 * w <= floor, f"{src.name}: the circle would reach below figure_floor"
            page = Image.new("L", (w, w), 255)
            page.paste(tone, (round(.42 * w - head_x), round(.078 * w) - y0))
            # One ink. In its own colors the drawing fought the site; as cream line on plum the faces were a negative and hard to tell apart.
            page = ImageOps.colorize(page.resize((n, n), Image.LANCZOS), PLUM, CREAM)
        elif p.get("portrait"):  # a purple line drawing on white paper
            im = im.point(lambda v: 255 if v > 243 else v)  # the paper is not quite white: flatten its speckle
            im = im.crop(im.convert("L").point(lambda v: 255 * (v < 235)).getbbox())  # trim the white around the drawing
            k = min(.96 * n / im.width, .88 * n / im.height)  # every head about the same size, with room above it inside the circle
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
            page = Image.new("RGB", (n, n), "white")
            page.paste(im, ((n - im.width) // 2, n - im.height))  # centered, shoulders running off the bottom of the circle
            page = ImageChops.multiply(page, Image.new("RGB", (n, n), CREAM))  # white paper becomes the site's cream
        else:  # an older color portrait: the middle square of it
            m = min(im.size)
            x, y = (im.width - m) // 2, (im.height - m) // 2
            page = im.crop((x, y, x + m, y + m)).resize((n, n), Image.LANCZOS)
        out.parent.mkdir(exist_ok=True)
        page.save(out, quality=84, method=6)
    return f'<div class="ph"><img src="{up}photos/{out.name}" alt="" width="800" height="800"></div>'  # alt empty: the name is right next to it


ARROW = '<svg class="ar" viewBox="0 0 10 10" aria-hidden="true"><path d="M2 8 8 2M3 2h5v5"/></svg>'


def arrowed(name):
    """The name with the arrow tied to its last word, so the arrow never wraps onto a line of its own."""
    *first, last = esc(name).split(" ")
    return " ".join([*first, f'<span class="nw">{last}{ARROW}</span>'])

PAGE = Template("""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>$title · Embedding VC</title>
  <meta name="description" content="$desc">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Embedding VC">
  <meta property="og:title" content="$title · Embedding VC">
  <meta property="og:description" content="$desc">
  <meta property="og:url" content="$url">
  <meta property="og:image" content="${base}og.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="apple-touch-icon" href="${up}favicon.png">
  <link rel="icon" href="${up}favicon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Literata&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="${up}site.css?v=12">
  <script src="${up}analytics.js?v=1"></script>
  <link rel="stylesheet" href="${up}team/team.css?v=13">
</head>
<body>
  <header class="top">
    <a class="home" href="$up" aria-label="Embedding VC home"></a>
    <div class="top-r">
      <nav class="nav"><a href="${up}about/">About</a><a href="${up}portfolio/">Portfolio</a><a href="${up}team/" aria-current="$current">Team</a><a href="https://embeddingvc.substack.com/" target="_blank" rel="noopener">Writing</a></nav>
    </div>
  </header>

$main

  <footer class="foot">
    <span>© 2026 Embedding VC</span>
    <nav><a href="https://www.linkedin.com/company/embeddingvc/" target="_blank" rel="noopener">LinkedIn</a><a href="https://x.com/embeddingvc" target="_blank" rel="noopener">X</a></nav>
  </footer>

  <script src="${up}site.js?v=10"></script>
</body>
</html>
""")


def slug(name):
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")


def link(p):
    label = "LinkedIn" if "linkedin.com" in p["linkedin"] else "Profile"
    return f'<a class="in" href="{esc(p["linkedin"])}" target="_blank" rel="noopener">{label}</a>'


def school(p):
    """Scouts only. Venture partners showed one too (read off their bios) until Teja took it out, 2026-11-14."""
    return p.get("school")


def card(p):
    """Small round picture on the left; name (a link with the arrow when there is a page to go to), role and LinkedIn to its right."""
    pic, name = photo(p), esc(p["name"])
    if has_page(p):
        href = f'{slug(p["name"])}/'
        pic = f'<a href="{href}" tabindex="-1" aria-hidden="true">{pic}</a>'  # the name is the link; this only makes the picture clickable too
        name = f'<a href="{href}">{arrowed(p["name"])}</a>'
    return f'      <li>{pic}<div><h2>{name}</h2><p class="role">{esc(p["title"])}</p>{link(p)}</div></li>'


def cell(p, sub):
    """No photo here: name (arrow only if there is a page to go to), one line under it, LinkedIn."""
    name = esc(p["name"])
    if has_page(p):
        name = f'<a href="{slug(p["name"])}/">{arrowed(p["name"])}</a>'
    sub = f'<p class="role">{esc(sub)}</p>' if sub else ""
    return f"      <li><h3>{name}</h3>{sub}{link(p)}</li>"


def group(title, people, sub):
    rows = "\n".join(cell(p, sub(p)) for p in people)
    return f'    <section class="group"><h2>{title}</h2>\n    <ul class="cells">\n{rows}\n    </ul></section>'


index_main = "\n".join([
    "  <main>",
    '    <h1 class="sr-only">Team</h1>',
    '    <ul class="cards">',
    *map(card, cards),
    "    </ul>",
    group("Venture partners", partners, school),
    group("Scouts", scouts, school),
    group("Advisors", advisors, lambda p: p["title"]),
    "  </main>",
])
(OUT / "index.html").write_text(PAGE.substitute(
    title="Team", desc="The Embedding VC team: partners, venture partners, scouts and advisors.",
    url=BASE + "team/", base=BASE, up="../", current="page", main=index_main))

pages = 0
for p in team:
    if not has_page(p):
        continue
    role = " · ".join(x for x in (p["title"], school(p)) if x)
    solo = "" if image(p) or p in cards else " solo"  # the photo row keeps its box while it still says "Coming soon"
    main = "\n".join([
        f'  <main class="who{solo}">',
        *([f"    {photo(p, '../')}"] if not solo else []),
        "    <div>",
        f'      <h1>{esc(p["name"])}</h1>',
        f'      <p class="role">{esc(role)}</p>',
        *([f'      <p class="bio">{esc(p["bio"])}</p>'] if p.get("bio") else []),
        f"      {link(p)}",
        "    </div>",
        "  </main>",
    ])
    d = OUT / slug(p["name"])
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(PAGE.substitute(
        title=esc(p["name"]), desc=esc(f'{p["name"]}, {p["title"]} at Embedding VC.'),
        url=f'{BASE}team/{slug(p["name"])}/', base=BASE, up="../../", current="true", main=main))
    pages += 1

print(f"team/index.html: {len(cards)} cards, {len(partners)} venture partners, {len(scouts)} scouts, {len(advisors)} advisors; {pages} person pages")
