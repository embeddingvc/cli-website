# Optical respacing of the thinned wordmark: equalize the white AREA between neighbours (capped depth),
# not the bounding-box gap. ponytail: one-off asset script, not part of the site.
import sys
from PIL import Image
src = Image.open(sys.argv[1]).getchannel('A'); out_path = sys.argv[2]; TARGET = float(sys.argv[3])
W, H = src.size
px = src.load()
ink_cols = [any(px[x, y] > 100 for y in range(H)) for x in range(W)]
runs, x = [], 0
while x < W:
    if ink_cols[x]:
        s = x
        while x < W and ink_cols[x]: x += 1
        runs.append([s, x])
    else: x += 1
letters = [runs[0]]
for r in runs[1:]:                      # merge stencil splits (gap < 30px) into one letter
    if r[0] - letters[-1][1] < 30: letters[-1][1] = r[1]
    else: letters.append(r)
assert len(letters) == 9, letters
ys = [y for y in range(H) if any(px[x, y] > 100 for x in range(W))]
y0, y1 = ys[0], ys[-1] + 1
CAP = (y1 - y0) * float(sys.argv[4])  # open counters count only this deep
def prof(a, b, side):
    out = []
    for y in range(y0, y1):
        xs = [x for x in range(a, b) if px[x, y] > 100]
        out.append((max(xs) - b if side == 'r' else min(xs) - a) if xs else None)  # offset from bbox edge (<=0 right, >=0 left)
    return out
crops = [src.crop((a, 0, b, H)) for a, b in letters]
gaps = []
for (a1, b1), (a2, b2) in zip(letters, letters[1:]):
    R, L = prof(a1, b1, 'r'), prof(a2, b2, 'l')
    def area(g):
        tot = 0
        for r, l in zip(R, L):
            d = g + (-(r) if r is not None else CAP) + (l if l is not None else CAP)
            tot += min(d, g + CAP) if (r is None or l is None) else min(d, g + CAP)
        return tot / len(R)
    g = 0
    while area(g) < TARGET: g += 1
    gaps.append(g)
pad = 4
Wn = sum(b - a for a, b in letters) + sum(gaps) + 2 * pad
img = Image.new('L', (Wn, H), 0)
xs, x = [], pad
for i, c in enumerate(crops):
    img.paste(c, (x, 0)); xs.append((x, x + c.width)); x += c.width + (gaps[i] if i < len(gaps) else 0)
rgba = Image.new('RGBA', (Wn, H), (0, 0, 0, 0)); rgba.putalpha(img); rgba.save(out_path, optimize=True)
avg = sum(gaps) / len(gaps)
stops = [round((b + (gaps[i] if i < len(gaps) else avg) / 2) / Wn * 100, 2) for i, (a, b) in enumerate(xs)]
nxt = [round(xs[i + 1][0] / Wn * 100, 2) for i in range(len(xs) - 1)] + [round((xs[-1][1] + avg) / Wn * 100, 2)]
block = round(96 / Wn * 100, 2)
print('old gaps', [l2[0] - l1[1] for l1, l2 in zip(letters, letters[1:])])
print('new gaps', gaps, 'size', Wn, H)
print('ASPECT', f'{Wn} / {H}')
print('STOPS', stops); print('NEXT', nxt); print('BLOCK', block, 'RESERVE', round((nxt[-1] + block - 100) / 100, 3))
