#!/usr/bin/env python3
"""Puts the companies on draft 1's portfolio page in the order the firm invested: oldest first inside each group.

    python3 content/order-portfolio.py     # safe to run again; prints the order it leaves

The page keeps its companies on one line of site/portfolio/index.html (const COS = [...]) and shows them in
that order. The dates are "added" in data.json. Nineteen companies have none. One of those stays right after the company
before it on the firm's own site, which lists Early stage and Angel oldest first, so it keeps the firm's place.
The firm's Late stage list is alphabetical, so position says nothing there: the one undated late company is dated by hand.
"""
import datetime
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "site" / "portfolio" / "index.html"
BY_HAND = {"Ayar Labs": "January 1, 2026",  # no date on the firm's site; its news link is a 2026 round
           "Genesis AI": "November 17, 2026"}  # not on the firm's site yet; the day its Series A was announced
GROUPS = {"Early Stage": "early", "Late Stage": "late", "Angel": "angel"}


def when(text):
    for form in ("%B %d, %Y", "%m/%d/%Y"):  # the firm's site writes both "February 1, 2023" and "9/1/2017"
        try:
            return datetime.datetime.strptime(text, form).date()
        except ValueError:
            pass
    raise ValueError(f"unreadable date: {text}")


key, last = {}, {}  # company name -> (group, date, place on the firm's site)
for i, c in enumerate(json.loads((ROOT / "content" / "data.json").read_text())["companies"]):
    g = GROUPS[c["section"]]
    added = c.get("added") or BY_HAND.get(c["name"])
    assert added or g != "late", f'{c["name"]}: a late-stage company with no date. Add it to BY_HAND'
    last[g] = when(added) if added else last[g]
    key[c["name"]] = (list(GROUPS.values()).index(g), last[g], i)

page = PAGE.read_text()
start = page.index("const COS = ") + len("const COS = ")
end = page.index(";\n", start)
cos = json.loads(page[start:end])
assert json.dumps(cos, ensure_ascii=False) == page[start:end], "the COS line is not written the way json.dumps writes it; rewriting would reformat it"
cos.sort(key=lambda c: key[c["name"]])
PAGE.write_text(page[:start] + json.dumps(cos, ensure_ascii=False) + page[end:])

for g in GROUPS.values():
    print(f"{g}: " + ", ".join(f'{c["name"]} {key[c["name"]][1]:%Y}' for c in cos if c["group"] == g))
    dates = [key[c["name"]][1] for c in cos if c["group"] == g]
    assert dates == sorted(dates), f"{g} is not oldest first"
