#!/usr/bin/env python3
"""Builds the web version's wordmark (site/wordmark.svg): EMBEDDING in the terminal's block letters.

    python3 content/build-wordmark.py

The letters are read out of the terminal page itself (its "ANSI Shadow" logo), so the two cannot drift apart.
A full block becomes a filled cell and a double-line box character two thin strokes, on the terminal's own 9x17 cell.
The pages use the file as a mask, so it takes the ink color. Also prints the letter edges the home page's typing script uses.
"""
import pathlib
import re

SITE = pathlib.Path(__file__).resolve().parent.parent / "site"
W, H = 9, 17  # one character cell in the terminal: 15px Menlo on a 17px line
A, B, P, Q = 3, 6, 7, 10  # where the two strokes of a double line sit inside a cell: across (A, B) and down (P, Q)
WIDTHS = {"E": 8, "M": 11, "B": 8, "D": 8, "I": 3, "N": 10, "G": 9}  # columns per letter in this face
TEXT = "EMBEDDING"  # it said EMBEDDING VC for a day; Teja, 2026-11-15: "the main logo VC is unnecessary"

page = (SITE / "terminal/index.html").read_text()
art = re.findall(r"`\n(.*?)`", page[page.index("const LOGOS"):], re.S)[1].split("\n")  # the middle logo; its first six lines are EMBEDDING
cols = sum(WIDTHS[ch] for ch in TEXT)
rows = [art[r].ljust(cols) for r in range(6)]
assert {len(r) for r in rows} == {cols} and set("".join(rows)) <= set("█╗╔╝╚║═ "), "the terminal's logo is not laid out the way this expects"

fills, lines = [], []
for r, row in enumerate(rows):
    y = r * H
    for m in re.finditer("█+", row):  # a run of blocks is one rectangle, a hair taller than its row: no seams between cells
        fills.append(f"M{m.start() * W} {y}h{len(m[0]) * W}v{H + .25}h-{len(m[0]) * W}z")
    for c, ch in enumerate(row):
        x = c * W
        lines.append({
            "═": f"M{x} {y + P}h{W}M{x} {y + Q}h{W}",
            "║": f"M{x + A} {y}v{H}M{x + B} {y}v{H}",
            "╗": f"M{x} {y + P}H{x + B}V{y + H}M{x} {y + Q}H{x + A}V{y + H}",
            "╔": f"M{x + W} {y + P}H{x + A}V{y + H}M{x + W} {y + Q}H{x + B}V{y + H}",
            "╝": f"M{x} {y + Q}H{x + B}V{y}M{x} {y + P}H{x + A}V{y}",
            "╚": f"M{x + W} {y + Q}H{x + A}V{y}M{x + W} {y + P}H{x + B}V{y}",
        }.get(ch, ""))

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} {}" preserveAspectRatio="none">{}</svg>\n'
shadow = f'<path d="{"".join(lines)}" fill="none" stroke="#000" stroke-linecap="square"/>'
out = SITE / "wordmark.svg"
out.write_text(SVG.format(cols * W, 6 * H, f'<path d="{"".join(fills)}"/>' + shadow))
# The small one in the inner-page header: letters only, box trimmed to them. At ~3px a column the shadow lines are a
# third of a pixel wide and turn into grey fuzz, so they are left out there.
(SITE / "wordmark-small.svg").write_text(SVG.format((cols - 1) * W, 5 * H, f'<path d="{"".join(fills)}"/>'))

try:  # the link-preview image (og.png, 1200x630): the same drawing in cream on plum
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": 1200, "height": 630})
        pg.set_content('<body style="margin:0;height:100vh;display:grid;place-items:center;background:#543d71">'
                       '<style>svg { width: 760px } path { fill: #f1eadf } path[fill=none] { fill: none; stroke: #f1eadf }</style>' + out.read_text())
        pg.screenshot(path=SITE / "og.png")
        browser.close()
except ImportError:
    print("og.png not redrawn: that step needs Playwright")

edges, x = [], 0
for ch in TEXT:
    if ch != " ":
        edges.append((x, x + WIDTHS[ch]))
    x += WIDTHS[ch]
pct = lambda col: round(100 * col / cols, 2)
print(f"{out.name}: {cols}x6 cells, {cols * W}x{6 * H}, {out.stat().st_size // 1024} KB")
print("STOPS =", [pct(b) for a, b in edges])
print("NEXT  =", [pct(a) for a, b in edges[1:]])
